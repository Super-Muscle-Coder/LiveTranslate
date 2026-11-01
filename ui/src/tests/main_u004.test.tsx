// U-004 through Main, in jsdom: real Adapters, Services and pages; a stateful fake engine behind stubbed fetch / WebSocket.
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { startTracked as start, unmountApps } from './app_roots'
import { chooseOption } from './select_support'
import { dragSlider, releaseSlider } from './slider_support'
import { ALL_PAGES } from './all_pages'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const HASH = `#api=${encodeURIComponent(API)}&token=${TOKEN}`
const SESSION_ID = 's20261027T090000-a1b2'

const tuning = { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 }
const profile = (over: Record<string, unknown> = {}) => ({
  tier: 'minimum',
  tier_source: 'calibration',
  tuning,
  measurements: { asr_rtf: 0.6, finalize_ms: 1331, translate_ms: 400 },
  advice: ['add_second_ram_stick'],
  calibrated_wall_ms: 1_700_000_000_000,
  pack_fingerprint: 'x',
  ...over,
})
const hardware = {
  os_name: 'Windows 11',
  os_build: '26100',
  cpu_name: 'Test CPU',
  cpu_physical_cores: 4,
  cpu_logical_threads: 8,
  cpu_has_avx2: true,
  ram_total_mb: 8192,
  ram_stick_count: 1,
  ram_channel_mode: 'single',
  disk_free_mb: 102400,
  webview2_version: null,
  power_source: 'ac',
}
const started = (over: Record<string, unknown> = {}) => ({
  session_id: SESSION_ID,
  direction: { source_lang: 'vi', target_lang: 'en' },
  pivot_used: false,
  partials_enabled: true,
  tier: 'minimum',
  log_path: 'logs/x.jsonl',
  log_text: false,
  ...over,
})

type Call = { method: string; path: string; query: URLSearchParams; body: unknown }
type Engine = {
  calls: Call[]
  profile: ReturnType<typeof profile> | null
  assessStatus: number
  session: ReturnType<typeof started> | null
  settings: Record<string, unknown>
  glossary: Record<string, Array<{ source_term: string; target_term: string }>>
  downloadStatus: number
  packs: unknown[]
}

function newEngine(): Engine {
  return {
    calls: [],
    profile: profile(),
    assessStatus: 200,
    session: null,
    settings: {
      ui_language: 'vi',
      direction: { source_lang: 'vi', target_lang: 'en' },
      input_device_name: null,
      input_host_api: null,
      subtitle_font_scale: 1,
      subtitle_theme: 'system',
      show_source_line: true,
      measurement_mode: false,
      glossary_enabled: true,
    },
    glossary: {},
    downloadStatus: 200,
    packs: [VI_ASR, MT],
  }
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const errorJson = (code: string, status: number, details: string | null = null) => json({ code, message: 'm', details }, status)

const VI_ASR = {
  pack_id: 'asr-vi',
  version: '1.0.0',
  kind: 'asr',
  languages: ['vi'],
  directions: [],
  engine_type: 'sherpa_offline_transducer',
  min_tier: 'minimum',
  size_bytes: 5_000_000,
  integrity: 'ok',
  license_name: 'MIT',
  bundled: false,
}

const MT = {
  ...VI_ASR,
  pack_id: 'mt-envit5',
  kind: 'mt',
  languages: ['en', 'vi'],
  directions: [
    { source_lang: 'en', target_lang: 'vi' },
    { source_lang: 'vi', target_lang: 'en' },
  ],
  engine_type: 'ct2_seq2seq',
}

function stubFetch(engine: Engine) {
  vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
    const method = init.method ?? 'GET'
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : null
    engine.calls.push({ method, path: url.pathname, query: url.searchParams, body })
    switch (`${method} ${url.pathname}`) {
      case 'POST /clock/probe':
        return Promise.resolve(json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 }))
      case 'GET /machine/hardware':
        return Promise.resolve(json(hardware))
      case 'GET /machine/profile':
        return Promise.resolve(engine.profile === null ? errorJson('ERR_NOT_FOUND', 404) : json(engine.profile))
      case 'POST /machine/assess': {
        if (engine.assessStatus === 409) return Promise.resolve(errorJson('ERR_CONFLICT', 409, 'a session is running'))
        if (engine.assessStatus === 422) return Promise.resolve(errorJson('ERR_PACK_INVALID', 422, 'cal_vi.wav: only 3 s'))
        engine.profile = profile({ calibrated_wall_ms: 1_800_000_000_000 })
        return Promise.resolve(json(engine.profile))
      }
      case 'PUT /machine/tier': {
        const tier = (body as { tier: string | null }).tier
        engine.profile = tier === null ? profile() : profile({ tier, tier_source: 'manual' })
        return Promise.resolve(json(engine.profile))
      }
      case 'GET /settings':
        return Promise.resolve(json(engine.settings))
      case 'PUT /settings':
        engine.settings = body as Record<string, unknown>
        return Promise.resolve(json(engine.settings))
      case 'GET /audio/devices':
        return Promise.resolve(json([]))
      case 'GET /packs':
        return Promise.resolve(json(engine.packs))
      case 'GET /packs/licenses':
        return Promise.resolve(json([]))
      case 'GET /glossary': {
        const q = url.searchParams
        const key = `${q.get('source_lang')}>${q.get('target_lang')}`
        return Promise.resolve(json({ direction: { source_lang: q.get('source_lang'), target_lang: q.get('target_lang') }, entries: engine.glossary[key] ?? [] }))
      }
      case 'PUT /glossary': {
        const table = body as { direction: { source_lang: string; target_lang: string }; entries: Array<{ source_term: string; target_term: string }> }
        engine.glossary[`${table.direction.source_lang}>${table.direction.target_lang}`] = table.entries
        return Promise.resolve(json(table))
      }
      case 'POST /diagnostics/export':
        return Promise.resolve(
          json({ zip_path: 'C:\\Users\\An\\AppData\\Local\\LiveTranslate\\exports\\diagnostics-20261027T091500.zip', size_bytes: 2_621_440, files_included: 6 }),
        )
      case 'GET /diagnostics/download':
        return Promise.resolve(engine.downloadStatus === 200 ? new Response('PKzip', { status: 200 }) : errorJson('ERR_NOT_FOUND', 404))
      case 'GET /session/current':
        return Promise.resolve(json({ active: engine.session !== null, current: engine.session }))
      default:
        return Promise.resolve(json({ active: false, current: null }))
    }
  })
}

class FakeWebSocket {
  static all: FakeWebSocket[] = []
  static readonly OPEN = 1
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: unknown }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  constructor(readonly url: URL) {
    FakeWebSocket.all.push(this)
  }
  send() {}
  close() {
    this.readyState = 3
  }
  open() {
    this.readyState = 1
    this.onopen?.()
  }
  receive(frame: unknown) {
    this.onmessage?.({ data: JSON.stringify(frame) })
  }
  closeFromServer(code: number) {
    this.readyState = 3
    this.onclose?.({ code })
  }
  get clientId(): string | null {
    return this.url.searchParams.get('client_id')
  }
}

let container: HTMLElement
let engine: Engine
let consoleText: () => string

async function boot() {
  stubFetch(engine)
  await act(async () => {
    start(container, HASH, ALL_PAGES)
  })
  await screen.findByRole('heading', { name: 'Mở phiên' })
  await act(async () => undefined)
}

const nav = () => within(screen.getByRole('navigation', { name: 'Các trang' }))
const tab = async (name: string) => {
  await act(async () => {
    fireEvent.click(nav().getByRole('button', { name }))
  })
}
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}

beforeEach(() => {
  FakeWebSocket.all = []
  engine = newEngine()
  sessionStorage.clear()
  document.body.innerHTML = '<div id="boot-root"></div>'
  container = document.getElementById('boot-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((m) => vi.spyOn(console, m).mockImplementation(() => undefined))
  consoleText = () => spies.flatMap((s) => s.mock.calls.flat()).map(String).join(' ')
})

afterEach(() => {
  unmountApps()
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  history.replaceState(null, '', '/')
})

const numbersTable = () => screen.findByRole('table', { name: 'Số đo của lần đo máy' })
const assessBodies = () => engine.calls.filter((c) => c.path === '/machine/assess').map((c) => c.body)

describe('M6 and the start-up path: which request each one sends', () => {
  it('the start-up path sends force_recalibration false, once; the "Đo lại máy" button sends true after the question', async () => {
    await boot()
    await waitFor(() => expect(assessBodies()).toHaveLength(1))
    expect(assessBodies()).toEqual([{ force_recalibration: false }])
    await tab('Kiểm tra máy')
    await screen.findByRole('heading', { name: 'Kiểm tra máy' })
    await numbersTable()
    expect(assessBodies()).toHaveLength(1) // opening the page never measures
    await click('Đo lại máy')
    expect(screen.getByRole('alertdialog')).toBeTruthy()
    expect(screen.getByText('Mất khoảng 20-60 giây, máy sẽ bận trong lúc đo.')).toBeTruthy()
    expect(assessBodies()).toHaveLength(1) // not before the answer
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Đo lại máy' }))
    })
    await waitFor(() => expect(assessBodies()).toHaveLength(2))
    expect(assessBodies()[1]).toEqual({ force_recalibration: true })
    expect(await screen.findByText('Đã đo xong máy.')).toBeTruthy()
  })

  it('"Không đo" sends nothing', async () => {
    await boot()
    await tab('Kiểm tra máy')
    await numbersTable()
    const before = assessBodies().length
    await click('Đo lại máy')
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Không đo' }))
    })
    expect(assessBodies()).toHaveLength(before)
  })
})

describe('the machine page', () => {
  it('shows the hardware table and the three numbers with their sentences, no verdict colour or threshold', async () => {
    await boot()
    await tab('Kiểm tra máy')
    const hardwareTable = await screen.findByRole('table', { name: 'Phần cứng của máy' })
    expect(within(hardwareTable).getByRole('rowheader', { name: 'Số thanh RAM' })).toBeTruthy()
    const numbers = screen.getByRole('table', { name: 'Số đo của lần đo máy' })
    expect(within(numbers).getAllByRole('row')).toHaveLength(4) // header + three numbers
    expect(screen.getByText(/Theo lần đo lúc/)).toBeTruthy()
    expect(screen.getByText(/Lắp thêm một thanh cùng loại/)).toBeTruthy()
    expect(container.textContent?.toLowerCase()).not.toContain('ngưỡng')
  })

  it('"Chưa đo máy" with a button when there is no profile; the page does not measure by itself', async () => {
    engine.profile = null
    engine.assessStatus = 422 // the start-up measurement fails, so there is still no profile
    await boot()
    await tab('Kiểm tra máy')
    expect(await screen.findByText('Chưa đo máy')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Đo máy' })).toBeTruthy()
  })

  it('choosing a tier by hand sends it, and the Mở phiên page has no machine block while the machine is fine', async () => {
    await boot()
    await tab('Kiểm tra máy')
    await numbersTable()
    chooseOption('Mức máy dùng cho phiên dịch', 'recommended')
    await act(async () => undefined)
    await waitFor(() => expect(engine.calls.some((c) => c.path === '/machine/tier')).toBe(true))
    expect(engine.calls.find((c) => c.path === '/machine/tier')?.body).toEqual({ tier: 'recommended' })
    expect(await screen.findByText('Chọn bằng tay')).toBeTruthy()
    await tab('Mở phiên')
    // U-006a Q9: a fine machine is not described on the Mở phiên page any more (only a borderline one gets a warning)
    expect(screen.queryByText('Mức khuyến nghị')).toBeNull()
    await tab('Kiểm tra máy')
    await screen.findByLabelText('Mức máy dùng cho phiên dịch')
    chooseOption('Mức máy dùng cho phiên dịch', 'auto')
    await act(async () => undefined)
    await waitFor(() => expect(engine.calls.filter((c) => c.path === '/machine/tier')).toHaveLength(2))
    expect(engine.calls.filter((c) => c.path === '/machine/tier')[1]?.body).toEqual({ tier: null })
  })

  it('the measure and tier controls are off while a session runs', async () => {
    engine.session = started()
    await boot()
    await tab('Kiểm tra máy')
    await numbersTable()
    expect((screen.getByRole('button', { name: 'Đo lại máy' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByLabelText('Mức máy dùng cho phiên dịch') as HTMLSelectElement).disabled).toBe(true)
  })

  it('409 and 422 from the forced assessment give their own sentences with the technical details closed', async () => {
    await boot()
    await tab('Kiểm tra máy')
    await numbersTable()
    engine.assessStatus = 422
    await click('Đo lại máy')
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Đo lại máy' }))
    })
    expect(await screen.findByText('Đoạn mẫu dùng để đo máy không dùng được.')).toBeTruthy()
    const details = screen.getByText('Chi tiết kỹ thuật').closest('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    expect(within(details).getByText('Mã lỗi: ERR_PACK_INVALID')).toBeTruthy()
    expect(within(details).getByText('cal_vi.wav: only 3 s')).toBeTruthy()
    expect(screen.getByText(/Theo lần đo lúc/)).toBeTruthy() // the old profile stays
  })

  it('the token is nowhere in the page or the console', async () => {
    await boot()
    await tab('Kiểm tra máy')
    await numbersTable()
    await tab('Chẩn đoán')
    expect(document.body.innerHTML).not.toContain(TOKEN)
    expect(consoleText()).not.toContain(TOKEN)
  })
})

describe('the diagnostics page', () => {
  let objectUrls: string[]
  let clicks: Array<{ href: string; download: string }>

  beforeEach(() => {
    objectUrls = []
    clicks = []
    URL.createObjectURL = () => {
      const url = `blob:fake/${objectUrls.length}`
      objectUrls.push(url)
      return url
    }
    URL.revokeObjectURL = () => undefined
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      clicks.push({ href: this.href, download: this.download })
    })
  })

  it('makes a bundle, shows only the file name, then saves exactly that file; the token goes only in the request', async () => {
    await boot()
    await tab('Chẩn đoán')
    expect(screen.getByText(/không có âm thanh/i)).toBeTruthy()
    await click('Tạo gói chẩn đoán')
    expect(await screen.findByText('diagnostics-20261027T091500.zip')).toBeTruthy()
    expect(container.textContent).not.toContain('AppData')
    expect(screen.getByText('6 tệp')).toBeTruthy()
    expect(engine.calls.find((c) => c.path === '/diagnostics/export')?.body).toEqual({ target_path: null })
    await click('Tải về máy')
    expect(await screen.findByText('Đã tải diagnostics-20261027T091500.zip về máy.')).toBeTruthy()
    const download = engine.calls.find((c) => c.path === '/diagnostics/download')
    expect(download?.query.get('file_name')).toBe('diagnostics-20261027T091500.zip')
    expect(download?.query.get('token')).toBe(TOKEN)
    expect(clicks).toEqual([{ href: 'blob:fake/0', download: 'diagnostics-20261027T091500.zip' }])
    expect(document.body.innerHTML).not.toContain(TOKEN)
    expect(consoleText()).not.toContain(TOKEN)
  })

  it('a bundle that is gone (404) says so and saves no file', async () => {
    engine.downloadStatus = 404
    await boot()
    await tab('Chẩn đoán')
    await click('Tạo gói chẩn đoán')
    await screen.findByText('diagnostics-20261027T091500.zip')
    await click('Tải về máy')
    expect(await screen.findByText('Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới.')).toBeTruthy()
    expect(objectUrls).toEqual([])
    expect(clicks).toEqual([])
  })
})

describe('H1 and W: the stream, through Main', () => {
  const noticeFrame = (seq: number, code: string) => ({
    seq,
    channel: 'notice',
    engine_wall_ms: 1_700_000_000_000 + seq,
    subtitle: null,
    notice: { session_id: SESSION_ID, level: 'info', code, detail: null, stream_ms: null },
  })

  it('session_stopped turns the running session off at once on the Mở phiên page, without waiting for any re-read', async () => {
    engine.session = started({ log_text: true })
    await boot()
    await waitFor(() => expect(FakeWebSocket.all.length).toBeGreaterThan(0))
    await act(async () => FakeWebSocket.all[0]?.open())
    expect(await screen.findByText(/Đang chạy: /)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Dừng' }) as HTMLButtonElement).disabled).toBe(false)
    const reads = engine.calls.filter((c) => c.path === '/session/current').length
    await act(async () => FakeWebSocket.all[0]?.receive(noticeFrame(1, 'session_stopped')))
    expect(screen.queryByRole('button', { name: 'Dừng' })).toBeNull()
    expect((screen.getByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement).disabled).toBe(false)
    expect(engine.calls.filter((c) => c.path === '/session/current')).toHaveLength(reads)
  })

  it('the Mở phiên page writes nothing about session_stopped (U-006c S2/S8): the button is Start again, no sentence, no alert', async () => {
    await boot()
    await waitFor(() => expect(FakeWebSocket.all.length).toBeGreaterThan(0))
    await act(async () => FakeWebSocket.all[0]?.open())
    await act(async () => FakeWebSocket.all[0]?.receive(noticeFrame(1, 'session_stopped')))
    await tab('Mở phiên')
    expect(await screen.findByRole('button', { name: 'Bắt đầu' })).toBeTruthy()
    expect(screen.queryByText('Phiên dịch đã dừng.')).toBeNull()
    expect(screen.queryAllByRole('alert').filter((a) => /dừng/i.test(a.textContent ?? ''))).toEqual([]) // nothing says it stopped
  })

  it('the label "Đang ghi chữ để đo" follows log_text of the running session, not the setting', async () => {
    engine.session = started({ log_text: true })
    engine.settings = { ...engine.settings, measurement_mode: false }
    await boot()
    await waitFor(() => expect(FakeWebSocket.all.length).toBeGreaterThan(0))
    await act(async () => FakeWebSocket.all[0]?.open())
    await tab('Mở phiên')
    expect(await screen.findByText('Đang ghi chữ để đo')).toBeTruthy()
  })

  it('replaced (1000): a new client_id, one new connection; the late close of the old socket does nothing', async () => {
    await boot()
    await waitFor(() => expect(FakeWebSocket.all.length).toBeGreaterThan(0))
    const first = FakeWebSocket.all[0] as FakeWebSocket
    await act(async () => first.open())
    const oldId = first.clientId
    await act(async () => first.closeFromServer(1000))
    expect(FakeWebSocket.all).toHaveLength(2)
    const second = FakeWebSocket.all[1] as FakeWebSocket
    expect(second.clientId).not.toBe(oldId)
    expect(sessionStorage.getItem('lt.client_id')).toBe(second.clientId)
    await act(async () => second.open())
    await act(async () => first.closeFromServer(1000))
    expect(FakeWebSocket.all).toHaveLength(2)
  })

  it('replaced twice within 10 s stops and says another window shares the connection', async () => {
    await boot()
    await waitFor(() => expect(FakeWebSocket.all.length).toBeGreaterThan(0))
    await act(async () => FakeWebSocket.all[0]?.open())
    await act(async () => FakeWebSocket.all[0]?.closeFromServer(1000))
    await act(async () => FakeWebSocket.all[1]?.open())
    await act(async () => FakeWebSocket.all[1]?.closeFromServer(1000))
    expect(FakeWebSocket.all).toHaveLength(2)
    await tab('Kết nối')
    expect(await screen.findByText(/Một cửa sổ khác đang dùng cùng kết nối/)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Kết nối lại' }) as HTMLButtonElement).disabled).toBe(false)
  })
})

describe('D1: nothing a person typed reaches the console', () => {
  it('a glossary term, its translation and a settings change appear in no console method', async () => {
    await boot()
    await tab('Thuật ngữ')
    await screen.findByLabelText('Chiều dịch')
    await act(async () => undefined)
    await click('Thêm dòng')
    fireEvent.change(await screen.findByLabelText('Thuật ngữ gốc, dòng 1'), { target: { value: 'bí-mật-gốc-77' } })
    fireEvent.change(screen.getByLabelText('Cách dịch, dòng 1'), { target: { value: 'bí-mật-dịch-88' } })
    await click('Lưu')
    await screen.findByText('Đã lưu bảng thuật ngữ.')
    await tab('Cài đặt')
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    dragSlider('Cỡ chữ', 110)
    await releaseSlider('Cỡ chữ')
    await screen.findByText('Đã lưu cài đặt.')
    const text = consoleText()
    expect(text).not.toContain('bí-mật-gốc-77')
    expect(text).not.toContain('bí-mật-dịch-88')
    expect(text).not.toContain('110')
    expect(text).not.toContain(TOKEN)
  })
})
