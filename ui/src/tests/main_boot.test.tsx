// Main driven end to end in jsdom: real Adapters and Services, real page, fake network (stubbed fetch / WebSocket).
import { act, cleanup, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { start } from '../main'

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

const engineOk = (path: string) =>
  path === '/clock/probe'
    ? new Response(JSON.stringify({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 }))
    : new Response(JSON.stringify({ active: false, current: null }))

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
      root = start(container, raw)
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

    // open the socket and push one frame; the status page counts it and acknowledges it
    await act(async () => {
      ws.open()
    })
    await screen.findByText('Đã kết nối')
    await act(async () => {
      ws.onmessage?.({
        data: JSON.stringify({
          seq: 7,
          channel: 'subtitle',
          engine_wall_ms: Date.now(),
          subtitle: {
            session_id: SESSION_ID,
            kind: 'source_final',
            segment_id: 1,
            language: 'vi',
            text: 'CÂU PHỤ ĐỀ RIÊNG TƯ',
            stable_prefix_chars: null,
            stream_ms: 100,
          },
          notice: null,
        }),
      })
    })
    expect(JSON.parse(ws.sent[0] ?? '{}')).toMatchObject({ session_id: SESSION_ID, seq: 7 })
    expect(screen.getByText('Số khung đã nhận').nextSibling?.textContent).toBe('1')

    // nothing sensitive reached the console, the DOM text or storage
    expect(consoleText()).not.toContain(TOKEN)
    expect(consoleText()).not.toContain('CÂU PHỤ ĐỀ')
    expect(document.body.textContent).not.toContain(TOKEN)
    expect(document.body.textContent).not.toContain('CÂU PHỤ ĐỀ')
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('CÂU PHỤ ĐỀ')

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
    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('Engine từ chối mã phiên')
    expect(sockets).toHaveLength(0)
    expect(document.body.textContent).not.toContain(TOKEN)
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
    expect(screen.queryByText('Kết nối tới engine')).toBeNull()
  })
})
