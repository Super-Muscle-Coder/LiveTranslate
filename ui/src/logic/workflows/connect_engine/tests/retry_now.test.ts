// U-006b R5: "Thử lại ngay" of the lost-connection dialog (retryNow).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createConnectEngineAdapters } from '../adapters'
import { CONNECT_ENGINE_CONFIGS as CFG } from '../configs'
import type { ConnectionView } from '../entities'
import { createConnectEngineRouters } from '../routers'
import { createConnectEngineServices } from '../services'
import type { ResultMessages } from '../../../shared/results'
import { FakeHttp, FakeIds, FakeSockets, FakeStore, FakeTimers, errorBody, labelled, ok, sessionState, sessionTranscript, unreachable } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const MESSAGES = {
  text: (key: string) => key,
  languageName: (code: string) => code,
  language: () => 'vi',
  unreachable: 'MSG-unreachable',
  timedOut: 'MSG-timeout',
  guides: { micPermission: { title: 't', steps: ['s'], linkLabel: 'l', linkHref: 'ms-settings:privacy-microphone', note: 'n' } },
  errors: {},
  contractViolation: 'MSG-violation',
  inputSummary: 'MSG-summary',
  input: {},
} as unknown as ResultMessages

const answerOk = (path: string) =>
  path === '/clock/probe'
    ? ok({ client_wall_ms: 1_000_000, engine_wall_ms: 999_950 })
    : path === '/subtitles/transcript'
      ? ok(sessionTranscript())
      : ok(sessionState(false))

function setup() {
  const http = new FakeHttp((call) => answerOk(call.path))
  const sockets = new FakeSockets()
  const timers = new FakeTimers()
  const adapters = createConnectEngineAdapters({ http, sockets, store: new FakeStore(), timers, clock: timers, ids: new FakeIds(), freshClientId: false }, CFG)
  const services = createConnectEngineServices(adapters, CFG, MESSAGES)
  const routers = createConnectEngineRouters(services, new RegExp(CFG.sessionIdPattern))
  const views: ConnectionView[] = []
  routers.subscribeState((v) => views.push(v))
  return { routers, http, sockets, timers, view: () => views[views.length - 1] as ConnectionView }
}
const flush = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve()
}

describe('retryNow', () => {
  it('while waiting for the next automatic attempt it does not wait: the socket opens at once and the wait is gone', async () => {
    const t = setup()
    await t.routers.connect()
    t.sockets.last().serverOpens()
    t.sockets.last().serverCloses(1006)
    expect(t.view().phase).toBe('reconnecting')
    expect(t.timers.pendingDelays()).toContain(CFG.reconnect.initialDelayMs)
    expect(t.sockets.opened).toHaveLength(1)
    const r = await t.routers.retryNow()
    expect(r.kind).toBe('ok')
    await flush()
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.timers.pendingDelays()).not.toContain(CFG.reconnect.initialDelayMs)
    t.sockets.last().serverOpens()
    expect(t.view().phase).toBe('open')
  })

  it('the attempt it makes is not doubled by the cancelled wait later', async () => {
    const t = setup()
    await t.routers.connect()
    t.sockets.last().serverOpens()
    t.sockets.last().serverCloses(1006)
    await t.routers.retryNow()
    await t.timers.advanceAsync(CFG.reconnect.maxDelayMs * 2)
    expect(t.sockets.opened).toHaveLength(2)
  })

  it('when the connection gave up (failed) it connects again from the start', async () => {
    const t = setup()
    await t.routers.connect()
    t.http.handler = () => labelled(401, errorBody('ERR_UNAUTHORIZED'))
    t.sockets.last().serverCloses(1006, false)
    await flush()
    expect(t.view().phase).toBe('failed')
    t.http.handler = (call) => answerOk(call.path)
    const r = await t.routers.retryNow()
    expect(r.kind).toBe('ok')
    expect(t.view().phase).toBe('connecting')
    t.sockets.last().serverOpens()
    expect(t.view().phase).toBe('open')
  })

  it('when it is still failing it says so in words (the result of connect)', async () => {
    const t = setup()
    await t.routers.connect()
    t.http.handler = () => labelled(401, errorBody('ERR_UNAUTHORIZED'))
    t.sockets.last().serverCloses(1006, false)
    await flush()
    t.http.handler = () => unreachable
    expect(await t.routers.retryNow()).toEqual({ kind: 'unreachable', message: 'MSG-unreachable' })
    expect(t.view().phase).toBe('failed')
  })

  it('while the connection is open or a first attempt is running it changes nothing', async () => {
    const t = setup()
    await t.routers.connect()
    const opened = t.sockets.opened.length
    await t.routers.retryNow() // connecting
    t.sockets.last().serverOpens()
    await t.routers.retryNow() // open
    expect(t.sockets.opened).toHaveLength(opened)
    expect(t.view().phase).toBe('open')
  })
})
