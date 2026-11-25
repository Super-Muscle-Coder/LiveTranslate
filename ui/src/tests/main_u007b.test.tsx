// U-007b through Main, in jsdom: real Adapters, Services and pages; a fake engine (contract 2.0.0 shapes) behind stubbed fetch / WebSocket.
// A running conversation: the language buttons, the keys, the shared timeline, the cards, the copy; the packs in Settings.
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { startTracked as start, unmountApps } from './app_roots'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const HASH = `#api=${encodeURIComponent(API)}&token=${TOKEN}`
const SESSION_ID = 's20261105T090000-a1b2'
const profile = {
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: { asr_rtf: 0.6, finalize_ms: 1331, translate_ms: 400 },
  advice: [],
  calibrated_wall_ms: 1_700_000_000_000,
  pack_fingerprint: 'x',
}
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

type Call = { method: string; path: string; body: unknown }
let calls: Call[]
let settings: Record<string, unknown>
let laneStatus: number
let activeLane: number | null
let lanesNow: Array<{ lane_id: number; source_lang: string; target_langs: string[]; pivot_used: boolean; ready: boolean }>
let running: boolean
let speechLanguages: string[]

const baseSettings = () => ({
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'conversation',
  conversation_languages: ['vi', 'en'],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1,
  subtitle_theme: 'system',
  ui_theme: 'system',
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
})
const started = () => ({ session_id: SESSION_ID, lanes: lanesNow, active_lane_id: activeLane, partials_enabled: true, tier: 'minimum', log_path: 'logs/x.jsonl', log_text: false })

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
        return Promise.resolve(json(settings))
      case 'PUT /settings':
        settings = body as Record<string, unknown>
        return Promise.resolve(json(settings))
      case 'GET /audio/devices':
        return Promise.resolve(json([]))
      case 'GET /packs/languages':
        return Promise.resolve(json({ speech_languages: speechLanguages, reachable: speechLanguages.length === 0 ? [] : [{ source_lang: 'vi', target_lang: 'en' }, { source_lang: 'en', target_lang: 'vi' }] }))
      case 'GET /packs':
        return Promise.resolve(json([]))
      case 'GET /packs/licenses':
        return Promise.resolve(json([]))
      case 'POST /session/start':
        running = true
        return Promise.resolve(json(started()))
      case 'GET /session/current':
        return Promise.resolve(json(running ? { active: true, current: started() } : { active: false, current: null }))
      case 'POST /session/lane': {
        if (laneStatus !== 200) return Promise.resolve(json({ code: laneStatus === 409 ? 'ERR_CONFLICT' : 'ERR_NOT_FOUND', message: 'm', details: null }, laneStatus))
        activeLane = (body as { lane_id: number | null }).lane_id
        return Promise.resolve(json({ active_lane_id: activeLane }))
      }
      case 'POST /session/stop':
        running = false
        return Promise.resolve(json({ session_id: SESSION_ID, ended_reason: 'user_stop', error_code: null, audio_duration_ms: 1, final_segment_count: 0, translated_segment_count: 0, chunks_dropped: 0, log_path: 'x' }))
      case 'GET /subtitles/transcript':
        return Promise.resolve(json({ session_id: null, last_seq: 0, truncated: false, messages: [] }))
      default:
        return Promise.resolve(json({ active: false, current: null }))
    }
  })
}

let sockets: FakeWebSocket[]
class FakeWebSocket {
  static readonly OPEN = 1
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: unknown }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  constructor(readonly url: URL) {
    sockets.push(this)
  }
  send() {}
  close() {
    this.readyState = 3
  }
}

let seq = 0
const send = (frame: Record<string, unknown>) => {
  const socket = sockets[sockets.length - 1]
  seq += 1
  act(() => socket?.onmessage?.({ data: JSON.stringify({ seq, engine_wall_ms: 1, ...frame }) }))
}
const subtitle = (over: Record<string, unknown>) =>
  send({ channel: 'subtitle', notice: null, subtitle: { session_id: SESSION_ID, lane_id: 1, kind: 'source_final', segment_id: 1, language: 'vi', text: 'x', stable_prefix_chars: null, stream_ms: 0, ...over } })
const notice = (code: string, detail: string | null) =>
  send({ channel: 'notice', subtitle: null, notice: { session_id: SESSION_ID, level: 'info', code, detail, stream_ms: null } })

let container: HTMLElement
const callsTo = (method: string, path: string) => calls.filter((c) => c.method === method && c.path === path)
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}
const key = async (k: string, target: Element = document.body) => {
  await act(async () => {
    fireEvent.keyDown(target, { key: k })
  })
}

async function bootAndStart() {
  stubFetch()
  await act(async () => {
    start(container, HASH)
  })
  await screen.findByRole('heading', { name: 'Mở phiên' })
  await act(async () => undefined)
  // the socket opens
  const socket = sockets[sockets.length - 1]
  await act(async () => {
    if (socket !== undefined) {
      socket.readyState = 1
      socket.onopen?.()
    }
  })
  await screen.findByRole('button', { name: /Ngôn ngữ tham gia/ })
  await click('Bắt đầu')
  await screen.findByRole('group', { name: 'Ngôn ngữ đang nghe' })
}

// The first full render in a file pays the cold cost (module warm-up, first layout pass), ~0.5 s alone and several times that on
// a busy machine, and it used to land inside the first test's 5 s budget. One throw-away boot here moves it to the hook's own
// budget (hookTimeout, 10 s); every test below is unchanged and still builds its own app from scratch.
beforeAll(async () => {
  calls = []
  sockets = []
  settings = baseSettings()
  running = false
  speechLanguages = ['vi', 'en']
  lanesNow = []
  document.body.innerHTML = '<div id="boot-root"></div>'
  vi.stubGlobal('WebSocket', FakeWebSocket)
  stubFetch()
  await act(async () => {
    start(document.getElementById('boot-root') as HTMLElement, HASH)
  })
  await screen.findByRole('heading', { name: 'Mở phiên' })
  unmountApps()
  cleanup()
  vi.unstubAllGlobals()
  sessionStorage.clear()
  localStorage.clear()
})

beforeEach(() => {
  calls = []
  sockets = []
  seq = 0
  settings = baseSettings()
  laneStatus = 200
  activeLane = 1
  running = false
  speechLanguages = ['vi', 'en']
  lanesNow = [
    { lane_id: 1, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true },
    { lane_id: 2, source_lang: 'en', target_langs: ['vi'], pivot_used: false, ready: false },
  ]
  sessionStorage.clear()
  localStorage.clear()
  document.body.innerHTML = '<div id="boot-root"></div>'
  container = document.getElementById('boot-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  for (const m of ['log', 'info', 'warn', 'error', 'debug'] as const) vi.spyOn(console, m).mockImplementation(() => undefined)
})

afterEach(() => {
  unmountApps()
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('the language buttons of a running conversation', () => {
  it('the second language is locked until its lane_ready notice; then a click switches (one POST /session/lane) and the engine notice keeps the state', async () => {
    await bootAndStart()
    const vi_ = screen.getByRole('button', { name: 'Nghe Tiếng Việt' }) as HTMLButtonElement
    const en = screen.getByRole('button', { name: 'Nghe Tiếng Anh' }) as HTMLButtonElement
    expect(vi_.getAttribute('aria-pressed')).toBe('true')
    expect(en.disabled).toBe(true)
    await key('2') // locked: nothing is sent
    await key(' ', vi_) // the only language that is ready is the one heard: nothing to move to
    expect(callsTo('POST', '/session/lane')).toHaveLength(0)
    notice('lane_ready', 'lane=2')
    await waitFor(() => expect((screen.getByRole('button', { name: 'Nghe Tiếng Anh' }) as HTMLButtonElement).disabled).toBe(false))
    await click('Nghe Tiếng Anh')
    expect(callsTo('POST', '/session/lane').map((c) => c.body)).toEqual([{ session_id: SESSION_ID, lane_id: 2 }])
    await waitFor(() => expect(screen.getByRole('button', { name: 'Nghe Tiếng Anh' }).getAttribute('aria-pressed')).toBe('true'))
    expect(document.body.textContent ?? '').toContain('Đang nghe: Tiếng Anh.')
    notice('lane_switched', 'lane=1') // the engine says the other one is heard (e.g. another window)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('true'))
  })

  it('Space goes round, a number key picks, the number of the one heard pauses ("Không nghe"), and typing in a field never switches', async () => {
    await bootAndStart()
    notice('lane_ready', 'lane=2')
    await waitFor(() => expect((screen.getByRole('button', { name: 'Nghe Tiếng Anh' }) as HTMLButtonElement).disabled).toBe(false))
    await key(' ')
    await waitFor(() => expect(callsTo('POST', '/session/lane')).toHaveLength(1))
    expect(callsTo('POST', '/session/lane')[0]?.body).toMatchObject({ lane_id: 2 })
    await key('2') // the one heard: pause
    await waitFor(() => expect(callsTo('POST', '/session/lane')).toHaveLength(2))
    expect(callsTo('POST', '/session/lane')[1]?.body).toMatchObject({ lane_id: null })
    await waitFor(() => expect(document.body.textContent ?? '').toContain('Không nghe'))
    const field = document.createElement('input')
    document.body.appendChild(field)
    await key(' ', field)
    await key('1', field)
    expect(callsTo('POST', '/session/lane')).toHaveLength(2)
    await key('1')
    await waitFor(() => expect(callsTo('POST', '/session/lane')).toHaveLength(3))
    expect(callsTo('POST', '/session/lane')[2]?.body).toMatchObject({ lane_id: 1 })
  })

  it('a refusal (409) is told in a sentence and the state stays', async () => {
    await bootAndStart()
    notice('lane_ready', 'lane=2')
    await waitFor(() => expect((screen.getByRole('button', { name: 'Nghe Tiếng Anh' }) as HTMLButtonElement).disabled).toBe(false))
    laneStatus = 409
    await click('Nghe Tiếng Anh')
    await screen.findByText('Ngôn ngữ này chưa sẵn sàng. Hãy đợi một lát rồi chọn lại.')
    expect(screen.getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('true')
  })
})

describe('the shared timeline, the cards and the copy', () => {
  const turns = () => [...container.querySelectorAll('[data-turn="true"]')].map((e) => e.textContent ?? '')

  it('the late final of the language that stopped listening goes back before the next one; each turn is a card: what was said, then its translation', async () => {
    await bootAndStart()
    subtitle({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_partial', text: 'xin chà', stable_prefix_chars: 3, stream_ms: 1000 })
    subtitle({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_partial', text: 'how are', stable_prefix_chars: 3, stream_ms: 4000 })
    subtitle({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 4500 })
    subtitle({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 5000 })
    subtitle({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 5100 })
    await waitFor(() => expect(turns().some((t) => t.includes('Bạn khỏe không?'))).toBe(true))
    const cards = turns()
    expect(cards).toHaveLength(2)
    expect(cards[0]).toContain('Xin chào.')
    expect(cards[1]).toContain('How are you?')
    expect((cards[1] ?? '').indexOf('How are you?')).toBeLessThan((cards[1] ?? '').indexOf('Bạn khỏe không?'))
    // the choice of a language to read in is gone
    expect(screen.queryByRole('radiogroup', { name: 'Đọc phụ đề bằng' })).toBeNull()
  })

  it('the copy is "[hh:mm:ss] <language spoken>: <source>" with "→ <language>: <translation>" under it; nothing is written to the settings', async () => {
    const written: string[] = []
    vi.stubGlobal('navigator', { ...window.navigator, language: 'vi-VN', clipboard: { writeText: (t: string) => (written.push(t), Promise.resolve()) } })
    await bootAndStart()
    subtitle({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    subtitle({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    subtitle({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 83000 })
    subtitle({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 83100 })
    await waitFor(() => expect(turns().some((t) => t.includes('Bạn khỏe không?'))).toBe(true))
    await click('Sao chép toàn bộ')
    await waitFor(() => expect(written).toHaveLength(1))
    expect(written[0]).toBe('[00:00:01] Tiếng Việt: Xin chào.\n→ Tiếng Anh: Hello.\n\n[00:01:23] Tiếng Anh: How are you?\n→ Tiếng Việt: Bạn khỏe không?')
    // starting the session saves the choice of languages; the unused read_language goes round unchanged (the contract keeps the field)
    expect(callsTo('PUT', '/settings').every((c) => (c.body as { read_language: unknown }).read_language === null)).toBe(true)
    expect(localStorage.length).toBe(0)
  })
})

describe('Settings > Advanced', () => {
  it('the menu has the two pages; the packs are in Settings, closed, and open on request', async () => {
    stubFetch()
    await act(async () => {
      start(container, HASH)
    })
    await screen.findByRole('heading', { name: 'Mở phiên' })
    const menu = within(screen.getByRole('navigation'))
    expect(menu.getAllByRole('button')).toHaveLength(2)
    await act(async () => {
      fireEvent.click(menu.getByRole('button', { name: 'Cài đặt' }))
    })
    await screen.findByRole('radiogroup', { name: 'Ngôn ngữ / Language' })
    expect(callsTo('GET', '/packs')).toHaveLength(0)
    const details = screen.getByText('Nâng cao').closest('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    await act(async () => {
      details.open = true
      fireEvent(details, new Event('toggle'))
    })
    await waitFor(() => expect(callsTo('GET', '/packs')).toHaveLength(1))
    expect(await screen.findByText('Thêm gói')).toBeTruthy()
  })

  // U-007c Việc 1: the button on the Open session page leads here, with the section already open.
  it('no recognition pack: "Mở trang Gói ngôn ngữ" goes to Settings with Advanced open and the packs read; with the packs there it is not shown', async () => {
    speechLanguages = []
    stubFetch()
    await act(async () => {
      start(container, HASH)
    })
    await screen.findByRole('heading', { name: 'Mở phiên' })
    await click('Mở trang Gói ngôn ngữ')
    await screen.findByRole('radiogroup', { name: 'Ngôn ngữ / Language' })
    const details = screen.getByText('Nâng cao').closest('details') as HTMLDetailsElement
    expect(details.open).toBe(true)
    await waitFor(() => expect(callsTo('GET', '/packs')).toHaveLength(1))
    expect(await screen.findByText('Thêm gói')).toBeTruthy()
    // reached from the menu later, Advanced is closed again
    const menu = within(screen.getByRole('navigation'))
    await act(async () => {
      fireEvent.click(menu.getByRole('button', { name: 'Mở phiên' }))
    })
    await screen.findByRole('heading', { name: 'Mở phiên' })
    await act(async () => {
      fireEvent.click(within(screen.getByRole('navigation')).getByRole('button', { name: 'Cài đặt' }))
    })
    await screen.findByRole('radiogroup', { name: 'Ngôn ngữ / Language' })
    expect((screen.getByText('Nâng cao').closest('details') as HTMLDetailsElement).open).toBe(false)
  })

  it('the packs for the languages are installed: the button is not on the page', async () => {
    stubFetch()
    await act(async () => {
      start(container, HASH)
    })
    await screen.findByRole('heading', { name: 'Mở phiên' })
    await screen.findByRole('button', { name: /Ngôn ngữ tham gia/ })
    expect(screen.queryByRole('button', { name: 'Mở trang Gói ngôn ngữ' })).toBeNull()
  })
})
