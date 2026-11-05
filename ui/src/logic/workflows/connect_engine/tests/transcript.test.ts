// U-006e Việc 3.2 (contract 1.3.0): GET /subtitles/transcript is read before every opening of the stream, and the stream is
// opened from the transcript's own last_seq.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createConnectEngineAdapters } from '../adapters'
import { CONNECT_ENGINE_CONFIGS as CFG } from '../configs'
import type { SessionTranscript } from '../entities'
import { createConnectEngineRouters } from '../routers'
import { createConnectEngineServices } from '../services'
import type { ResultMessages } from '../../../shared/results'
import type { Transport } from '../../../shared/resources'
import {
  FakeHttp,
  FakeIds,
  FakeSockets,
  FakeStore,
  FakeTimers,
  displayItem,
  errorBody,
  labelled,
  ok,
  sessionState,
  sessionTranscript,
  streamMessage,
  unreachable,
} from './support'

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
  guides: { micPermission: { title: 't', steps: ['s'], linkLabel: 'l', linkHref: 'ms-settings:privacy-microphone' } },
  errors: {},
  contractViolation: 'MSG-violation',
  inputSummary: 'MSG-summary',
  input: {},
} as unknown as ResultMessages

const flush = async () => {
  for (let i = 0; i < 20; i += 1) await Promise.resolve()
}

function setup(transcript: () => Transport | Promise<Transport>) {
  const http = new FakeHttp((call) => {
    if (call.path === '/subtitles/transcript') return transcript()
    if (call.path === '/clock/probe') return ok({ client_wall_ms: 1_000_000, engine_wall_ms: 999_950 })
    return ok(sessionState(false))
  })
  const sockets = new FakeSockets()
  const timers = new FakeTimers()
  const adapters = createConnectEngineAdapters({ http, sockets, store: new FakeStore(), timers, clock: timers, ids: new FakeIds(), freshClientId: false }, CFG)
  const routers = createConnectEngineRouters(createConnectEngineServices(adapters, CFG, MESSAGES), new RegExp(CFG.sessionIdPattern))
  const received: SessionTranscript[] = []
  routers.onTranscript((t) => received.push(t))
  const views: Array<{ violationsText: string }> = []
  routers.subscribeState((v) => views.push(v))
  const transcriptReads = () => http.calls.filter((c) => c.path === '/subtitles/transcript').length
  return { routers, http, sockets, timers, received, views, transcriptReads }
}

const messages = [streamMessage(3), streamMessage(4, { subtitle: displayItem({ kind: 'translation', language: 'en', text: 'hello' }) })]

describe('opening the stream', () => {
  it('reads the transcript with GET before any socket exists, hands it to the listeners, and asks the stream to continue from its last_seq', async () => {
    const t = setup(() => ok(sessionTranscript(9, messages)))
    await t.routers.connect()
    expect(t.http.calls.find((c) => c.path === '/subtitles/transcript')).toMatchObject({ method: 'GET', query: null, body: null })
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.sockets.last().query).toEqual({ client_id: 'client-0001', last_seq: '9' }) // (i) not 0: no gap, no repeat
    expect(t.received).toHaveLength(1)
    expect(t.received[0]).toMatchObject({ session_id: 's20261024T090000-a1b2', last_seq: 9, truncated: false })
    expect(t.received[0]?.messages.map((m) => m.seq)).toEqual([3, 4])
  })

  it('the transcript is read BEFORE the socket opens (the socket does not exist while the request is pending)', async () => {
    let answer: (t: Transport) => void = () => undefined
    const pending = new Promise<Transport>((resolve) => {
      answer = resolve
    })
    const t = setup(() => pending)
    const connecting = t.routers.connect()
    await flush()
    expect(t.transcriptReads()).toBe(1)
    expect(t.sockets.opened).toHaveLength(0)
    answer(ok(sessionTranscript(5)))
    await connecting
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.sockets.last().query.last_seq).toBe('5')
  })

  it('(h) a reconnect reads the transcript again and continues from the new last_seq', async () => {
    let lastSeq = 4
    const t = setup(() => ok(sessionTranscript(lastSeq, messages)))
    await t.routers.connect()
    t.sockets.last().serverOpens()
    t.sockets.last().serverSends(streamMessage(5))
    lastSeq = 12 // the session went on while the connection was down
    t.sockets.last().serverCloses(1006)
    await t.timers.advanceAsync(CFG.reconnect.initialDelayMs)
    expect(t.transcriptReads()).toBe(2)
    expect(t.received).toHaveLength(2)
    expect(t.received[1]?.last_seq).toBe(12)
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.sockets.last().query.last_seq).toBe('12')
  })

  it('a transcript that cannot be read does not stop the stream: it opens from the last seq seen', async () => {
    let fail = false
    const t = setup(() => (fail ? unreachable : ok(sessionTranscript(4, messages))))
    await t.routers.connect()
    t.sockets.last().serverOpens()
    t.sockets.last().serverSends(streamMessage(21))
    fail = true
    t.sockets.last().serverCloses(1006)
    await t.timers.advanceAsync(CFG.reconnect.initialDelayMs)
    expect(t.sockets.opened).toHaveLength(2)
    expect(t.sockets.last().query.last_seq).toBe('21')
    expect(t.received).toHaveLength(1)
  })

  it.each([
    ['a declared 500', () => labelled(500, errorBody('ERR_INTERNAL'))],
    ['an answer that breaks the contract', () => ok({ nonsense: true })],
  ])('%s: the stream still opens (from 0 on a first connect)', async (_name, answer) => {
    const t = setup(answer)
    await t.routers.connect()
    expect(t.sockets.opened).toHaveLength(1)
    expect(t.sockets.last().query.last_seq).toBe('0')
    expect(t.received).toEqual([])
  })

  it('a violation of the contract in the transcript is counted', async () => {
    const t = setup(() => ok({ nonsense: true }))
    await t.routers.connect()
    expect(t.views[t.views.length - 1]?.violationsText).toBe('1')
  })

  it('a disconnect while the transcript is being read: no socket is opened afterwards', async () => {
    let answer: (t: Transport) => void = () => undefined
    const pending = new Promise<Transport>((resolve) => {
      answer = resolve
    })
    const t = setup(() => pending)
    const connecting = t.routers.connect()
    await flush()
    t.routers.disconnect()
    answer(ok(sessionTranscript(5)))
    await connecting
    await flush()
    expect(t.sockets.opened).toHaveLength(0)
    expect(t.received).toEqual([])
  })

  it('a new client_id after `replaced` also reads the transcript first', async () => {
    const t = setup(() => ok(sessionTranscript(6, messages)))
    await t.routers.connect()
    t.sockets.last().serverOpens()
    t.sockets.last().serverCloses(1000)
    await flush()
    expect(t.transcriptReads()).toBe(2)
    expect(t.sockets.last().query).toMatchObject({ last_seq: '6' })
    expect(t.sockets.last().query.client_id).not.toBe('client-0001')
  })
})

describe('what is read (session_transcript)', () => {
  it('a transcript of no session: session_id null, nothing else', async () => {
    const t = setup(() => ok(sessionTranscript(0)))
    await t.routers.connect()
    expect(t.received[0]).toEqual({ session_id: null, last_seq: 0, truncated: false, messages: [] })
  })

  it('extra fields of the output are dropped, at the top and inside the messages', async () => {
    const t = setup(() => ok({ ...sessionTranscript(9, [{ ...streamMessage(3), extra: 1 }]), surplus: true }))
    await t.routers.connect()
    expect(Object.keys(t.received[0] as object).sort()).toEqual(['last_seq', 'messages', 'session_id', 'truncated'])
    expect(Object.keys(t.received[0]?.messages[0] as object).sort()).toEqual(['channel', 'engine_wall_ms', 'notice', 'seq', 'subtitle'])
  })

  it('truncated: true is passed on', async () => {
    const t = setup(() => ok(sessionTranscript(9, messages, { truncated: true })))
    await t.routers.connect()
    expect(t.received[0]?.truncated).toBe(true)
  })

  it.each([
    ['messages is not a list', { ...sessionTranscript(1, messages), messages: 'x' }],
    ['last_seq is not an integer', { ...sessionTranscript(1, messages), last_seq: 1.5 }],
    ['a missing truncated', { session_id: null, last_seq: 0, messages: [] }],
    ['a session id of the wrong format', { ...sessionTranscript(1, messages), session_id: 'bad' }],
    ['one broken message', sessionTranscript(1, [streamMessage(1), { seq: 'x' }])],
  ])('%s -> a contract violation, nothing delivered', async (_name, body) => {
    const t = setup(() => ok(body))
    await t.routers.connect()
    expect(t.received).toEqual([])
    expect(t.views[t.views.length - 1]?.violationsText).toBe('1')
  })

  it('an unsubscribed listener gets nothing more', async () => {
    const t = setup(() => ok(sessionTranscript(0)))
    const seen: number[] = []
    const off = t.routers.onTranscript(() => seen.push(1))
    off()
    await t.routers.connect()
    expect(seen).toEqual([])
  })
})
