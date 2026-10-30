// U-003 (plan P4): a change of the installed packs rebuilds the directions without import between workflows; and the
// "writes text to the log" flag of a running session (plan P8).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import type { DirectionListView, SessionView } from '../entities'
import { EN_ASR, MT, VAD, VI_ASR, build } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const packCalls = (t: ReturnType<typeof build>) => t.http.calls.filter((c) => c.path === '/packs').length

describe('the packs changed signal', () => {
  it('rebuilds the directions from GET /packs and tells the listeners', async () => {
    let packs: unknown[] = [VAD, VI_ASR]
    const t = build({ packs: () => ok(packs) })
    const first = await t.routers.prepare()
    expect(first.kind === 'ok' && first.view.directions.map((d) => d.id)).toEqual(['vi>vi'])
    const heard: DirectionListView[] = []
    t.routers.subscribeDirections((v) => heard.push(v))
    packs = [VAD, VI_ASR, EN_ASR, MT]
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect(heard[0]?.directions.map((d) => d.id)).toEqual(['en>vi', 'vi>en', 'vi>vi', 'en>en'])
    expect(heard[0]?.noDirectionText).toBeNull()
  })

  it('the rebuilt directions are the ones a start accepts (a pack added after prepare)', async () => {
    let packs: unknown[] = [VAD, VI_ASR]
    const t = build({ packs: () => ok(packs) })
    await t.routers.prepare()
    const refused = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(refused).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { directionId: 'IN_not_in_list' } })
    const heard: DirectionListView[] = []
    t.routers.subscribeDirections((v) => heard.push(v))
    packs = [VAD, VI_ASR, MT]
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect((await t.routers.start({ deviceId: '', directionId: 'vi>en' })).kind).toBe('ok')
  })

  it('a pack removed: the direction goes away; with none left the guiding sentence comes back', async () => {
    let packs: unknown[] = [VAD, VI_ASR, MT]
    const t = build({ packs: () => ok(packs) })
    await t.routers.prepare()
    const heard: DirectionListView[] = []
    t.routers.subscribeDirections((v) => heard.push(v))
    packs = [VAD, VI_ASR]
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect(heard[0]?.directions.map((d) => d.id)).toEqual(['vi>vi'])
    packs = [VAD]
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(2))
    expect(heard[1]).toEqual({ directions: [], noDirectionText: CFG.noDirectionText })
  })

  it('with no listener the signal costs no call (prepare rebuilds the directions when the screen opens)', async () => {
    const t = build()
    await t.routers.prepare()
    const before = packCalls(t)
    t.packsChanged()
    await Promise.resolve()
    expect(packCalls(t)).toBe(before)
  })

  it('an unsubscribed listener hears nothing', async () => {
    const t = build()
    await t.routers.prepare()
    const heard: DirectionListView[] = []
    const off = t.routers.subscribeDirections((v) => heard.push(v))
    off()
    t.packsChanged()
    await Promise.resolve()
    expect(heard).toHaveLength(0)
  })

  it('a failed re-read keeps the old directions and tells nobody', async () => {
    let down = false
    const t = build({ packs: () => (down ? unreachable : ok([VAD, VI_ASR])) })
    await t.routers.prepare()
    const heard: DirectionListView[] = []
    t.routers.subscribeDirections((v) => heard.push(v))
    down = true
    t.packsChanged()
    await vi.waitFor(() => expect(packCalls(t)).toBe(2))
    await Promise.resolve()
    expect(heard).toHaveLength(0)
    expect((await t.routers.start({ deviceId: '', directionId: 'vi>vi' })).kind).toBe('ok')
  })

  it('it does not measure the machine again (plan P4)', async () => {
    const t = build()
    await t.routers.prepare()
    t.routers.subscribeDirections(() => undefined)
    t.packsChanged()
    await vi.waitFor(() => expect(packCalls(t)).toBe(2))
    expect(t.ensureCalls()).toBe(0)
  })
})

describe('recordsText: a running session that writes text to the log is labelled (plan P8)', () => {
  const saved = (measurementMode: boolean) => ({ sourceLang: 'vi', targetLang: 'en', deviceName: null, hostApi: null, measurementMode })

  it('started with measurement mode on: log_text is true and the view says so; stopped: no longer', async () => {
    const t = build({}, { saved: saved(true) })
    await t.routers.prepare()
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(t.http.calls.find((c) => c.path === '/session/start')?.body).toMatchObject({ log_text: true })
    expect(r.kind === 'ok' && r.view.recordsText).toBe(true)
    await t.routers.stop()
    expect(seen[seen.length - 1]).toMatchObject({ running: false, recordsText: false })
  })

  it('started with it off: log_text is false and there is no label', async () => {
    const t = build({}, { saved: saved(false) })
    await t.routers.prepare()
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(t.http.calls.find((c) => c.path === '/session/start')?.body).toMatchObject({ log_text: false })
    expect(r.kind === 'ok' && r.view.recordsText).toBe(false)
  })

  it('a session found already running says so itself: the label follows its log_text, not the setting (plan H6)', async () => {
    const withText = { active: true, current: sessionStarted({ log_text: true }) }
    const on = build({ state: () => ok(withText) }, { saved: saved(false) })
    const a = await on.routers.prepare()
    expect(a.kind === 'ok' && a.view.session.recordsText).toBe(true)
    const noText = { active: true, current: sessionStarted({ log_text: false }) }
    const off = build({ state: () => ok(noText) }, { saved: saved(true) })
    const b = await off.routers.prepare()
    expect(b.kind === 'ok' && b.view.session.recordsText).toBe(false)
  })

  it('the label follows the log_text the engine answered to POST /session/start, not the one asked for', async () => {
    const t = build({ start: () => ok(sessionStarted({ log_text: false })) }, { saved: saved(true) })
    await t.routers.prepare()
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(t.http.calls.find((c) => c.path === '/session/start')?.body).toMatchObject({ log_text: true })
    expect(r.kind === 'ok' && r.view.recordsText).toBe(false)
  })

  it('an idle session never carries the label', async () => {
    const t = build({}, { saved: saved(true) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.session).toMatchObject({ running: false, recordsText: false })
  })
})
