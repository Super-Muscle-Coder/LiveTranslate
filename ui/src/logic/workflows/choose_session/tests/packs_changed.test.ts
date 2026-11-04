// U-003 (plan P4): a change of the installed packs rebuilds the languages without import between workflows; and the
// "writes text to the log" flag of a running session (plan P8).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import type { LanguageListView, SessionView } from '../entities'
import { build, oneWay, support } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const languageCalls = (t: ReturnType<typeof build>) => t.http.calls.filter((c) => c.path === '/packs/languages').length
const viOnly = support({ speech_languages: ['vi'], reachable: [] })

describe('the packs changed signal', () => {
  it('reads GET /packs/languages again and tells the listeners', async () => {
    let languages: unknown = viOnly
    const t = build({ languages: () => ok(languages) })
    const first = await t.routers.prepare()
    expect(first.kind === 'ok' && first.view.oneWay.sources.map((o) => o.code)).toEqual(['vi'])
    const heard: LanguageListView[] = []
    t.routers.subscribeLanguages((v) => heard.push(v))
    languages = support()
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect(heard[0]?.oneWay.sources.map((o) => o.code)).toEqual(['vi', 'en'])
    expect(heard[0]?.conversationAvailable).toBe(true)
    expect(heard[0]?.noLanguageText).toBeNull()
  })

  it('the rebuilt languages are the ones a start accepts (a pack added after prepare)', async () => {
    let languages: unknown = viOnly
    const t = build({ languages: () => ok(languages) })
    await t.routers.prepare()
    const refused = await t.routers.start(oneWay('vi', 'en'))
    expect(refused).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { targetLang: 'IN_not_in_list' } })
    const heard: LanguageListView[] = []
    t.routers.subscribeLanguages((v) => heard.push(v))
    languages = support()
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect((await t.routers.start(oneWay('vi', 'en'))).kind).toBe('ok')
  })

  it('a pack removed: the target goes away; with none left the guiding sentence comes back', async () => {
    let languages: unknown = support()
    const t = build({ languages: () => ok(languages) })
    await t.routers.prepare()
    const heard: LanguageListView[] = []
    t.routers.subscribeLanguages((v) => heard.push(v))
    languages = viOnly
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(1))
    expect(heard[0]?.oneWay.targets.vi?.map((o) => o.code)).toEqual(['vi'])
    expect(heard[0]?.conversationAvailable).toBe(false)
    languages = support({ speech_languages: [], reachable: [] })
    t.packsChanged()
    await vi.waitFor(() => expect(heard).toHaveLength(2))
    expect(heard[1]).toMatchObject({ noLanguageText: MESSAGES.text(CFG.noLanguageText), conversationAvailable: false })
    expect(heard[1]?.oneWay.sources).toEqual([])
  })

  it('with no listener the signal costs no call (prepare reads the languages when the screen opens)', async () => {
    const t = build()
    await t.routers.prepare()
    const before = languageCalls(t)
    t.packsChanged()
    await Promise.resolve()
    expect(languageCalls(t)).toBe(before)
  })

  it('an unsubscribed listener hears nothing', async () => {
    const t = build()
    await t.routers.prepare()
    const heard: LanguageListView[] = []
    const off = t.routers.subscribeLanguages((v) => heard.push(v))
    off()
    t.packsChanged()
    await Promise.resolve()
    expect(heard).toHaveLength(0)
  })

  it('a failed re-read keeps the old languages and tells nobody', async () => {
    let down = false
    const t = build({ languages: () => (down ? unreachable : ok(viOnly)) })
    await t.routers.prepare()
    const heard: LanguageListView[] = []
    t.routers.subscribeLanguages((v) => heard.push(v))
    down = true
    t.packsChanged()
    await vi.waitFor(() => expect(languageCalls(t)).toBe(2))
    await Promise.resolve()
    expect(heard).toHaveLength(0)
    expect((await t.routers.start(oneWay('vi', 'vi'))).kind).toBe('ok')
  })

  it('it does not measure the machine again (plan P4)', async () => {
    const t = build()
    await t.routers.prepare()
    t.routers.subscribeLanguages(() => undefined)
    t.packsChanged()
    await vi.waitFor(() => expect(languageCalls(t)).toBe(2))
    expect(t.ensureCalls()).toBe(0)
  })
})

describe('recordsText: a running session that writes text to the log is labelled (plan P8)', () => {
  const saved = (measurementMode: boolean) => ({ sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way' as const, conversationLanguages: [] as string[], deviceName: null, hostApi: null, measurementMode })

  it('started with measurement mode on: log_text is true and the view says so; stopped: no longer', async () => {
    const t = build({}, { saved: saved(true) })
    await t.routers.prepare()
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    const r = await t.routers.start(oneWay('vi', 'en'))
    expect(t.http.calls.find((c) => c.path === '/session/start')?.body).toMatchObject({ log_text: true })
    expect(r.kind === 'ok' && r.view.recordsText).toBe(true)
    await t.routers.stop()
    expect(seen[seen.length - 1]).toMatchObject({ running: false, recordsText: false })
  })

  it('started with it off: log_text is false and there is no label', async () => {
    const t = build({}, { saved: saved(false) })
    await t.routers.prepare()
    const r = await t.routers.start(oneWay('vi', 'en'))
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
    const r = await t.routers.start(oneWay('vi', 'en'))
    expect(t.http.calls.find((c) => c.path === '/session/start')?.body).toMatchObject({ log_text: true })
    expect(r.kind === 'ok' && r.view.recordsText).toBe(false)
  })

  it('an idle session never carries the label', async () => {
    const t = build({}, { saved: saved(true) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.session).toMatchObject({ running: false, recordsText: false })
  })
})
