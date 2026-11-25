// U-005 through Main, in jsdom: real Adapters, Services and pages; a fake engine behind stubbed fetch / WebSocket, and a fake
// `pywebview` bridge. The bridge is the only difference between "the application window" and "a browser".
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { startTracked as start, unmountApps } from './app_roots'
import { ALL_PAGES } from './all_pages'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const HASH = `#api=${encodeURIComponent(API)}&token=${TOKEN}`

const profile = {
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: { asr_rtf: 0.6, finalize_ms: 1331, translate_ms: 400 },
  advice: [],
  calibrated_wall_ms: 1_700_000_000_000,
  pack_fingerprint: 'x',
}
const settings = {
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'one_way',
  conversation_languages: [],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1,
  subtitle_theme: 'system',
  ui_theme: 'system',
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
}
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

type Call = { method: string; path: string; body: unknown }
let calls: Call[]
let importStatus: number

function stubFetch() {
  vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
    const method = init.method ?? 'GET'
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : null
    calls.push({ method, path: url.pathname, body })
    switch (`${method} ${url.pathname}`) {
      case 'POST /clock/probe':
        return Promise.resolve(json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 }))
      case 'GET /machine/profile':
      case 'POST /machine/assess':
        return Promise.resolve(json(profile))
      case 'GET /settings':
      case 'PUT /settings':
        return Promise.resolve(json(settings))
      case 'GET /audio/devices':
      case 'GET /packs':
      case 'GET /packs/licenses':
        return Promise.resolve(json([]))
      case 'POST /packs/import':
        return Promise.resolve(
          importStatus === 200
            ? json({ pack_id: 'asr-vi', version: '1.0.0', replaced_version: null, files_verified: 5 })
            : json({ code: 'ERR_PACK_INVALID', message: 'm', details: 'manifest.json is missing' }, importStatus),
        )
      case 'POST /diagnostics/export': {
        const target = (body as { target_path: string | null }).target_path
        return Promise.resolve(json({ zip_path: target ?? 'C:\\ProgramData\\exports\\diagnostics-20261031T100000.zip', size_bytes: 2048, files_included: 6 }))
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

type Bridge = {
  pick_pack_archive: ReturnType<typeof vi.fn>
  pick_save_path: ReturnType<typeof vi.fn>
  open_system_settings: ReturnType<typeof vi.fn>
}
function bridge(over: Partial<Bridge> = {}): Bridge {
  return {
    pick_pack_archive: vi.fn(async () => ({ path: 'C:\\Users\\An\\Downloads\\asr-vi.zip' })),
    pick_save_path: vi.fn(async () => ({ path: 'D:\\Reports\\my-bundle.zip' })),
    open_system_settings: vi.fn(async () => null),
    ...over,
  }
}
const installBridge = (b: Bridge) => vi.stubGlobal('pywebview', { api: b })

let container: HTMLElement
let consoleText: () => string

async function boot() {
  stubFetch()
  await act(async () => {
    start(container, HASH, ALL_PAGES)
  })
  await screen.findByRole('heading', { name: 'Mở phiên' })
  await act(async () => undefined)
}
const tab = async (name: string) => {
  await act(async () => {
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Các trang' })).getByRole('button', { name }))
  })
}
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}
const callsTo = (path: string) => calls.filter((c) => c.path === path)

beforeEach(() => {
  calls = []
  importStatus = 200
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

describe('packs page', () => {
  it('browser (no bridge): the old path - a hidden file input, no dialog, nothing sent to /packs/import', async () => {
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    expect(container.querySelector('input[type="file"]')).not.toBeNull()
    expect(callsTo('/packs/import')).toEqual([])
  })

  it('application window: the dialog picks, the engine is sent exactly {archive_path}, and nothing is uploaded', async () => {
    const b = bridge()
    installBridge(b)
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    expect(container.querySelector('input[type="file"]')).toBeNull()
    await click('Thêm gói')
    expect(await screen.findByText('Đã cài gói asr-vi bản 1.0.0.')).toBeTruthy()
    expect(b.pick_pack_archive).toHaveBeenCalledOnce()
    expect(b.pick_pack_archive).toHaveBeenCalledWith()
    expect(callsTo('/packs/import')).toEqual([{ method: 'POST', path: '/packs/import', body: { archive_path: 'C:\\Users\\An\\Downloads\\asr-vi.zip' } }])
    expect(callsTo('/packs/upload')).toEqual([])
    expect(document.body.innerHTML).not.toContain(TOKEN)
    expect(consoleText()).not.toContain(TOKEN)
  })

  it('application window: closing the dialog ({path: null}) sends nothing and says nothing', async () => {
    installBridge(bridge({ pick_pack_archive: vi.fn(async () => ({ path: null })) }))
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    await click('Thêm gói')
    expect(callsTo('/packs/import')).toEqual([])
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('application window: a pack the engine refuses shows the reason of the engine', async () => {
    importStatus = 422
    installBridge(bridge())
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    await click('Thêm gói')
    expect((await screen.findByRole('alert')).textContent).toContain('manifest.json is missing')
  })

  it('application window: a bridge that returns an error object shows our sentence, never the bridge text', async () => {
    installBridge(bridge({ pick_pack_archive: vi.fn(async () => ({ code: 'ERR_INTERNAL', message: 'Traceback C:\\private\\file.py', details: null })) }))
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    await click('Thêm gói')
    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('Không mở được hộp chọn')
    expect(document.body.innerHTML).not.toContain('private')
    expect(callsTo('/packs/import')).toEqual([])
  })

  it('a bridge that appears after the page painted (event pywebviewready) switches the very same button', async () => {
    await boot()
    await tab('Gói ngôn ngữ')
    await screen.findByRole('heading', { name: 'Gói ngôn ngữ' })
    expect(container.querySelector('input[type="file"]')).not.toBeNull()
    const b = bridge()
    installBridge(b)
    await act(async () => {
      dispatchEvent(new Event('pywebviewready'))
    })
    expect(container.querySelector('input[type="file"]')).toBeNull()
    await click('Thêm gói')
    await waitFor(() => expect(b.pick_pack_archive).toHaveBeenCalledOnce())
  })
})

describe('diagnostics page', () => {
  it('application window: the dialog gets the engine file name as a suggestion and the engine writes to the chosen path', async () => {
    const b = bridge()
    installBridge(b)
    await boot()
    await tab('Chẩn đoán')
    await click('Tạo gói chẩn đoán')
    await screen.findByText('diagnostics-20261031T100000.zip')
    await click('Tải về máy')
    expect(await screen.findByText('Đã lưu my-bundle.zip.')).toBeTruthy()
    expect(b.pick_save_path).toHaveBeenCalledWith('diagnostics-20261031T100000.zip')
    expect(callsTo('/diagnostics/export').map((c) => c.body)).toEqual([{ target_path: null }, { target_path: 'D:\\Reports\\my-bundle.zip' }])
    expect(callsTo('/diagnostics/download')).toEqual([])
    expect(container.textContent).not.toContain('Reports')
  })

  it('application window: closing the save dialog writes nothing and says nothing', async () => {
    installBridge(bridge({ pick_save_path: vi.fn(async () => ({ path: null })) }))
    await boot()
    await tab('Chẩn đoán')
    await click('Tạo gói chẩn đoán')
    await screen.findByText('diagnostics-20261031T100000.zip')
    await click('Tải về máy')
    expect(callsTo('/diagnostics/export')).toHaveLength(1)
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByText(/Đã lưu|Đã tải/)).toBeNull()
  })
})
