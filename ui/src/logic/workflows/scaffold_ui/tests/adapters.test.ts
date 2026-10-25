import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createClock,
  createHostLocation,
  createHttpClient,
  createIdSource,
  createSessionStore,
  createSocketOpener,
  createTimers,
  createWindowOpener,
} from '../adapters'
import { SCAFFOLD_UI_CONFIGS as CFG } from '../configs'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const BASE = 'http://127.0.0.1:54321'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('createHttpClient', () => {
  function stubFetch(impl: (url: URL, init: RequestInit) => Promise<Response>) {
    const calls: Array<{ url: URL; init: RequestInit }> = []
    vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
      calls.push({ url, init })
      return impl(url, init)
    })
    return calls
  }

  it('sends the token in the X-LT-Token header only, never in the URL', async () => {
    const calls = stubFetch(async () => new Response('{"a":1}'))
    const r = await createHttpClient(BASE, TOKEN, CFG).send('GET', '/session/current', { query: null, body: null, timeoutMs: 5000 })
    expect(r).toEqual({ kind: 'response', label: 200, body: { a: 1 } })
    const call = calls[0]
    expect(call?.url.toString()).toBe(`${BASE}/session/current`)
    expect(call?.url.toString()).not.toContain(TOKEN)
    expect(call?.init.headers).toEqual({ 'X-LT-Token': TOKEN })
    expect(call?.init.credentials).toBe('omit')
    expect(call?.init.body).toBeNull()
  })

  it('POST sends a JSON body with a content type', async () => {
    const calls = stubFetch(async () => new Response('{}'))
    await createHttpClient(BASE, TOKEN, CFG).send('POST', '/clock/probe', { query: null, body: { x: 1 }, timeoutMs: 5000 })
    expect(calls[0]?.init.body).toBe('{"x":1}')
    expect(calls[0]?.init.headers).toEqual({ 'X-LT-Token': TOKEN, 'Content-Type': 'application/json' })
  })

  it('query values go on the URL', async () => {
    const calls = stubFetch(async () => new Response('[]'))
    await createHttpClient(BASE, TOKEN, CFG).send('GET', '/glossary', { query: { a: "b c" }, body: null, timeoutMs: 5000 })
    expect(calls[0]?.url.searchParams.get('a')).toBe('b c')
  })

  it('returns the label of an error response with its body', async () => {
    stubFetch(async () => new Response('{"code":"ERR_UNAUTHORIZED"}', { status: 401 }))
    const r = await createHttpClient(BASE, TOKEN, CFG).send('GET', '/x', { query: null, body: null, timeoutMs: 5000 })
    expect(r).toEqual({ kind: 'response', label: 401, body: { code: 'ERR_UNAUTHORIZED' } })
  })

  it('an empty or non-JSON body becomes null', async () => {
    stubFetch(async () => new Response('<html>'))
    const r = await createHttpClient(BASE, TOKEN, CFG).send('GET', '/x', { query: null, body: null, timeoutMs: 5000 })
    expect(r).toEqual({ kind: 'response', label: 200, body: null })
  })

  it('a network failure is "unreachable" and the reason carries no URL or token', async () => {
    stubFetch(async () => {
      throw new TypeError(`failed to fetch ${BASE}/x?token=${TOKEN}`)
    })
    const r = await createHttpClient(BASE, TOKEN, CFG).send('GET', '/x', { query: null, body: null, timeoutMs: 5000 })
    expect(r).toEqual({ kind: 'unreachable', reason: 'TypeError' })
  })

  it('aborts after the timeout', async () => {
    vi.useFakeTimers()
    stubFetch(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))
        }),
    )
    const pending = createHttpClient(BASE, TOKEN, CFG).send('GET', '/x', { query: null, body: null, timeoutMs: 5000 })
    await vi.advanceTimersByTimeAsync(5000 + 1)
    expect(await pending).toEqual({ kind: 'unreachable', reason: 'AbortError' })
  })
})

describe('createSocketOpener', () => {
  class FakeWebSocket {
    static readonly OPEN = 1
    static instances: FakeWebSocket[] = []
    readyState = 0
    onopen: (() => void) | null = null
    onmessage: ((e: { data: unknown }) => void) | null = null
    onclose: ((e: { code: number }) => void) | null = null
    sent: string[] = []
    closed: { code: number; reason: string } | null = null
    constructor(readonly url: URL) {
      FakeWebSocket.instances.push(this)
    }
    send(text: string) {
      this.sent.push(text)
    }
    close(code: number, reason: string) {
      this.closed = { code, reason }
    }
  }

  beforeEach(() => {
    FakeWebSocket.instances = []
    vi.stubGlobal('WebSocket', FakeWebSocket)
  })

  function open() {
    const events: string[] = []
    const conn = createSocketOpener(BASE, TOKEN, CFG).open('/ws/subtitles', { client_id: 'abc', last_seq: '5' }, {
      onOpen: () => events.push('open'),
      onText: (t) => events.push(`text:${t}`),
      onNonText: () => events.push('nontext'),
      onClose: (c) => events.push(`close:${c.code}:${c.wasOpen}`),
    })
    const ws = FakeWebSocket.instances[0] as FakeWebSocket
    return { conn, ws, events }
  }

  it('connects to ws:// on the same host with client_id, last_seq and the token in the query', () => {
    const { ws } = open()
    expect(ws.url.protocol).toBe('ws:')
    expect(ws.url.host).toBe('127.0.0.1:54321')
    expect(ws.url.pathname).toBe('/ws/subtitles')
    expect(Object.fromEntries(ws.url.searchParams)).toEqual({ client_id: 'abc', last_seq: '5', token: TOKEN })
  })

  it('maps events, tells a handshake failure (wasOpen=false) from a later drop', () => {
    const a = open()
    a.ws.onclose?.({ code: 1006 })
    expect(a.events).toEqual(['close:1006:false'])

    const b = open()
    const ws = FakeWebSocket.instances[1] as FakeWebSocket
    ws.onopen?.()
    ws.onmessage?.({ data: 'hello' })
    ws.onmessage?.({ data: new ArrayBuffer(1) })
    ws.onclose?.({ code: 1001 })
    expect(b.events).toEqual(['open', 'text:hello', 'nontext', 'close:1001:true'])
  })

  it('sendText only writes to an open socket', () => {
    const { conn, ws } = open()
    expect(conn.sendText('x')).toBe(false)
    ws.readyState = FakeWebSocket.OPEN
    expect(conn.sendText('x')).toBe(true)
    expect(ws.sent).toEqual(['x'])
  })

  it('close forwards code and reason', () => {
    const { conn, ws } = open()
    conn.close(1000, 'bye')
    expect(ws.closed).toEqual({ code: 1000, reason: 'bye' })
  })
})

describe('createSessionStore', () => {
  beforeEach(() => sessionStorage.clear())

  it('uses sessionStorage, not localStorage', () => {
    const store = createSessionStore()
    store.set('k', 'v')
    expect(sessionStorage.getItem('k')).toBe('v')
    expect(localStorage.getItem('k')).toBeNull()
    expect(store.get('k')).toBe('v')
    expect(store.get('missing')).toBeNull()
  })

  it('falls back to memory when sessionStorage throws', () => {
    vi.stubGlobal('sessionStorage', {
      getItem: () => {
        throw new Error('blocked')
      },
      setItem: () => {
        throw new Error('blocked')
      },
    })
    const store = createSessionStore()
    store.set('k', 'v')
    expect(store.get('k')).toBe('v')
  })
})

describe('createHostLocation', () => {
  it('removes the fragment from the address bar without a reload and keeps path and query', () => {
    history.replaceState(null, '', '/index.html?x=1#api=a&token=b')
    expect(location.hash).not.toBe('')
    createHostLocation().clearFragment()
    expect(location.hash).toBe('')
    expect(location.pathname + location.search).toBe('/index.html?x=1')
    expect(location.href).not.toContain('token')
  })
})

describe('ids, clock, timers', () => {
  it('client ids are 32 lowercase hex characters and differ', () => {
    const ids = createIdSource(CFG)
    const a = ids.newClientId()
    expect(a).toMatch(/^[a-f0-9]{32}$/)
    expect(a).toMatch(/^[a-z0-9-]{1,64}$/)
    expect(ids.newClientId()).not.toBe(a)
  })

  it('clock reports wall time in whole milliseconds', () => {
    vi.useFakeTimers()
    vi.setSystemTime(1_700_000_000_123)
    expect(createClock().nowWallMs()).toBe(1_700_000_000_123)
  })

  it('timers: after fires once, every repeats, cancel stops both', () => {
    vi.useFakeTimers()
    const timers = createTimers()
    let once = 0
    let repeat = 0
    timers.after(100, () => once++)
    const h = timers.every(50, () => repeat++)
    vi.advanceTimersByTime(200)
    expect([once, repeat]).toEqual([1, 4])
    timers.cancel(h)
    vi.advanceTimersByTime(200)
    expect(repeat).toBe(4)
    const h2 = timers.after(10, () => once++)
    timers.cancel(h2)
    vi.advanceTimersByTime(100)
    expect(once).toBe(1)
  })
})

describe('createWindowOpener', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('opens this page in a new tab with the launch values and view=subtitles_only in the fragment', () => {
    const child: { opener: unknown } = { opener: 'the opener' }
    const open = vi.fn(() => child)
    vi.stubGlobal('open', open)
    expect(createWindowOpener(BASE, TOKEN, CFG).openSubtitlesOnly()).toBe(true)
    expect(open).toHaveBeenCalledOnce()
    const [url, target] = open.mock.calls[0] as unknown as [string, string]
    expect(target).toBe('_blank')
    const parsed = new URL(url)
    expect(parsed.origin + parsed.pathname).toBe(location.origin + location.pathname)
    const fragment = new URLSearchParams(parsed.hash.slice(1))
    expect(fragment.get('api')).toBe(BASE)
    expect(fragment.get('token')).toBe(TOKEN)
    expect(fragment.get('view')).toBe('subtitles_only')
    expect(parsed.search).toBe('') // the token is only in the fragment, never in the query
    expect(child.opener).toBeNull() // the new tab cannot reach this one
  })

  it('a blocked pop-up (open returns null) is reported as false', () => {
    vi.stubGlobal('open', vi.fn(() => null))
    expect(createWindowOpener(BASE, TOKEN, CFG).openSubtitlesOnly()).toBe(false)
  })
})
