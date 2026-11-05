import { createTranslator } from '../../../shared/i18n/translator'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createConnectEngineAdapters } from '../adapters'
import { CONNECT_ENGINE_CONFIGS } from '../configs'
import type { ConnectionView, StreamMessage } from '../entities'
import { createConnectEngineServices } from '../services'
import type { ResultMessages } from '../../../shared/results'
import type { Transport } from '../../../shared/resources'
import {
  FakeHttp,
  FakeIds,
  FakeSockets,
  FakeStore,
  FakeTimers,
  SESSION_ID,
  errorBody,
  labelled,
  ok,
  sessionNotice,
  sessionState,
  sessionTranscript,
  streamMessage,
  unreachable,
} from './support'

const TRANSLATOR = createTranslator('vi')
const MESSAGES: ResultMessages = {
  text: (key, params) => TRANSLATOR.t(key, params),
  languageName: (code) => TRANSLATOR.languageName(code),
  language: () => TRANSLATOR.language(),
  unreachable: 'MSG-unreachable',
  timedOut: 'MSG-timeout',
  guides: { micPermission: { title: 't', steps: ['s'], linkLabel: 'l', linkHref: 'ms-settings:privacy-microphone' } },
  errors: {
    ERR_VALIDATION: 'COMMON-ERR_VALIDATION',
    ERR_UNAUTHORIZED: 'COMMON-ERR_UNAUTHORIZED',
    ERR_NOT_FOUND: 'COMMON-ERR_NOT_FOUND',
    ERR_CONFLICT: 'COMMON-ERR_CONFLICT',
    ERR_NOT_READY: 'COMMON-ERR_NOT_READY',
    ERR_PACK_MISSING: 'COMMON-ERR_PACK_MISSING',
    ERR_PACK_INVALID: 'COMMON-ERR_PACK_INVALID',
    ERR_DEVICE_UNAVAILABLE: 'COMMON-ERR_DEVICE_UNAVAILABLE',
    ERR_DATASET_INVALID: 'COMMON-ERR_DATASET_INVALID',
    ERR_ENGINE_FAILED: 'COMMON-ERR_ENGINE_FAILED',
    ERR_INTERNAL: 'COMMON-ERR_INTERNAL',
  },
  contractViolation: 'MSG-violation',
  inputSummary: 'MSG-summary',
  input: {
    required: 'in-required',
    not_integer: 'in-int',
    not_number: 'in-num',
    not_date: 'in-date',
    not_timestamp: 'in-ts',
    not_in_list: 'in-list',
    violates_type_constraint: 'in-constraint',
  },
}

type Cfg = typeof CONNECT_ENGINE_CONFIGS
const withCfg = (over: Partial<Record<keyof Cfg, unknown>>): Cfg => ({ ...CONNECT_ENGINE_CONFIGS, ...over }) as Cfg

function setup(opts: { http?: (path: string) => Transport; cfg?: Cfg } = {}) {
  const state = { transcriptLastSeq: 0 }
  const probeReply = (): Transport => ok({ client_wall_ms: 1_000_000, engine_wall_ms: 999_950 })
  const handler =
    opts.http ??
    ((path: string) => (path === '/clock/probe' ? probeReply() : path === '/subtitles/transcript' ? ok(sessionTranscript(state.transcriptLastSeq)) : ok(sessionState(false))))
  const http = new FakeHttp((call) => handler(call.path))
  const sockets = new FakeSockets()
  const timers = new FakeTimers()
  const store = new FakeStore()
  const cfg = opts.cfg ?? CONNECT_ENGINE_CONFIGS
  const adapters = createConnectEngineAdapters({ http, sockets, store, timers, clock: timers, ids: new FakeIds(), freshClientId: false }, cfg)
  const services = createConnectEngineServices(adapters, cfg, MESSAGES)
  const views: ConnectionView[] = []
  services.subscribeState((v) => views.push(v))
  const view = () => {
    const v = views[views.length - 1]
    if (v === undefined) throw new Error('no view')
    return v
  }
  return {
    services,
    http,
    sockets,
    timers,
    store,
    views,
    view,
    get transcriptLastSeq() {
      return state.transcriptLastSeq
    },
    set transcriptLastSeq(value: number) {
      state.transcriptLastSeq = value
    },
  }
}

// Let pending promise continuations run (fakes resolve immediately).
const flush = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve()
}

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

describe('connect', () => {
  it('probes over HTTP, opens the socket with client_id and last_seq 0, becomes open', async () => {
    const t = setup()
    expect(t.view().phase).toBe('idle')
    const result = await t.services.connect()
    expect(result.kind).toBe('ok')
    expect(t.http.calls[0]).toMatchObject({ method: 'GET', path: '/session/current' })
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.sockets.last().query).toEqual({ client_id: 'client-0001', last_seq: '0' })
    expect(t.view().phase).toBe('connecting')
    t.sockets.last().serverOpens()
    expect(t.view()).toMatchObject({ phase: 'open', severity: 'ok', phaseLabel: 'Đã kết nối', canDisconnect: true, canConnect: false })
    expect(t.view().sessionText).toBe('Chưa có phiên')
    expect(t.view().clientIdText).toBe('client-0001')
  })

  it('the probe is made before any socket exists', async () => {
    const t = setup()
    let socketsAtProbe = -1
    t.http.handler = (call) => {
      if (call.path === '/session/current') socketsAtProbe = t.sockets.opened.length
      return ok(sessionState(false))
    }
    await t.services.connect()
    expect(socketsAtProbe).toBe(0)
  })

  it('reports an active session', async () => {
    const t = setup({ http: () => ok(sessionState(true)) })
    await t.services.connect()
    expect(t.view().sessionText).toBe('Có phiên đang chạy')
  })

  it('401 -> rejected(system) and failed(unauthorized); no socket is opened', async () => {
    const t = setup({ http: () => labelled(401, errorBody('ERR_UNAUTHORIZED')) })
    const result = await t.services.connect()
    expect(result).toEqual({
      kind: 'rejected',
      origin: 'system',
      code: 'ERR_UNAUTHORIZED',
      message: MESSAGES.text(CONNECT_ENGINE_CONFIGS.errorMessages.ERR_UNAUTHORIZED as never),
      fieldErrors: {},
    })
    expect(t.sockets.opened).toHaveLength(0)
    expect(t.view()).toMatchObject({ phase: 'failed', canConnect: true })
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.unauthorized))
  })

  it('500 -> rejected(system) and failed(server_error)', async () => {
    const t = setup({ http: () => labelled(500, errorBody('ERR_INTERNAL')) })
    const result = await t.services.connect()
    expect(result).toMatchObject({ kind: 'rejected', code: 'ERR_INTERNAL' })
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.server_error))
  })

  it('unreachable -> unreachable message from ResultMessages', async () => {
    const t = setup({ http: () => unreachable })
    expect(await t.services.connect()).toEqual({ kind: 'unreachable', message: 'MSG-unreachable' })
    expect(t.view().phase).toBe('failed')
  })

  it('contract violation -> message from ResultMessages', async () => {
    const t = setup({ http: () => ok({ active: 'maybe' }) })
    expect(await t.services.connect()).toEqual({ kind: 'contract_violation', message: 'MSG-violation' })
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.contract_violation))
  })

  it('is idempotent while connecting or open', async () => {
    const t = setup()
    await t.services.connect()
    await t.services.connect()
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.http.calls.filter((c) => c.path === '/session/current')).toHaveLength(1)
  })

  it('can connect again after a failure and keeps the same client_id', async () => {
    let fail = true
    const t = setup({ http: (p) => (p === '/clock/probe' ? ok({ client_wall_ms: 1, engine_wall_ms: 1 }) : fail ? unreachable : ok(sessionState(false))) })
    await t.services.connect()
    expect(t.view().phase).toBe('failed')
    fail = false
    await t.services.connect()
    expect(t.view().phase).toBe('connecting')
    expect(t.view().clientIdText).toBe('client-0001')
  })
})

describe('frames', () => {
  async function open(over: { cfg?: Cfg } = {}) {
    const t = setup(over)
    await t.services.connect()
    t.sockets.last().serverOpens()
    const frames: StreamMessage[] = []
    t.services.onFrame((f) => frames.push(f))
    return { ...t, frames, socket: t.sockets.last() }
  }

  it('counts frames, tracks the highest seq, hands them to listeners', async () => {
    const t = await open()
    t.socket.serverSends(streamMessage(4))
    t.socket.serverSends(streamMessage(5))
    expect(t.frames.map((f) => f.seq)).toEqual([4, 5])
    expect(t.view()).toMatchObject({ framesReceivedText: '2', lastSeqText: '5' })
  })

  it('a contract-violating frame is counted, not delivered, and the connection stays open', async () => {
    const t = await open()
    t.socket.serverSends({ nonsense: true })
    expect(t.frames).toHaveLength(0)
    expect(t.view()).toMatchObject({ violationsText: '1', phase: 'open', framesReceivedText: '0' })
  })

  it('by default (U-002) a frame is NOT acknowledged on receipt: ui_rendered means painted', async () => {
    const t = await open()
    t.socket.serverSends(streamMessage(9))
    expect(t.socket.sent).toHaveLength(0)
  })

  it('acknowledges each frame on receipt with the right shape (acknowledgeOnReceipt = true)', async () => {
    const t = await open({ cfg: withCfg({ acknowledgeOnReceipt: true }) })
    t.socket.serverSends(streamMessage(9))
    expect(t.socket.sent.map((s) => JSON.parse(s))).toEqual([
      { client_id: 'client-0001', session_id: SESSION_ID, seq: 9, rendered_wall_ms: t.timers.now },
    ])
  })

  it('takes the session id from the notice when the frame has no subtitle', async () => {
    const t = await open({ cfg: withCfg({ acknowledgeOnReceipt: true }) })
    t.socket.serverSends(streamMessage(2, { channel: 'notice', subtitle: null, notice: sessionNotice() }))
    expect(JSON.parse(t.socket.sent[0] ?? '{}')).toMatchObject({ session_id: SESSION_ID, seq: 2 })
  })

  it('sends no acknowledgement when the frame carries no session id', async () => {
    const t = await open({ cfg: withCfg({ acknowledgeOnReceipt: true }) })
    t.socket.serverSends(streamMessage(2, { subtitle: null, notice: null }))
    expect(t.socket.sent).toHaveLength(0)
    expect(t.view().framesReceivedText).toBe('1')
  })

  it('does not acknowledge on receipt when the flag is off; acknowledgeRender does it on demand', async () => {
    const t = await open({ cfg: withCfg({ acknowledgeOnReceipt: false }) })
    t.socket.serverSends(streamMessage(3))
    expect(t.socket.sent).toHaveLength(0)
    expect(t.services.acknowledgeRender(3, SESSION_ID)).toEqual({ kind: 'ok', view: { sent: true } })
    expect(JSON.parse(t.socket.sent[0] ?? '{}')).toMatchObject({ seq: 3, session_id: SESSION_ID })
  })

  it('acknowledgeRender reports sent:false when no socket is open', () => {
    const t = setup()
    expect(t.services.acknowledgeRender(1, SESSION_ID)).toEqual({ kind: 'ok', view: { sent: false } })
  })

  it('unsubscribed listeners get nothing more', async () => {
    const t = await open()
    const got: number[] = []
    const off = t.services.onFrame((f) => got.push(f.seq))
    t.socket.serverSends(streamMessage(1))
    off()
    t.socket.serverSends(streamMessage(2))
    expect(got).toEqual([1])
  })
})

describe('session state (F3 of U-001)', () => {
  async function open() {
    const t = setup()
    await t.services.connect()
    t.sockets.last().serverOpens()
    return t
  }

  it('session_ready makes the session active and a source_ended / failure notice makes it inactive', async () => {
    const t = await open()
    expect(t.view().sessionText).toBe('Chưa có phiên')
    t.sockets.last().serverSends(streamMessage(1, { channel: 'notice', subtitle: null, notice: sessionNotice({ code: 'session_ready' }) }))
    expect(t.view().sessionText).toBe('Có phiên đang chạy')
    for (const code of ['source_ended', 'recognition_failed', 'translation_failed']) {
      t.sockets.last().serverSends(streamMessage(2, { channel: 'notice', subtitle: null, notice: sessionNotice({ code: 'session_ready' }) }))
      t.sockets.last().serverSends(streamMessage(3, { channel: 'notice', subtitle: null, notice: sessionNotice({ code }) }))
      expect(t.view().sessionText, code).toBe('Chưa có phiên')
    }
  })

  it('other notices (mic_lost, audio_dropped ...) leave the session state alone', async () => {
    const t = await open()
    t.sockets.last().serverSends(streamMessage(1, { channel: 'notice', subtitle: null, notice: sessionNotice({ code: 'session_ready' }) }))
    for (const code of ['mic_silent', 'mic_lost', 'mic_recovered', 'audio_dropped', 'low_quality_microphone', 'partials_paused_overload', 'mt_fallback_active']) {
      t.sockets.last().serverSends(streamMessage(2, { channel: 'notice', subtitle: null, notice: sessionNotice({ code }) }))
      expect(t.view().sessionText, code).toBe('Có phiên đang chạy')
    }
  })

  it('every notice code has an effect entry', () => {
    expect(Object.keys(CONNECT_ENGINE_CONFIGS.noticeSessionEffects)).toHaveLength(14)
  })

  it('session_stopped turns the session state to "no session" at once, without waiting for the periodic re-read', async () => {
    const t = setup({
      http: (path) => (path === '/clock/probe' ? ok({ client_wall_ms: 1_000_000, engine_wall_ms: 999_950 }) : ok(sessionState(true))),
    })
    await t.services.connect()
    t.sockets.last().serverOpens()
    await flush()
    expect(t.view().sessionText).toBe('Có phiên đang chạy')
    t.sockets.last().serverSends(streamMessage(7, { channel: 'notice', subtitle: null, notice: sessionNotice({ code: 'session_stopped' }) }))
    expect(t.view().sessionText).toBe('Chưa có phiên')
  })

  it('the periodic clock probe also re-reads GET /session/current (a user stop sends no notice)', async () => {
    let active = true
    const t = setup({
      http: (path) => (path === '/clock/probe' ? ok({ client_wall_ms: 1_000_000, engine_wall_ms: 999_950 }) : ok(sessionState(active))),
    })
    await t.services.connect()
    t.sockets.last().serverOpens()
    await flush()
    expect(t.view().sessionText).toBe('Có phiên đang chạy')
    active = false
    await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.clockProbeIntervalMs)
    await flush()
    expect(t.view().sessionText).toBe('Chưa có phiên')
  })
})

describe('closing and reconnecting', () => {
  async function open() {
    const t = setup()
    await t.services.connect()
    t.sockets.last().serverOpens()
    return t
  }

  it('1001 (server stopping) reconnects with back-off and resumes from the last seq (the transcript read again, U-006e)', async () => {
    const t = await open()
    t.sockets.last().serverSends(streamMessage(41))
    t.transcriptLastSeq = 41 // the engine's answer when the transcript is read again
    t.sockets.last().serverCloses(1001)
    expect(t.view()).toMatchObject({ phase: 'reconnecting', severity: 'working' })
    expect(t.timers.pendingDelays()).toContain(500)
    await t.timers.advanceAsync(500)
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.sockets.last().query).toEqual({ client_id: 'client-0001', last_seq: '41' })
    t.sockets.last().serverOpens()
    expect(t.view().phase).toBe('open')
  })

  it('1013 (too slow) reconnects', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1013)
    expect(t.view().phase).toBe('reconnecting')
  })

  it('an abnormal close (1006) after opening reconnects', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1006)
    expect(t.view().phase).toBe('reconnecting')
  })

  it('1000 (replaced) after opening: a new client_id is made and the stream is opened once more', async () => {
    const t = await open()
    const first = t.sockets.last()
    const idBefore = first.query.client_id
    first.serverCloses(1000)
    await flush()
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.sockets.last().query.client_id).not.toBe(idBefore)
    expect(t.store.get(CONNECT_ENGINE_CONFIGS.clientIdStorageKey)).toBe(t.sockets.last().query.client_id)
    expect(t.view().phase).toBe('connecting')
    t.sockets.last().serverOpens()
    expect(t.view().phase).toBe('open')
    // the close event of the socket we dropped arrives late: ignored
    first.serverCloses(1000, true)
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.view().phase).toBe('open')
  })

  it('replaced a second time within 10 s stops: failed, one sentence, can connect again, no timers', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1000)
    await flush()
    t.sockets.last().serverOpens()
    await t.timers.advanceAsync(9_000)
    t.sockets.last().serverCloses(1000)
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.view()).toMatchObject({ phase: 'failed', canConnect: true })
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.replaced))
    await t.timers.advanceAsync(60_000)
    expect(t.sockets.opened).toHaveLength(2)
  })

  it('replaced a second time after more than 10 s reconnects again with another new client_id', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1000)
    await flush()
    const second = t.sockets.last().query.client_id
    t.sockets.last().serverOpens()
    await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.replacedRetryWindowMs + 1_000)
    t.sockets.last().serverCloses(1000)
    await flush()
    expect(t.sockets.opened).toHaveLength(3)
    expect(t.sockets.last().query.client_id).not.toBe(second)
  })

  it('1009 (message too big) is our own fault: counted as a violation, then it reconnects', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1009)
    expect(t.view().phase).toBe('reconnecting')
    expect(t.view().violationsText).toBe('1')
    await t.timers.advanceAsync(10_000)
    expect(t.sockets.opened).toHaveLength(2)
  })

  it('1001 (engine stopping) says so and reconnects at most 5 times, then shows how to start again', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1001)
    expect(t.view()).toMatchObject({ phase: 'reconnecting', statusMessage: MESSAGES.text(CONNECT_ENGINE_CONFIGS.engineStoppingText) })
    for (let i = 0; i < 20 && t.view().phase !== 'failed'; i++) {
      await t.timers.advanceAsync(10_000)
      await flush()
      const last = t.sockets.last()
      if (!last.isOpen) last.serverCloses(1006, false) // the engine is gone: the handshake never opens
      await flush()
    }
    expect(t.view()).toMatchObject({ phase: 'failed', canConnect: true })
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.engine_stopped))
    expect(t.sockets.opened).toHaveLength(1 + CONNECT_ENGINE_CONFIGS.engineStoppingMaxAttempts)
  })

  it('back-off doubles up to the cap and a successful open resets it', async () => {
    const t = await open()
    const delays: number[] = []
    for (let i = 0; i < 6; i++) {
      t.sockets.last().serverCloses(1006)
      const d = t.timers.pendingDelays().filter((x) => x <= CONNECT_ENGINE_CONFIGS.reconnect.maxDelayMs)
      delays.push(Math.min(...d))
      await t.timers.advanceAsync(Math.min(...d))
      t.sockets.last().serverOpens()
      t.sockets.last().serverCloses(1006) // closes straight away again: attempt was reset by the open
      await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.reconnect.maxDelayMs)
      t.sockets.last().serverOpens()
    }
    expect(delays.every((d) => d === 500)).toBe(true)
  })

  it('without a successful open the delay grows 500, 1000, 2000, 4000, 8000, 8000', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1006)
    const seen: number[] = []
    for (let i = 0; i < 6; i++) {
      const delay = Math.min(...t.timers.pendingDelays())
      seen.push(delay)
      await t.timers.advanceAsync(delay)
      t.sockets.last().serverCloses(1006, false) // handshake never opens
      await flush() // diagnose probe answers 200
    }
    expect(seen).toEqual([500, 1000, 2000, 4000, 8000, 8000])
  })

  it('gives up after maxAttempts: failed(unreachable)', async () => {
    const t = await open()
    t.sockets.last().serverCloses(1006)
    for (let i = 0; i < CONNECT_ENGINE_CONFIGS.reconnect.maxAttempts + 1; i++) {
      await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.reconnect.maxDelayMs)
      if (t.view().phase === 'failed') break
      t.sockets.last().serverCloses(1006, false)
      await flush()
    }
    expect(t.view().phase).toBe('failed')
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.unreachable))
    expect(t.timers.pending()).toBe(0)
  })

  it('a handshake that never opens is diagnosed over HTTP: 401 -> failed(unauthorized), no retry', async () => {
    const t = setup()
    await t.services.connect()
    t.http.handler = () => labelled(401, errorBody('ERR_UNAUTHORIZED'))
    t.sockets.last().serverCloses(1006, false)
    await flush()
    expect(t.view().phase).toBe('failed')
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.unauthorized))
    await t.timers.advanceAsync(60_000)
    expect(t.sockets.opened).toHaveLength(1)
  })

  it('a handshake that never opens while the engine is unreachable keeps retrying', async () => {
    const t = setup()
    await t.services.connect()
    t.http.handler = () => unreachable
    t.sockets.last().serverCloses(1006, false)
    await flush()
    expect(t.view().phase).toBe('reconnecting')
  })

  it('a handshake diagnosis with a violating answer fails with contract_violation', async () => {
    const t = setup()
    await t.services.connect()
    t.http.handler = () => ok({ nonsense: 1 })
    t.sockets.last().serverCloses(1006, false)
    await flush()
    expect(t.view().statusMessage).toBe(MESSAGES.text(CONNECT_ENGINE_CONFIGS.failureMessages.contract_violation))
  })

  it('the close event of a superseded socket is ignored', async () => {
    const t = await open()
    const first = t.sockets.last()
    first.serverCloses(1006)
    await t.timers.advanceAsync(500)
    const second = t.sockets.last()
    second.serverOpens()
    first.serverCloses(1000, true) // late event of the old connection
    expect(t.view().phase).toBe('open')
  })
})

describe('disconnect', () => {
  it('closes the socket with 1000, cancels timers, goes idle, does not reconnect', async () => {
    const t = setup()
    await t.services.connect()
    const socket = t.sockets.last()
    socket.serverOpens()
    const result = t.services.disconnect()
    expect(result).toMatchObject({ kind: 'ok', view: { phase: 'idle', canConnect: true, canDisconnect: false } })
    expect(socket.closedWith?.code).toBe(1000)
    socket.serverCloses(1000, true) // its close event arrives later
    await t.timers.advanceAsync(120_000)
    expect(t.view().phase).toBe('idle')
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.timers.pending()).toBe(0)
  })

  it('a disconnect during the HTTP probe wins: no socket is opened afterwards', async () => {
    let release: (t: Transport) => void = () => undefined
    const gate = new Promise<Transport>((r) => (release = r))
    const sockets = new FakeSockets()
    const timers = new FakeTimers()
    const http = new FakeHttp(() => gate)
    const adapters = createConnectEngineAdapters(
      { http, sockets, store: new FakeStore(), timers, clock: timers, ids: new FakeIds(), freshClientId: false },
      CONNECT_ENGINE_CONFIGS,
    )
    const services = createConnectEngineServices(adapters, CONNECT_ENGINE_CONFIGS, MESSAGES)
    const pending = services.connect()
    services.disconnect()
    release(ok(sessionState(false)))
    await pending
    expect(sockets.opened).toHaveLength(0)
  })
})

describe('clock probes', () => {
  it('probes right after connecting and every interval; offset = client minus engine', async () => {
    const t = setup()
    await t.services.connect()
    await flush()
    expect(t.http.calls.filter((c) => c.path === '/clock/probe')).toHaveLength(1)
    expect(t.http.calls.find((c) => c.path === '/clock/probe')?.body).toEqual({
      client_id: 'client-0001',
      client_wall_ms: 1_000_000,
    })
    expect(t.view().clockOffsetText).toBe('50 ms')
    expect(t.view().roundTripText).toBe('0 ms')
    await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.clockProbeIntervalMs)
    await flush()
    expect(t.http.calls.filter((c) => c.path === '/clock/probe')).toHaveLength(2)
  })

  it('shows a placeholder until a probe has answered', async () => {
    const t = setup({ http: (p) => (p === '/clock/probe' ? unreachable : ok(sessionState(false))) })
    await t.services.connect()
    await flush()
    expect(t.view().clockOffsetText).toBe(CONNECT_ENGINE_CONFIGS.notMeasuredText)
  })

  it('a 401 on a later probe fails the connection', async () => {
    const t = setup()
    await t.services.connect()
    await flush()
    t.http.handler = () => labelled(401, errorBody('ERR_UNAUTHORIZED'))
    await t.timers.advanceAsync(CONNECT_ENGINE_CONFIGS.clockProbeIntervalMs)
    await flush()
    expect(t.view()).toMatchObject({ phase: 'failed' })
    expect(t.timers.pending()).toBe(0)
  })

  it('stops probing after disconnect', async () => {
    const t = setup()
    await t.services.connect()
    await flush()
    t.services.disconnect()
    const before = t.http.calls.length
    await t.timers.advanceAsync(10 * CONNECT_ENGINE_CONFIGS.clockProbeIntervalMs)
    await flush()
    expect(t.http.calls.length).toBe(before)
  })
})

describe('configuration completeness', () => {
  it('every error code declared by an endpoint label has a message (walks the label tables)', () => {
    const codes = new Set<string>()
    for (const ep of Object.values(CONNECT_ENGINE_CONFIGS.endpoints)) {
      for (const declared of Object.values(ep.labels)) if (declared !== 'ok') codes.add(declared)
    }
    expect(codes.size).toBeGreaterThan(0)
    for (const code of codes) {
      expect(CONNECT_ENGINE_CONFIGS.errorMessages[code], code).toBeTruthy()
    }
  })

  it('every phase has a label and a severity; every failure reason has a message', () => {
    for (const phase of ['idle', 'connecting', 'open', 'reconnecting', 'failed'] as const) {
      expect(CONNECT_ENGINE_CONFIGS.phaseLabels[phase]).toBeTruthy()
      expect(CONNECT_ENGINE_CONFIGS.severities[phase]).toBeTruthy()
    }
    for (const reason of ['unauthorized', 'unreachable', 'contract_violation', 'server_error', 'replaced', 'engine_stopped'] as const) {
      expect(CONNECT_ENGINE_CONFIGS.failureMessages[reason]).toBeTruthy()
    }
  })
})

describe('rejectInput', () => {
  it('builds an input rejection from the layer messages', () => {
    const t = setup()
    expect(t.services.rejectInput({ seq: 'not_integer', sessionId: 'required' })).toEqual({
      kind: 'rejected',
      origin: 'input',
      code: 'INPUT_FORMAT',
      message: 'MSG-summary',
      fieldErrors: { seq: 'in-int', sessionId: 'in-required' },
    })
  })
})
