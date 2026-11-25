// Main driven end to end in jsdom: real Adapters and Services, real page, fake network (stubbed fetch / WebSocket).
import { act, cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { startTracked as start, unmountApps } from './app_roots'
import { ALL_PAGES } from './all_pages'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const SESSION_ID = 's20261024T090000-a1b2'

let order: string[]
let sockets: FakeWebSocket[]
let fetchCalls: Array<{ url: string; headers: Record<string, string> }>

class FakeWebSocket {
  static readonly OPEN = 1
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: unknown }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  sent: string[] = []
  constructor(readonly url: URL) {
    order.push('websocket')
    sockets.push(this)
  }
  send(text: string) {
    this.sent.push(text)
  }
  close() {
    this.readyState = 3
  }
  open() {
    this.readyState = 1
    this.onopen?.()
  }
}

function stubEngine(handler: (path: string) => Response | Promise<Response>) {
  vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
    order.push(`fetch:${url.pathname}`)
    fetchCalls.push({ url: url.toString(), headers: init.headers as Record<string, string> })
    return Promise.resolve(handler(url.pathname))
  })
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const PROFILE = {
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: null,
  advice: [],
  calibrated_wall_ms: 1,
  pack_fingerprint: 'x',
}
const SETTINGS = {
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

const engineOk = (path: string) => {
  switch (path) {
    case '/clock/probe':
      return json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 })
    case '/subtitles/transcript':
      return json({ session_id: null, last_seq: 0, truncated: false, messages: [] })
    case '/machine/profile':
      return json({ code: 'ERR_NOT_FOUND', message: 'x', details: null }, 404)
    case '/machine/assess':
      return json(PROFILE)
    case '/settings':
      return json(SETTINGS)
    case '/audio/devices':
      return json([])
    case '/packs':
      return json([])
    case '/packs/languages':
      return json({ speech_languages: [], reachable: [] })
    default:
      return json({ active: false, current: null })
  }
}

let container: HTMLElement
let consoleText: () => string

beforeEach(() => {
  order = []
  sockets = []
  fetchCalls = []
  sessionStorage.clear()
  document.body.innerHTML = '<div id="boot-root"></div>'
  container = document.getElementById('boot-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((m) => vi.spyOn(console, m).mockImplementation(() => undefined))
  consoleText = () => spies.flatMap((s) => s.mock.calls.flat()).map(String).join(' ')
  // Record the moment the address bar loses its fragment.
  const original = history.replaceState.bind(history)
  vi.spyOn(history, 'replaceState').mockImplementation((...args) => {
    order.push('replaceState')
    original(...args)
  })
})

afterEach(() => {
  unmountApps()
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  history.replaceState(null, '', '/')
})

describe('Main with valid launch values', () => {
  it('removes the fragment BEFORE any network use, then connects for real', async () => {
    history.replaceState(null, '', `/#api=${encodeURIComponent(API)}&token=${TOKEN}`)
    order.length = 0
    stubEngine(engineOk)
    const raw = window.location.hash
    expect(raw).toContain(TOKEN)

    let root: ReturnType<typeof start> | undefined
    await act(async () => {
      root = start(container, raw, ALL_PAGES)
    })
    await waitFor(() => expect(sockets).toHaveLength(1))

    expect(order[0]).toBe('replaceState')
    expect(order.indexOf('replaceState')).toBeLessThan(order.findIndex((e) => e.startsWith('fetch:')))
    expect(order.indexOf('replaceState')).toBeLessThan(order.indexOf('websocket'))
    expect(window.location.hash).toBe('')
    expect(window.location.href).not.toContain(TOKEN)

    // token lives in sessionStorage only
    expect(sessionStorage.getItem('lt.token')).toBe(TOKEN)
    expect(localStorage.length).toBe(0)

    // HTTP carries the token in the header, never in the URL; the WebSocket carries it in the query (contract)
    expect(fetchCalls.length).toBeGreaterThan(0)
    for (const call of fetchCalls) {
      expect(call.headers['X-LT-Token']).toBe(TOKEN)
      expect(call.url).not.toContain(TOKEN)
    }
    const ws = sockets[0] as FakeWebSocket
    expect(ws.url.searchParams.get('token')).toBe(TOKEN)
    expect(ws.url.searchParams.get('last_seq')).toBe('0')
    expect(ws.url.searchParams.get('client_id')).toMatch(/^[a-z0-9-]{1,64}$/)

    // open the socket and push one frame; the connection page counts it, the subtitle page paints it, then acknowledges it
    await act(async () => {
      ws.open()
    })
    fireEvent.click(screen.getByRole('button', { name: 'Kết nối' }))
    await waitFor(() => expect(screen.getAllByText('Đã kết nối').length).toBeGreaterThan(0))
    const frame = {
      seq: 7,
      channel: 'subtitle',
      engine_wall_ms: Date.now(),
      subtitle: {
        session_id: SESSION_ID,
        lane_id: 1,
        kind: 'source_final',
        segment_id: 1,
        language: 'vi',
        text: 'CÂU PHỤ ĐỀ RIÊNG TƯ',
        stable_prefix_chars: null,
        stream_ms: 100,
      },
      notice: null,
    }
    await act(async () => {
      ws.onmessage?.({ data: JSON.stringify(frame) })
    })
    // received is not painted: no acknowledgement yet
    expect(ws.sent).toHaveLength(0)

    expect(screen.getByText('Số khung đã nhận').nextSibling?.textContent).toBe('1')
    fireEvent.click(screen.getByRole('button', { name: 'Mở phiên' }))
    expect((await screen.findAllByText('CÂU PHỤ ĐỀ RIÊNG TƯ')).length).toBeGreaterThan(0) // drawn, and (settled) in the log for screen readers
    // painted (two animation frames after the commit) -> exactly one render_ack for seq 7
    await waitFor(() => expect(ws.sent).toHaveLength(1))
    expect(JSON.parse(ws.sent[0] ?? '{}')).toMatchObject({ session_id: SESSION_ID, seq: 7 })
    expect(Object.keys(JSON.parse(ws.sent[0] ?? '{}')).sort()).toEqual(['client_id', 'rendered_wall_ms', 'seq', 'session_id'])

    // the subtitle text is in the page, and nowhere else: not in the console, not in storage, token nowhere
    expect(consoleText()).not.toContain(TOKEN)
    expect(consoleText()).not.toContain('CÂU PHỤ ĐỀ')
    expect(document.body.textContent).not.toContain(TOKEN)
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('CÂU PHỤ ĐỀ')
    expect(JSON.stringify({ ...localStorage })).not.toContain('CÂU PHỤ ĐỀ')

    await act(async () => {
      root?.unmount()
    })
  })

  it('survives a reload: no fragment, values come from the tab\'s sessionStorage', async () => {
    sessionStorage.setItem('lt.api', API)
    sessionStorage.setItem('lt.token', TOKEN)
    stubEngine(engineOk)
    await act(async () => {
      start(container, '')
    })
    await waitFor(() => expect(sockets).toHaveLength(1))
    expect(order).not.toContain('replaceState')
  })

  it('a refused token shows the engine\'s refusal on the page and opens no socket', async () => {
    stubEngine(() => new Response(JSON.stringify({ code: 'ERR_UNAUTHORIZED', message: 'x', details: null }), { status: 401 }))
    await act(async () => {
      start(container, `#api=${encodeURIComponent(API)}&token=${TOKEN}`)
    })
    await waitFor(() => expect(screen.getAllByRole('alert').some((a) => a.textContent?.includes('Engine từ chối mã phiên'))).toBe(true))
    expect(sockets).toHaveLength(0)
    expect(document.body.textContent).not.toContain(TOKEN)
  })
})

describe('Main: start-up calls (U-006e: no second subtitle window)', () => {
  it('the main window asks for the machine profile once the connection is ok, and shows the Mở phiên page first', async () => {
    stubEngine(engineOk)
    await act(async () => {
      start(container, `#api=${encodeURIComponent(API)}&token=${TOKEN}`)
    })
    expect(await screen.findByRole('heading', { name: 'Mở phiên' })).toBeTruthy()
    await waitFor(() => expect(fetchCalls.some((c) => c.url.includes('/machine/assess'))).toBe(true))
    expect(fetchCalls.filter((c) => c.url.includes('/machine/assess'))).toHaveLength(1)
    expect(screen.getByRole('navigation', { name: 'Các trang' })).toBeTruthy()
  })

  it('(f) a fragment that still carries view=subtitles_only (an old link) opens the ordinary app: menu, Bắt đầu, machine check; its own client_id', async () => {
    sessionStorage.setItem('lt.client_id', 'copied-from-another-tab')
    stubEngine(engineOk)
    await act(async () => {
      start(container, `#api=${encodeURIComponent(API)}&token=${TOKEN}&view=subtitles_only`)
    })
    expect(await screen.findByRole('heading', { name: 'Mở phiên' })).toBeTruthy()
    expect(screen.getByRole('navigation', { name: 'Các trang' })).toBeTruthy()
    await waitFor(() => expect(sockets).toHaveLength(1))
    const id = sockets[0]?.url.searchParams.get('client_id')
    expect(id).not.toBe('copied-from-another-tab')
    expect(sessionStorage.getItem('lt.client_id')).toBe(id)
    await waitFor(() => expect(fetchCalls.some((c) => c.url.includes('/machine/assess'))).toBe(true))
    // nothing of the old view is kept for the tab
    expect(sessionStorage.getItem('lt.view')).toBeNull()
  })

  it('the transcript is read before the stream opens, and the stream asks to continue from its last_seq (no gap, no repeat)', async () => {
    stubEngine((path) =>
      path === '/subtitles/transcript'
        ? json({ session_id: SESSION_ID, last_seq: 17, truncated: false, messages: [] })
        : engineOk(path),
    )
    await act(async () => {
      start(container, `#api=${encodeURIComponent(API)}&token=${TOKEN}`)
    })
    await waitFor(() => expect(sockets).toHaveLength(1))
    expect(order.indexOf('fetch:/subtitles/transcript')).toBeGreaterThanOrEqual(0)
    expect(order.indexOf('fetch:/subtitles/transcript')).toBeLessThan(order.indexOf('websocket'))
    expect(sockets[0]?.url.searchParams.get('last_seq')).toBe('17')
  })

  it('two windows with a copied sessionStorage get two different client_ids, so neither replaces the other', async () => {
    stubEngine(engineOk)
    sessionStorage.setItem('lt.client_id', 'shared-id')
    sessionStorage.setItem('lt.api', API)
    sessionStorage.setItem('lt.token', TOKEN)
    await act(async () => {
      start(container, '') // the first window: a reload, keeps the stored id
    })
    await waitFor(() => expect(sockets).toHaveLength(1))
    cleanup()
    document.body.innerHTML = '<div id="boot-root-3"></div>'
    await act(async () => {
      start(document.getElementById('boot-root-3') as HTMLElement, `#api=${encodeURIComponent(API)}&token=${TOKEN}`)
    })
    await waitFor(() => expect(sockets).toHaveLength(2))
    expect(sockets[0]?.url.searchParams.get('client_id')).toBe('shared-id')
    expect(sockets[1]?.url.searchParams.get('client_id')).not.toBe('shared-id')
  })
})

describe('Main with missing or wrong launch values (startup failure screen)', () => {
  it.each([
    ['no fragment and nothing stored', '', 'api, token'],
    ['token missing', `#api=${encodeURIComponent(API)}`, 'token'],
    ['api missing', `#token=${TOKEN}`, 'api'],
    ['api on a foreign host', `#api=${encodeURIComponent('http://evil.example:80')}&token=${TOKEN}`, 'api'],
  ])('%s -> names the missing value, no network use, nothing else rendered', async (_name, hash, names) => {
    stubEngine(engineOk)
    await act(async () => {
      start(container, hash)
    })
    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('Không khởi động được giao diện')
    expect(alert.textContent).toContain(`Thiếu hoặc sai giá trị khởi động: ${names}`)
    expect(fetchCalls).toHaveLength(0)
    expect(sockets).toHaveLength(0)
    expect(screen.queryByText('Chuẩn bị phiên')).toBeNull()
  })
})
