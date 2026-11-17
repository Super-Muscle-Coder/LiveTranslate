import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createConnectEngineAdapters } from '../adapters'
import { CONNECT_ENGINE_CONFIGS } from '../configs'
import type { StreamMessage } from '../entities'
import type { CallResult } from '../../../shared/results'
import {
  FakeHttp,
  FakeIds,
  FakeSockets,
  FakeStore,
  FakeTimers,
  SESSION_ID,
  displayItem,
  errorBody,
  labelled,
  ok,
  sessionNotice,
  sessionState,
  streamMessage,
  unreachable,
} from './support'
import type { Transport } from '../../../shared/resources'

function build(handler: (t: { path: string }) => Transport) {
  const http = new FakeHttp(handler)
  const sockets = new FakeSockets()
  const timers = new FakeTimers()
  const store = new FakeStore()
  const adapters = createConnectEngineAdapters(
    { http, sockets, store, timers, clock: timers, ids: new FakeIds(), freshClientId: false },
    CONNECT_ENGINE_CONFIGS,
  )
  return { adapters, http, sockets, store }
}

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

describe('getSessionState (GET /session/current)', () => {
  it('sends no body and no query', async () => {
    const { adapters, http } = build(() => ok(sessionState(false)))
    await adapters.getSessionState()
    expect(http.calls).toEqual([{ method: 'GET', path: '/session/current', query: null, body: null }])
  })

  it('label 200 with a valid body is ok', async () => {
    const { adapters } = build(() => ok(sessionState(true)))
    const r = await adapters.getSessionState()
    expect(r.kind).toBe('ok')
    if (r.kind === 'ok') {
      expect(r.label).toBe(200)
      expect(r.data.active).toBe(true)
      expect(r.data.current?.lanes).toEqual([{ lane_id: 1, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true }])
      expect(r.data.current?.active_lane_id).toBe(1)
    }
  })

  it.each([
    [401, 'ERR_UNAUTHORIZED'],
    [500, 'ERR_INTERNAL'],
  ])('label %i with its declared code is a declared_error', async (label, code) => {
    const { adapters } = build(() => labelled(label, errorBody(code)))
    const r = await adapters.getSessionState()
    expect(r).toEqual({ kind: 'declared_error', label, error: errorBody(code) })
  })

  it('unreachable', async () => {
    const { adapters } = build(() => unreachable)
    expect((await adapters.getSessionState()).kind).toBe('unreachable')
  })

  it('a label that is not declared is a contract violation', async () => {
    const { adapters } = build(() => labelled(404, errorBody('ERR_NOT_FOUND')))
    expect((await adapters.getSessionState()).kind).toBe('contract_violation')
  })

  it.each([
    ['missing field', { active: true }],
    ['wrong type', { active: 'yes', current: null }],
    ['not an object', [1, 2]],
    ['null body', null],
    ['bad session id', { active: true, current: { ...sessionState(true).current, session_id: 'x' } }],
    ['bad tier', { active: true, current: { ...sessionState(true).current, tier: 'huge' } }],
    ['undefined lanes', { active: true, current: { ...sessionState(true).current, lanes: null } }],
    ['no lane', { active: true, current: { ...sessionState(true).current, lanes: [] } }],
    ['more lanes than max_lanes', { active: true, current: { ...sessionState(true).current, lanes: [1, 2, 3, 4].map((n) => ({ lane_id: n, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true })) } }],
    ['lane_id 0', { active: true, current: { ...sessionState(true).current, lanes: [{ lane_id: 0, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true }] } }],
  ])('body with %s is a contract violation', async (_name, body) => {
    const { adapters } = build(() => ok(body))
    expect((await adapters.getSessionState()).kind).toBe('contract_violation')
  })

  it('declared label but a different code in the body is a contract violation', async () => {
    const { adapters } = build(() => labelled(401, errorBody('ERR_INTERNAL')))
    expect((await adapters.getSessionState()).kind).toBe('contract_violation')
  })

  it('declared error label with a malformed error body is a contract violation', async () => {
    const { adapters } = build(() => labelled(401, { code: 'ERR_UNAUTHORIZED' }))
    expect((await adapters.getSessionState()).kind).toBe('contract_violation')
  })

  it('extra fields are dropped, not rejected', async () => {
    const body = { ...sessionState(true), extra: 1, current: { ...sessionState(true).current, more: 'x' } }
    const { adapters } = build(() => ok(body))
    const r = await adapters.getSessionState()
    expect(r.kind).toBe('ok')
    if (r.kind === 'ok') {
      expect(Object.keys(r.data).sort()).toEqual(['active', 'current'])
      expect(Object.keys(r.data.current ?? {}).sort()).toEqual([
        'active_lane_id',
        'lanes',
        'log_path',
        'log_text',
        'partials_enabled',
        'session_id',
        'tier',
      ])
    }
  })

  it('logs a contract violation without leaking the body', async () => {
    const { adapters } = build(() => ok({ active: 'secret-text', current: null }))
    await adapters.getSessionState()
    const logged = vi.mocked(console.error).mock.calls.flat().join(' ')
    expect(logged).toContain('contract violation')
    expect(logged).not.toContain('secret-text')
  })
})

describe('probeClock (POST /clock/probe)', () => {
  const reply = { client_wall_ms: 5, engine_wall_ms: 7 }

  it('sends exactly the contract fields', async () => {
    const { adapters, http } = build(() => ok(reply))
    await adapters.probeClock({ client_id: 'abc', client_wall_ms: 5 })
    expect(http.calls).toEqual([
      { method: 'POST', path: '/clock/probe', query: null, body: { client_id: 'abc', client_wall_ms: 5 } },
    ])
  })

  it('label 200 is ok and extra reply fields are dropped', async () => {
    const { adapters } = build(() => ok({ ...reply, extra: true }))
    expect(await adapters.probeClock({ client_id: 'abc', client_wall_ms: 5 })).toEqual({
      kind: 'ok',
      label: 200,
      data: reply,
    })
  })

  it.each([
    [400, 'ERR_VALIDATION'],
    [401, 'ERR_UNAUTHORIZED'],
    [500, 'ERR_INTERNAL'],
  ])('label %i is a declared_error', async (label, code) => {
    const { adapters } = build(() => labelled(label, errorBody(code)))
    expect((await adapters.probeClock({ client_id: 'a', client_wall_ms: 1 })).kind).toBe('declared_error')
  })

  it('unreachable, undeclared label, bad body, unsafe integer', async () => {
    const run = async (t: Transport) =>
      (await build(() => t).adapters.probeClock({ client_id: 'a', client_wall_ms: 1 })).kind
    expect(await run(unreachable)).toBe('unreachable')
    expect(await run(labelled(409, errorBody('ERR_CONFLICT')))).toBe('contract_violation')
    expect(await run(ok({ client_wall_ms: 1 }))).toBe('contract_violation')
    expect(await run(ok({ client_wall_ms: 'x', engine_wall_ms: 2 }))).toBe('contract_violation')
    expect(await run(ok({ client_wall_ms: 1, engine_wall_ms: 2 ** 53 }))).toBe('contract_violation')
    expect(await run(ok({ client_wall_ms: 1.5, engine_wall_ms: 2 }))).toBe('contract_violation')
  })
})

describe('ensureClientId', () => {
  it('creates, stores and reuses the id', () => {
    const { adapters, store } = build(() => ok(null))
    const first = adapters.ensureClientId()
    expect(first).toMatch(/^[a-z0-9-]{1,64}$/)
    expect(store.get(CONNECT_ENGINE_CONFIGS.clientIdStorageKey)).toBe(first)
    expect(adapters.ensureClientId()).toBe(first)
  })

  it('replaces a stored id of the wrong shape', () => {
    const { adapters, store } = build(() => ok(null))
    store.set(CONNECT_ENGINE_CONFIGS.clientIdStorageKey, 'NOT VALID!')
    expect(adapters.ensureClientId()).toMatch(/^[a-z0-9-]{1,64}$/)
  })
})

describe('ensureClientId with a fresh id demanded (a tab opened with a fragment, plan U-002 Q6)', () => {
  function buildFresh(storedId: string | null) {
    const store = new FakeStore()
    if (storedId !== null) store.set(CONNECT_ENGINE_CONFIGS.clientIdStorageKey, storedId)
    const timers = new FakeTimers()
    const adapters = createConnectEngineAdapters(
      { http: new FakeHttp(() => ok(null)), sockets: new FakeSockets(), store, timers, clock: timers, ids: new FakeIds(), freshClientId: true },
      CONNECT_ENGINE_CONFIGS,
    )
    return { adapters, store }
  }

  it('does not reuse a client_id copied from the opener tab: makes a new one and stores it', () => {
    const { adapters, store } = buildFresh('copied-from-opener')
    const id = adapters.ensureClientId()
    expect(id).not.toBe('copied-from-opener')
    expect(store.get(CONNECT_ENGINE_CONFIGS.clientIdStorageKey)).toBe(id)
  })

  it('renews only once per page load: a later connect() keeps the id', () => {
    const { adapters } = buildFresh('copied-from-opener')
    const first = adapters.ensureClientId()
    expect(adapters.ensureClientId()).toBe(first)
    expect(adapters.ensureClientId()).toBe(first)
  })
})

describe('openSubscription (WS /ws/subtitles)', () => {
  function subscribe() {
    const ctx = build(() => ok(null))
    const frames: CallResult<StreamMessage>[] = []
    const events: string[] = []
    const sub = ctx.adapters.openSubscription(
      { client_id: 'abc', last_seq: 7 },
      {
        onOpen: () => events.push('open'),
        onFrame: (r) => frames.push(r),
        onClose: (c) => events.push(`close:${c.code}:${c.wasOpen}`),
      },
    )
    return { ...ctx, frames, events, sub, socket: ctx.sockets.last() }
  }

  it('opens the contract path with exactly client_id and last_seq', () => {
    const { socket } = subscribe()
    expect(socket.path).toBe('/ws/subtitles')
    expect(socket.query).toEqual({ client_id: 'abc', last_seq: '7' })
  })

  it('a valid frame is ok, extra fields dropped, both channels accepted', () => {
    const { socket, frames } = subscribe()
    socket.serverOpens()
    socket.serverSends({ ...streamMessage(1), extra: 'x', subtitle: { ...displayItem(), extra: 'y' } })
    socket.serverSends(streamMessage(2, { channel: 'notice', subtitle: null, notice: sessionNotice() }))
    expect(frames.map((f) => f.kind)).toEqual(['ok', 'ok'])
    const first = frames[0]
    if (first?.kind === 'ok') {
      expect(Object.keys(first.data).sort()).toEqual(['channel', 'engine_wall_ms', 'notice', 'seq', 'subtitle'])
      expect(Object.keys(first.data.subtitle ?? {})).not.toContain('extra')
    }
  })

  it.each([
    ['not JSON', 'oops {'],
    ['array', [1]],
    ['missing seq', { channel: 'subtitle', engine_wall_ms: 1, subtitle: null, notice: null }],
    ['unsafe seq', streamMessage(2 ** 60)],
    ['negative seq', streamMessage(-1)],
    ['fractional seq', streamMessage(1.5)],
    ['unknown channel', streamMessage(1, { channel: 'video' })],
    ['subtitle with bad kind', streamMessage(1, { subtitle: displayItem({ kind: 'other' }) })],
    ['subtitle with segment_id 0', streamMessage(1, { subtitle: displayItem({ segment_id: 0 }) })],
    ['subtitle with bad language', streamMessage(1, { subtitle: displayItem({ language: 'VIE' }) })],
    ['subtitle text not a string', streamMessage(1, { subtitle: displayItem({ text: 5 }) })],
    ['subtitle with negative stream_ms', streamMessage(1, { subtitle: displayItem({ stream_ms: -1 }) })],
    ['notice with unknown code', streamMessage(1, { notice: sessionNotice({ code: 'nope' }) })],
    ['notice with unknown level', streamMessage(1, { notice: sessionNotice({ level: 'fatal' }) })],
    ['subtitle key missing', { seq: 1, channel: 'subtitle', engine_wall_ms: 1, notice: null }],
  ])('%s is a contract violation', (_name, frame) => {
    const { socket, frames } = subscribe()
    socket.serverOpens()
    socket.serverSends(frame)
    expect(frames.map((f) => f.kind)).toEqual(['contract_violation'])
  })

  it('a binary frame is a contract violation', () => {
    const { socket, frames } = subscribe()
    socket.serverOpens()
    socket.serverSendsBinary()
    expect(frames.map((f) => f.kind)).toEqual(['contract_violation'])
  })

  it('subtitle text never reaches the console', () => {
    const { socket } = subscribe()
    socket.serverOpens()
    socket.serverSends(streamMessage(1, { subtitle: displayItem({ text: 'PRIVATE WORDS', kind: 'bogus' }) }))
    const logged = vi.mocked(console.error).mock.calls.flat().join(' ')
    expect(logged).not.toContain('PRIVATE WORDS')
  })

  it('reports open and close with wasOpen', () => {
    const { socket, events } = subscribe()
    socket.serverOpens()
    socket.serverCloses(1001)
    expect(events).toEqual(['open', 'close:1001:true'])
  })

  it('sendRenderAck writes exactly the four contract fields', () => {
    const { socket, sub } = subscribe()
    expect(sub.sendRenderAck({ client_id: 'abc', session_id: SESSION_ID, seq: 3, rendered_wall_ms: 99 })).toBe(false)
    socket.serverOpens()
    expect(sub.sendRenderAck({ client_id: 'abc', session_id: SESSION_ID, seq: 3, rendered_wall_ms: 99 })).toBe(true)
    expect(JSON.parse(socket.sent[0] ?? 'null')).toEqual({
      client_id: 'abc',
      session_id: SESSION_ID,
      seq: 3,
      rendered_wall_ms: 99,
    })
  })

  it('close passes code and reason to the socket', () => {
    const { socket, sub } = subscribe()
    sub.close(1000, 'bye')
    expect(socket.closedWith).toEqual({ code: 1000, reason: 'bye' })
  })
})
