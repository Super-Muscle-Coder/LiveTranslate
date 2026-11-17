import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, SESSION_ID, errorBody, labelled, ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import type { SessionView } from '../entities'
import { build, conversation } from './support'
import type { Routes } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const lanes = (ready2 = false) => [
  { lane_id: 1, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true },
  { lane_id: 2, source_lang: 'en', target_langs: ['vi'], pivot_used: false, ready: ready2 },
]

// A conversation that is running: lane 1 (vi) heard, lane 2 (en) still loading unless told otherwise.
async function running(over: { ready2?: boolean; active?: number | null; lane?: Routes['lane'] } = {}) {
  const t = build({
    ...(over.lane === undefined ? {} : { lane: over.lane }),
    start: () => ok(sessionStarted({ lanes: lanes(over.ready2 ?? false), active_lane_id: over.active === undefined ? 1 : over.active })),
  })
  await t.routers.prepare()
  const views: SessionView[] = []
  t.routers.subscribeSession((v) => views.push(v))
  await t.routers.start(conversation(['vi', 'en']))
  const last = () => views[views.length - 1] as SessionView
  return { ...t, last }
}

describe('what the session view says about the languages that can be heard (the person never sees "lane")', () => {
  it('a conversation lists the languages in order, by name, with ready and listening; the one heard is marked', async () => {
    const t = await running()
    expect(t.last().listenOptions).toEqual([
      { laneId: 1, language: 'vi', label: MESSAGES.languageName('vi'), ready: true, listening: true },
      { laneId: 2, language: 'en', label: MESSAGES.languageName('en'), ready: false, listening: false },
    ])
    expect(t.last().listeningText).toBe(MESSAGES.text(CFG.listeningText, { language: MESSAGES.languageName('vi') }))
    expect(t.last().sessionLanguages).toEqual(['vi', 'en'])
    expect(JSON.stringify(t.last())).not.toMatch(/\blanes?\b/i)
  })

  it('no language heard: "Không nghe" and nobody marked', async () => {
    const t = await running({ ready2: true, active: null })
    expect(t.last().listeningText).toBe(MESSAGES.text(CFG.notListeningText))
    expect(t.last().listenOptions.every((o) => !o.listening)).toBe(true)
  })

  it('a one-way session has no listen options and no listening sentence (D7)', async () => {
    const t = build()
    await t.routers.prepare()
    const r = await t.routers.start({ deviceId: '', mode: 'one_way', sourceLang: 'vi', targetLang: 'en', conversationLanguages: [] })
    expect(r.kind === 'ok' && r.view.listenOptions).toEqual([])
    expect(r.kind === 'ok' && r.view.listeningText).toBeNull()
    expect(r.kind === 'ok' && r.view.sessionLanguages).toEqual(['vi', 'en'])
  })

  it('no session: nothing', async () => {
    const t = build()
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    expect(views[0]).toMatchObject({ running: false, listenOptions: [], listeningText: null, sessionLanguages: [] })
  })
})

describe('notices: lane_ready makes a language chooseable; lane_switched says which is heard', () => {
  it('lane_ready with detail lane=2 turns that language ready (and only it)', async () => {
    const t = await running()
    t.frame(t.noticeFrame('lane_ready', SESSION_ID, 'lane=2'))
    expect(t.last().listenOptions.map((o) => o.ready)).toEqual([true, true])
  })

  it('lane_ready of another session, or with an unreadable detail, changes nothing', async () => {
    const t = await running()
    t.frame(t.noticeFrame('lane_ready', 's20200101T000000-ffff', 'lane=2'))
    t.frame(t.noticeFrame('lane_ready', SESSION_ID, 'lane two'))
    t.frame(t.noticeFrame('lane_ready', SESSION_ID, null))
    t.frame(t.noticeFrame('lane_ready', SESSION_ID, 'lane=none'))
    expect(t.last().listenOptions.map((o) => o.ready)).toEqual([true, false])
  })

  it('a lane_ready that wins the race against the answer of the start is not lost', async () => {
    const t = build({ start: () => ok(sessionStarted({ lanes: lanes(false), active_lane_id: 1 })) })
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    t.frame(t.noticeFrame('lane_ready', SESSION_ID, 'lane=2')) // before any session is known here
    await t.routers.start(conversation(['vi', 'en']))
    expect((views[views.length - 1] as SessionView).listenOptions.map((o) => o.ready)).toEqual([true, true])
  })

  it('lane_switched with lane=2 moves the listening mark to it without another call; lane=none clears it', async () => {
    const t = await running({ ready2: true })
    const before = t.calls('/session/current').length
    t.frame(t.noticeFrame('lane_switched', SESSION_ID, 'lane=2'))
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, true])
    t.frame(t.noticeFrame('lane_switched', SESSION_ID, 'lane=none'))
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, false])
    expect(t.calls('/session/current').length).toBe(before)
  })

  it('lane_switched with a detail that cannot be read asks the engine (GET /session/current) and takes its answer', async () => {
    let active: number | null = 1
    const t = build({
      start: () => ok(sessionStarted({ lanes: lanes(true), active_lane_id: 1 })),
      state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(true), active_lane_id: active }) }),
    })
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    await t.routers.start(conversation(['vi', 'en']))
    active = 2
    t.frame(t.noticeFrame('lane_switched', SESSION_ID, null))
    await vi.waitFor(() => expect((views[views.length - 1] as SessionView).listenOptions.map((o) => o.listening)).toEqual([false, true]))
  })

  it('a lane_switched naming a language the session does not have is not trusted: the engine is asked', async () => {
    const t = await running({ ready2: true })
    const before = t.calls('/session/current').length
    t.frame(t.noticeFrame('lane_switched', SESSION_ID, 'lane=9'))
    await vi.waitFor(() => expect(t.calls('/session/current').length).toBe(before + 1))
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([true, false])
  })
})

describe('setActiveLane', () => {
  it('a ready language: POST /session/lane with the session and the lane; the view follows the confirmed answer', async () => {
    const t = await running({ ready2: true })
    const r = await t.routers.setActiveLane(2)
    expect(r).toEqual({ kind: 'ok', view: { activeLaneId: 2, listeningText: MESSAGES.text(CFG.listeningText, { language: MESSAGES.languageName('en') }) } })
    expect(t.calls('/session/lane')).toHaveLength(1)
    expect(t.calls('/session/lane')[0]?.body).toEqual({ session_id: SESSION_ID, lane_id: 2 })
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, true])
  })

  it('null pauses: lane_id null is sent and "Không nghe" follows', async () => {
    const t = await running({ ready2: true })
    const r = await t.routers.setActiveLane(null)
    expect(r.kind === 'ok' && r.view.activeLaneId).toBeNull()
    expect(t.calls('/session/lane')[0]?.body).toEqual({ session_id: SESSION_ID, lane_id: null })
    expect(t.last().listeningText).toBe(MESSAGES.text(CFG.notListeningText))
  })

  it('a language that is not ready is refused BEFORE any call (D2); so is one the session does not have', async () => {
    const t = await running({ ready2: false })
    const notReady = await t.routers.setActiveLane(2)
    const unknown = await t.routers.setActiveLane(7)
    expect(notReady.kind).toBe('rejected')
    expect(unknown.kind).toBe('rejected')
    expect(t.calls('/session/lane')).toHaveLength(0)
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([true, false])
  })

  it('no session running: refused without a call', async () => {
    const t = build()
    await t.routers.prepare()
    const r = await t.routers.setActiveLane(1)
    expect(r.kind).toBe('rejected')
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('input that is not a lane id (0, -1, 1.5, NaN) is rejected by the router with no call', async () => {
    const t = await running({ ready2: true })
    for (const bad of [0, -1, 1.5, Number.NaN]) {
      const r = await t.routers.setActiveLane(bad)
      expect(r.kind === 'rejected' && r.origin).toBe('input')
    }
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('409 (the engine says not ready): a sentence for this case, the old choice stays', async () => {
    const t = await running({ ready2: true, lane: () => labelled(409, errorBody('ERR_CONFLICT')) })
    const r = await t.routers.setActiveLane(2)
    expect(r.kind === 'rejected' && r.message).toBe(MESSAGES.text(CFG.laneErrorMessages.ERR_CONFLICT as never))
    expect(r.kind === 'rejected' && r.message).not.toBe(MESSAGES.text(CFG.errorMessages.ERR_CONFLICT as never))
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([true, false])
  })

  it('404 (the session is gone) and 400 have their own sentences; a network failure is "unreachable"; a bad body is a contract violation', async () => {
    const make = async (lane: Routes['lane']) => (await running({ ready2: true, lane })).routers.setActiveLane(2)
    const notFound = await make(() => labelled(404, errorBody('ERR_NOT_FOUND')))
    expect(notFound.kind === 'rejected' && notFound.message).toBe(MESSAGES.text(CFG.laneErrorMessages.ERR_NOT_FOUND as never))
    const invalid = await make(() => labelled(400, errorBody('ERR_VALIDATION')))
    expect(invalid.kind === 'rejected' && invalid.message).toBe(MESSAGES.text(CFG.laneErrorMessages.ERR_VALIDATION as never))
    expect((await make(() => unreachable)).kind).toBe('unreachable')
    expect((await make(() => ok({ active_lane_id: 'x' }))).kind).toBe('contract_violation')
  })

  it('every error code POST /session/lane declares has a sentence of its own in both languages', () => {
    for (const code of ['ERR_VALIDATION', 'ERR_NOT_FOUND', 'ERR_CONFLICT', 'ERR_UNAUTHORIZED', 'ERR_INTERNAL']) {
      expect(CFG.laneErrorMessages[code]).toBeDefined()
    }
  })

  it('after the session ended nothing can be switched and no call is made', async () => {
    const t = await running({ ready2: true })
    t.frame(t.noticeFrame('session_stopped'))
    expect(t.last().running).toBe(false)
    const r = await t.routers.setActiveLane(2)
    expect(r.kind).toBe('rejected')
    expect(t.calls('/session/lane')).toHaveLength(0)
  })
})

describe('the page opened again, or the connection came back, in the middle of a conversation (D8 / Việc 4)', () => {
  it('readSession rebuilds the languages, which one is ready and which one is heard, from GET /session/current', async () => {
    const t = build({ state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(true), active_lane_id: 2 }) }) })
    const r = await t.routers.readSession()
    expect(r.kind === 'ok' && r.view.listenOptions.map((o) => [o.laneId, o.ready, o.listening])).toEqual([[1, true, false], [2, true, true]])
  })

  it('prepare() on a page opened in the middle of a conversation does the same', async () => {
    const t = build({ state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(false), active_lane_id: 1 }) }) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.session.listenOptions.map((o) => [o.ready, o.listening])).toEqual([[true, true], [false, false]])
  })
})

describe('pressLane / pressPosition / pressNext (D2, D3)', () => {
  const bodies = (t: Awaited<ReturnType<typeof running>>) => t.calls('/session/lane').map((c) => (c.body as { lane_id: number | null }).lane_id)

  it('pressLane: a language not heard becomes the one heard; pressing the one heard switches everything off', async () => {
    const t = await running({ ready2: true })
    await t.routers.pressLane(2)
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, true])
    await t.routers.pressLane(2)
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, false])
    expect(t.last().listeningText).toBe(MESSAGES.text(CFG.notListeningText))
    expect(bodies(t)).toEqual([2, null])
  })

  it('pressLane on a language that is not ready: no call at all', async () => {
    const t = await running({ ready2: false })
    const r = await t.routers.pressLane(2)
    expect(r.kind).toBe('ok')
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('pressPosition: the N-th language; the number of the one heard turns it off; a number beyond the languages, or a language not ready, does nothing', async () => {
    const t = await running({ ready2: true })
    await t.routers.pressPosition(2)
    expect(bodies(t)).toEqual([2])
    await t.routers.pressPosition(2)
    expect(bodies(t)).toEqual([2, null])
    await t.routers.pressPosition(1)
    expect(bodies(t)).toEqual([2, null, 1])
    await t.routers.pressPosition(3)
    await t.routers.pressPosition(9)
    expect(bodies(t)).toEqual([2, null, 1])
    const slow = await running({ ready2: false })
    await slow.routers.pressPosition(2)
    expect(slow.calls('/session/lane')).toHaveLength(0)
  })

  it('pressPosition with something that is not a position is rejected before any call', async () => {
    const t = await running({ ready2: true })
    for (const bad of [0, -2, 1.5, Number.NaN]) expect((await t.routers.pressPosition(bad)).kind).toBe('rejected')
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('pressNext: from nobody -> the first ready; then round the ready ones and back; a language not ready is skipped', async () => {
    const t = await running({ ready2: true, active: null })
    await t.routers.pressNext()
    await t.routers.pressNext()
    await t.routers.pressNext()
    expect(bodies(t)).toEqual([1, 2, 1])
    const slow = await running({ ready2: false, active: null })
    await slow.routers.pressNext()
    await slow.routers.pressNext() // the only ready one is already heard: nothing to move to
    expect(bodies(slow)).toEqual([1])
    expect(slow.last().listenOptions.map((o) => o.listening)).toEqual([true, false])
  })

  it('pressNext: nothing is ready (nobody heard) -> no call', async () => {
    const t = build({ start: () => ok(sessionStarted({ lanes: lanes(false).map((l) => ({ ...l, ready: false })), active_lane_id: null })) })
    await t.routers.prepare()
    await t.routers.start(conversation(['vi', 'en']))
    await t.routers.pressNext()
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('a one-way session: Space, a number and a button do nothing', async () => {
    const t = build()
    await t.routers.prepare()
    await t.routers.start({ deviceId: '', mode: 'one_way', sourceLang: 'vi', targetLang: 'en', conversationLanguages: [] })
    await t.routers.pressNext()
    await t.routers.pressPosition(1)
    await t.routers.pressLane(1)
    expect(t.calls('/session/lane')).toHaveLength(0)
  })

  it('presses made together are done one after another, each judged by the state the one before left', async () => {
    const t = await running({ ready2: true, active: null })
    await Promise.all([t.routers.pressNext(), t.routers.pressNext(), t.routers.pressNext()])
    expect(bodies(t)).toEqual([1, 2, 1])
  })

  it('a refused switch (409) keeps the old choice and the next press still works', async () => {
    let n = 0
    const t = await running({ ready2: true, lane: (c) => (++n === 1 ? labelled(409, errorBody('ERR_CONFLICT')) : ok({ active_lane_id: (c.body as { lane_id: number }).lane_id })) })
    const first = await t.routers.pressLane(2)
    expect(first.kind).toBe('rejected')
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([true, false])
    await t.routers.pressLane(2)
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, true])
  })
})

describe('D8 (audit R1-02) - stopping takes as long as the engine takes', () => {
  const timedOut = { kind: 'unreachable' as const, reason: 'AbortError' }

  it('the wait for POST /session/stop is longer than the engine flush limit, which is at least 60 s (bite: 30 s must fail)', () => {
    expect(CFG.engineStopFlushMs).toBeGreaterThanOrEqual(60000)
    expect(CFG.endpoints.stopSession.timeoutMs).toBeGreaterThanOrEqual(70000)
    expect(CFG.endpoints.stopSession.timeoutMs).toBeGreaterThan(CFG.engineStopFlushMs)
    expect(CFG.endpoints.stopSession.timeoutMs).toBe(CFG.engineStopFlushMs + CFG.stopWaitMarginMs)
  })

  it('the adapter uses that wait for the stop call', async () => {
    const t = await running({ ready2: true })
    await t.routers.stop()
    expect(t.http.calls.find((c) => c.path === '/session/stop')?.timeoutMs).toBe(CFG.endpoints.stopSession.timeoutMs)
  })

  it('no answer in time: the engine is asked; a session that is gone is a stop that worked', async () => {
    const t = build({
      start: () => ok(sessionStarted({ lanes: lanes(true), active_lane_id: 1 })),
      stop: () => timedOut,
      state: () => ok({ active: false, current: null }),
    })
    await t.routers.prepare()
    await t.routers.start(conversation(['vi', 'en']))
    const r = await t.routers.stop()
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text(CFG.stopTexts.user_stop) } })
    expect(t.calls('/session/current').length).toBeGreaterThan(1)
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    expect(views[0]).toMatchObject({ running: false, stopping: false })
  })

  it('no answer in time and the session still runs: "stopping" - not "unreachable", not "lost connection", and the person can stop again', async () => {
    const t = build({
      start: () => ok(sessionStarted({ lanes: lanes(true), active_lane_id: 1 })),
      stop: () => timedOut,
      state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(true), active_lane_id: 1 }) }),
    })
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    await t.routers.start(conversation(['vi', 'en']))
    const r = await t.routers.stop()
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text(CFG.stoppingText) } })
    const last = views[views.length - 1] as SessionView
    expect(last).toMatchObject({ running: true, stopping: true, canStop: true })
  })

  it('the engine says the session ended while it was stopping: "stopping" goes with it', async () => {
    const t = build({
      start: () => ok(sessionStarted({ lanes: lanes(true), active_lane_id: 1 })),
      stop: () => timedOut,
      state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(true), active_lane_id: 1 }) }),
    })
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    await t.routers.start(conversation(['vi', 'en']))
    await t.routers.stop()
    t.frame(t.noticeFrame('session_stopped'))
    expect(views[views.length - 1]).toMatchObject({ running: false, stopping: false })
  })

  it('a stop that fails for another reason (the engine cannot be reached at all) is still "unreachable"', async () => {
    const t = build({ start: () => ok(sessionStarted()), stop: () => unreachable })
    await t.routers.prepare()
    await t.routers.start(conversation(['vi', 'en']))
    expect((await t.routers.stop()).kind).toBe('unreachable')
  })

  it('a new session does not inherit "stopping"', async () => {
    const t = build({
      start: () => ok(sessionStarted({ lanes: lanes(true), active_lane_id: 1 })),
      stop: () => timedOut,
      state: () => ok({ active: true, current: sessionStarted({ lanes: lanes(true), active_lane_id: 1 }) }),
    })
    await t.routers.prepare()
    await t.routers.start(conversation(['vi', 'en']))
    await t.routers.stop()
    t.frame(t.noticeFrame('session_stopped'))
    const r = await t.routers.start(conversation(['vi', 'en']))
    expect(r.kind === 'ok' && r.view.stopping).toBe(false)
  })
})

// Three languages (vi, en, ru): the conversation the contract allows from 2.3.0 (max_lanes 3).
describe('three lanes: start, Space round all three, the number keys', () => {
  const three = () => [
    { lane_id: 1, source_lang: 'vi', target_langs: ['en', 'ru'], pivot_used: true, ready: true },
    { lane_id: 2, source_lang: 'en', target_langs: ['vi', 'ru'], pivot_used: false, ready: true },
    { lane_id: 3, source_lang: 'ru', target_langs: ['en', 'vi'], pivot_used: true, ready: true },
  ]
  const all = ['vi', 'en', 'ru'].flatMap((a) => ['vi', 'en', 'ru'].filter((b) => b !== a).map((b) => ({ source_lang: a, target_lang: b })))

  async function running3(active: number | null = null) {
    const t = build({
      languages: () => ok({ speech_languages: ['vi', 'en', 'ru'], reachable: all }),
      start: () => ok(sessionStarted({ lanes: three(), active_lane_id: active })),
    })
    await t.routers.prepare()
    const views: SessionView[] = []
    t.routers.subscribeSession((v) => views.push(v))
    await t.routers.start(conversation(['vi', 'en', 'ru']))
    return { ...t, last: () => views[views.length - 1] as SessionView, bodies: () => t.calls('/session/lane').map((c) => (c.body as { lane_id: number | null }).lane_id) }
  }

  it('starting with three languages sends three lanes in the order chosen', async () => {
    const t = await running3()
    const body = t.calls('/session/start')[0]?.body as { lanes: Array<{ source_lang: string }> }
    expect(body.lanes).toHaveLength(3)
    expect(body.lanes.map((l) => l.source_lang)).toEqual(['vi', 'en', 'ru'])
    expect(t.last().listenOptions.map((o) => o.language)).toEqual(['vi', 'en', 'ru'])
    expect(t.last().sessionLanguages).toEqual(['vi', 'en', 'ru'])
  })

  it('Space goes round 1 -> 2 -> 3 -> 1', async () => {
    const t = await running3(null)
    await t.routers.pressNext()
    await t.routers.pressNext()
    await t.routers.pressNext()
    await t.routers.pressNext()
    expect(t.bodies()).toEqual([1, 2, 3, 1])
  })

  it('the key 3 chooses the third language, and again turns it off', async () => {
    const t = await running3(1)
    await t.routers.pressPosition(3)
    expect(t.bodies()).toEqual([3])
    expect(t.last().listenOptions.map((o) => o.listening)).toEqual([false, false, true])
    await t.routers.pressPosition(3)
    expect(t.bodies()).toEqual([3, null])
  })

  it('the name of the third language comes from Intl.DisplayNames', async () => {
    const t = await running3(1)
    expect(t.last().listenOptions[2]?.label).toBe(new Intl.DisplayNames(['vi'], { type: 'language' }).of('ru'))
  })
})
