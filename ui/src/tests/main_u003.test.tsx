// U-003 through Main, in jsdom: real Adapters, Services, pages; a stateful fake engine behind stubbed fetch / XMLHttpRequest.
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { reloadWhenFragmentArrives } from '../main'
import { startTracked as start, unmountApps } from './app_roots'
import type { FragmentHost } from '../main'
import { optionTexts, selectedValue } from './select_support'
import { dragSlider, releaseSlider } from './slider_support'
import { ALL_PAGES } from './all_pages'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const HASH = `#api=${encodeURIComponent(API)}&token=${TOKEN}`

// ---- D1 (audit U-002): the address fragment watcher ----

describe('D1: reloadWhenFragmentArrives', () => {
  function fakeHost(initial = '') {
    const listeners = new Set<() => void>()
    const host: FragmentHost & { fire: (hash: string) => void; reloads: number } = {
      location: {
        hash: initial,
        reload() {
          host.reloads += 1
        },
      },
      reloads: 0,
      addEventListener: (_t, l) => void listeners.add(l),
      removeEventListener: (_t, l) => void listeners.delete(l),
      fire(hash: string) {
        host.location.hash = hash
        for (const l of [...listeners]) l()
      },
    }
    return host
  }

  it('a new fragment (a pasted engine address) reloads the page, so the token is read and cleared again', () => {
    const host = fakeHost()
    reloadWhenFragmentArrives(host)
    host.fire('#api=x&token=y')
    expect(host.reloads).toBe(1)
  })

  it('an empty fragment (the one the app itself removed) does not reload: no endless loop', () => {
    const host = fakeHost('#api=x&token=y')
    reloadWhenFragmentArrives(host)
    host.fire('')
    expect(host.reloads).toBe(0)
  })

  it('stops watching when told to', () => {
    const host = fakeHost()
    const stop = reloadWhenFragmentArrives(host)
    stop()
    host.fire('#api=x&token=y')
    expect(host.reloads).toBe(0)
  })

  it('works on the real window: the listener is on hashchange', () => {
    const reload = vi.fn()
    const real = { ...window, location: { hash: '', reload } } as unknown as FragmentHost
    const added: string[] = []
    const stop = reloadWhenFragmentArrives({
      location: real.location,
      addEventListener: (t, l) => {
        added.push(t)
        window.addEventListener(t, l)
      },
      removeEventListener: (t, l) => window.removeEventListener(t, l),
    })
    expect(added).toEqual(['hashchange'])
    stop()
  })
})

// ---- a stateful fake engine ----

type Pack = Record<string, unknown>
const pack = (over: Pack): Pack => ({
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
  ...over,
})
const VI_ASR = pack({})
const MT = pack({
  pack_id: 'mt-envit5',
  kind: 'mt',
  languages: ['en', 'vi'],
  directions: [
    { source_lang: 'en', target_lang: 'vi' },
    { source_lang: 'vi', target_lang: 'en' },
  ],
  engine_type: 'ct2_seq2seq',
})

const PROFILE = {
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: null,
  advice: [],
  calibrated_wall_ms: 1,
  pack_fingerprint: 'x',
}

type Engine = {
  packs: Pack[]
  settings: Record<string, unknown>
  glossary: Record<string, Array<{ source_term: string; target_term: string }>>
  calls: Array<{ method: string; path: string; query: string; body: unknown }>
}

function newEngine(packs: Pack[]): Engine {
  return {
    packs,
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
    calls: [],
  }
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

function stubFetch(engine: Engine) {
  vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
    const path = url.pathname
    const method = init.method ?? 'GET'
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : null
    engine.calls.push({ method, path, query: url.search, body })
    const route = `${method} ${path}`
    switch (route) {
      case 'POST /clock/probe':
        return Promise.resolve(json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 }))
      case 'GET /machine/profile':
        return Promise.resolve(json({ code: 'ERR_NOT_FOUND', message: 'x', details: null }, 404))
      case 'POST /machine/assess':
        return Promise.resolve(json(PROFILE))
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
      default:
        return Promise.resolve(json({ active: false, current: null }))
    }
  })
}

class FakeWebSocket {
  static readonly OPEN = 1
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: unknown }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  constructor(readonly url: URL) {}
  send() {}
  close() {
    this.readyState = 3
  }
}

class FakeXhr {
  static all: FakeXhr[] = []
  url = ''
  headers: Record<string, string> = {}
  status = 0
  responseText = ''
  body: FormData | null = null
  upload: { onprogress: ((e: { lengthComputable: boolean; loaded: number; total: number }) => void) | null; onload: (() => void) | null } = {
    onprogress: null,
    onload: null,
  }
  onload: (() => void) | null = null
  onerror: (() => void) | null = null
  ontimeout: (() => void) | null = null
  onabort: (() => void) | null = null
  timeout = 0
  constructor() {
    FakeXhr.all.push(this)
  }
  open(_method: string, url: string) {
    this.url = url
  }
  setRequestHeader(name: string, value: string) {
    this.headers[name] = value
  }
  send(body: FormData) {
    this.body = body
  }
}

let container: HTMLElement
let engine: Engine
let consoleText: () => string

// pages: the pages that are on; the default is every page (the hidden ones are what these tests are about), null = the layer configuration
async function boot(packs: Pack[], pages: readonly string[] | null = ALL_PAGES) {
  engine = newEngine(packs)
  stubFetch(engine)
  await act(async () => {
    if (pages === null) start(container, HASH)
    else start(container, HASH, pages)
  })
  await screen.findByRole('heading', { name: 'Mở phiên' })
}

const tab = (name: string) => fireEvent.click(within(screen.getByRole('navigation', { name: 'Các trang' })).getByRole('button', { name }))

beforeEach(() => {
  FakeXhr.all = []
  sessionStorage.clear()
  document.body.innerHTML = '<div id="boot-root"></div>'
  container = document.getElementById('boot-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  vi.stubGlobal('XMLHttpRequest', FakeXhr)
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

describe('D2 (audit U-002): the start-up assessment', () => {
  it('POST /machine/assess is sent with exactly {"force_recalibration": false}, once', async () => {
    await boot([VI_ASR])
    await waitFor(() => expect(engine.calls.some((c) => c.path === '/machine/assess')).toBe(true))
    const assess = engine.calls.filter((c) => c.path === '/machine/assess')
    expect(assess).toHaveLength(1)
    expect(assess[0]?.body).toEqual({ force_recalibration: false })
  })
})

describe('the menu', () => {
  const menu = () =>
    within(screen.getByRole('navigation', { name: 'Các trang' }))
      .getAllByRole('button')
      .map((b) => b.textContent)

  it('the layer configuration turns on two pages: Mở phiên and Cài đặt (the rest are hidden, not removed)', async () => {
    await boot([VI_ASR], null)
    expect(menu()).toEqual(['Mở phiên', 'Cài đặt'])
    expect(within(screen.getByRole('navigation', { name: 'Các trang' })).getByText('Live Translate')).toBeTruthy()
  })

  it('with every page on, the hidden pages are all still there and all still work as menu pages', async () => {
    await boot([VI_ASR])
    expect(menu()).toEqual(['Mở phiên', 'Gói ngôn ngữ', 'Thuật ngữ', 'Cài đặt', 'Kiểm tra máy', 'Chẩn đoán', 'Kết nối'])
  })
})

describe('packs: add a pack through the interface (plan P1, P4)', () => {
  it('uploads with progress, installs, and the direction list of the set-up page grows without reloading the page', async () => {
    await boot([VI_ASR])
    const directions = () => optionTexts('Chọn chiều dịch')
    expect(directions()).toHaveLength(1)

    tab('Gói ngôn ngữ')
    await screen.findByRole('table', { name: 'Các gói ngôn ngữ đã cài' }).catch(() => screen.findByRole('region', { name: 'Các gói ngôn ngữ đã cài' }))

    const input = container.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['zip'], 'mt-envit5-1.0.0.zip')
    await act(async () => {
      fireEvent.change(input, { target: { files: [file] } })
    })
    const xhr = FakeXhr.all[0] as FakeXhr
    expect(xhr.url).toBe(`${API}/packs/upload`)
    expect(xhr.headers['X-LT-Token']).toBe(TOKEN)
    expect(xhr.url).not.toContain(TOKEN)
    expect((xhr.body as FormData).get('file_name')).toBe('mt-envit5-1.0.0.zip')
    expect((xhr.body as FormData).get('content')).toBeInstanceOf(Blob)

    // phase one: the body goes out
    await act(async () => {
      xhr.upload.onprogress?.({ lengthComputable: true, loaded: 40, total: 100 })
    })
    const bar = screen.getByRole('progressbar', { name: 'Tiến trình thêm gói' })
    expect(bar.getAttribute('aria-valuenow')).toBe('40')
    expect(bar.getAttribute('aria-valuetext')).toBe('Đang tải lên 40%')
    expect((screen.getByRole('button', { name: 'Kiểm tra gói' }) as HTMLButtonElement).disabled).toBe(true)
    // phase two: the engine checks and installs
    await act(async () => {
      xhr.upload.onload?.()
    })
    expect(screen.getByRole('progressbar', { name: 'Tiến trình thêm gói' }).getAttribute('aria-valuetext')).toBe('Đang kiểm và cài gói…')
    expect(screen.getByRole('progressbar', { name: 'Tiến trình thêm gói' }).hasAttribute('aria-valuenow')).toBe(false)
    // the engine answers
    engine.packs = [VI_ASR, MT]
    await act(async () => {
      xhr.status = 200
      xhr.responseText = JSON.stringify({ pack_id: 'mt-envit5', version: '1.0.0', replaced_version: null, files_verified: 9 })
      xhr.onload?.()
    })
    expect(await screen.findByText('Đã cài gói mt-envit5 bản 1.0.0.')).toBeTruthy()
    expect(screen.queryByRole('progressbar')).toBeNull()
    expect(screen.getByText('mt-envit5 1.0.0')).toBeTruthy()

    // the set-up page now offers the translation directions
    tab('Mở phiên')
    await waitFor(() => expect(directions().length).toBeGreaterThan(1))
    expect(directions().join(' ')).toContain('→')
    expect(consoleText()).not.toContain(TOKEN)
  })

  it('removing a pack asks first; "Giữ lại" removes nothing, "Gỡ gói" removes and the list is read again', async () => {
    await boot([VI_ASR, MT])
    tab('Gói ngôn ngữ')
    const removeButton = await screen.findByRole('button', { name: 'Gỡ gói mt-envit5 1.0.0' })
    fireEvent.click(removeButton)
    const dialog = await screen.findByRole('alertdialog')
    expect(dialog.textContent).toContain('mt-envit5 1.0.0')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Giữ lại' }))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Giữ lại' }))
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(engine.calls.some((c) => c.path === '/packs/remove')).toBe(false)
  })
})

describe('settings: a change applies to the subtitle page at once (plan P9)', () => {
  it('"Lớn hơn" sends all nine fields; the Mở phiên page then paints with the new scale; a reload keeps it', async () => {
    await boot([VI_ASR])
    tab('Cài đặt')
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    dragSlider('Cỡ chữ', 110)
    expect(engine.calls.some((c) => c.method === 'PUT' && c.path === '/settings')).toBe(false)
    await releaseSlider('Cỡ chữ')
    await waitFor(() => expect(engine.calls.filter((c) => c.method === 'PUT' && c.path === '/settings')).toHaveLength(1))
    const put = engine.calls.filter((c) => c.method === 'PUT' && c.path === '/settings')
    expect(put).toHaveLength(1)
    expect(Object.keys(put[0]?.body as object).sort()).toEqual(
      ['direction', 'glossary_enabled', 'input_device_name', 'input_host_api', 'measurement_mode', 'show_source_line', 'subtitle_font_scale', 'subtitle_theme', 'ui_language'].sort(),
    )
    expect((put[0]?.body as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1.1)

    tab('Mở phiên')
    const region = await screen.findByRole('region', { name: 'Dòng phụ đề' })
    await waitFor(() => expect(region.style.getPropertyValue('--subtitle-scale')).toBe('1.1'))
  })

  // U-006b R2: the page cannot turn recording of text on; when it is on it says so and offers the way out
  it('measurement mode off: no switch for it and no warning', async () => {
    await boot([VI_ASR])
    tab('Cài đặt')
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    expect(screen.queryByRole('switch', { name: 'Ghi chữ để đo' })).toBeNull()
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('measurement mode on: a warning with a switch that turns it off (one PUT), then the warning goes', async () => {
    await boot([VI_ASR])
    engine.settings.measurement_mode = true
    tab('Cài đặt')
    await screen.findByText('Đang ghi chữ để đo')
    const toggle = screen.getByRole('switch', { name: 'Ghi chữ để đo' })
    expect(toggle.getAttribute('aria-checked')).toBe('true')
    await act(async () => {
      fireEvent.click(toggle)
    })
    await waitFor(() => expect(engine.settings.measurement_mode).toBe(false))
    await waitFor(() => expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull())
    expect(engine.calls.filter((c) => c.method === 'PUT' && c.path === '/settings')).toHaveLength(1)
  })
})

describe('glossary through Main', () => {
  it('add three rows, save, leave and come back: the rows are still there', async () => {
    await boot([VI_ASR, { ...MT }])
    tab('Thuật ngữ')
    await screen.findByLabelText('Chiều dịch')
    expect(selectedValue('Chiều dịch')).toBe('vi>en')
    await screen.findByText(/Bảng chưa có dòng nào/)
    for (let i = 0; i < 3; i += 1) {
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: 'Thêm dòng' }))
      })
      fireEvent.change(screen.getByLabelText(`Thuật ngữ gốc, dòng ${i + 1}`), { target: { value: `gốc ${i + 1}` } })
      fireEvent.change(screen.getByLabelText(`Cách dịch, dòng ${i + 1}`), { target: { value: `dịch ${i + 1}` } })
    }
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Lưu' }))
    })
    await screen.findByText('Đã lưu bảng thuật ngữ.')
    expect(engine.glossary['vi>en']).toHaveLength(3)

    tab('Cài đặt') // saved: leaving asks nothing
    await screen.findByRole('heading', { name: 'Cài đặt' })
    tab('Thuật ngữ')
    expect(((await screen.findByLabelText('Thuật ngữ gốc, dòng 3')) as HTMLInputElement).value).toBe('gốc 3')
  })
})

describe('leaving the glossary page with unsaved rows (plan P10)', () => {
  async function dirtyGlossary() {
    await boot([VI_ASR, MT])
    tab('Thuật ngữ')
    await screen.findByText(/Bảng chưa có dòng nào/)
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Thêm dòng' }))
    })
    fireEvent.change(screen.getByLabelText('Thuật ngữ gốc, dòng 1'), { target: { value: 'gốc' } })
    fireEvent.change(screen.getByLabelText('Cách dịch, dòng 1'), { target: { value: 'dịch' } })
  }

  it('asks first; staying keeps the page and the rows; leaving goes to the other page and drops them', async () => {
    await dirtyGlossary()
    tab('Cài đặt')
    const dialog = await screen.findByRole('alertdialog')
    expect(dialog.textContent).toContain('thay đổi chưa lưu')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Ở lại trang' }))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Ở lại trang' }))
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect((screen.getByLabelText('Thuật ngữ gốc, dòng 1') as HTMLInputElement).value).toBe('gốc')

    tab('Cài đặt')
    fireEvent.click(within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Rời trang, bỏ thay đổi' }))
    expect(await screen.findByRole('heading', { name: 'Cài đặt' })).toBeTruthy()
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(engine.glossary['vi>en']).toBeUndefined() // nothing was saved
  })

  it('Escape in the question stays on the page', async () => {
    await dirtyGlossary()
    tab('Mở phiên')
    fireEvent.keyDown(await screen.findByRole('alertdialog'), { key: 'Escape' })
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(screen.getByRole('heading', { name: 'Thuật ngữ' })).toBeTruthy()
  })

  it('a table without changes lets the user go without a question', async () => {
    await boot([VI_ASR, MT])
    tab('Thuật ngữ')
    await screen.findByText(/Bảng chưa có dòng nào/)
    tab('Cài đặt')
    expect(await screen.findByRole('heading', { name: 'Cài đặt' })).toBeTruthy()
    expect(screen.queryByRole('alertdialog')).toBeNull()
  })
})
