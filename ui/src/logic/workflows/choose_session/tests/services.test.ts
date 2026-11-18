import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { NoticeCodeName } from '../../../shared/frames'
import { SESSION_ID, errorBody, labelled, ok, sessionStarted, unreachable, sentenceOf } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import type { SessionView } from '../entities'
import { MESSAGES } from '../../../shared/tests/fakes'
import { buildConversationLanes } from '../services'
import { build, conversation, device, oneWay, support } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const TEXT = (key: Parameters<typeof MESSAGES.text>[0], params?: Record<string, string | number>) => MESSAGES.text(key, params)

const prepared = async (languages: unknown) => {
  const t = build({ languages: () => ok(languages) })
  const r = await t.routers.prepare()
  return r.kind === 'ok' ? r.view : r.kind
}

describe('the languages come from GET /packs/languages (language_support), never from code', () => {
  it('vi + en both ways: the sources, and for each source the other language then subtitles only', async () => {
    const v = await prepared(support())
    if (typeof v === 'string') throw new Error(v)
    expect(v.oneWay.sources.map((o) => o.code)).toEqual(['vi', 'en'])
    expect(v.oneWay.targets.vi?.map((o) => [o.code, o.subtitlesOnly])).toEqual([['en', false], ['vi', true]])
    expect(v.oneWay.targets.en?.map((o) => [o.code, o.subtitlesOnly])).toEqual([['vi', false], ['en', true]])
  })

  it('a language heard but not translatable to anything: only subtitles only', async () => {
    const v = await prepared(support({ speech_languages: ['vi'], reachable: [] }))
    if (typeof v === 'string') throw new Error(v)
    expect(v.oneWay.targets.vi?.map((o) => o.code)).toEqual(['vi'])
    expect(v.conversationAvailable).toBe(false)
  })

  it('no language heard: no choice, with the guidance sentence', async () => {
    const v = await prepared(support({ speech_languages: [], reachable: [] }))
    if (typeof v === 'string') throw new Error(v)
    expect(v.oneWay.sources).toEqual([])
    expect(v.noLanguageText).toBe(TEXT(CFG.noLanguageText))
    expect(v.selectedSourceLang).toBe('')
  })

  it('a translation whose source is not heard is not offered (bite: reachable alone must not add a source)', async () => {
    const v = await prepared(support({ speech_languages: ['vi'], reachable: [{ source_lang: 'fr', target_lang: 'de' }] }))
    if (typeof v === 'string') throw new Error(v)
    expect(v.oneWay.sources.map((o) => o.code)).toEqual(['vi'])
    expect(v.oneWay.targets.fr).toBeUndefined()
  })

  it('the subtitles-only option is called by its sentence; the others by the name of the language, with a capital', async () => {
    const v = await prepared(support())
    if (typeof v === 'string') throw new Error(v)
    expect(v.oneWay.targets.vi?.[1]?.label).toBe(TEXT(CFG.subtitlesOnlyLabel))
    expect(v.oneWay.targets.vi?.[0]?.label).toMatch(/^\p{Lu}/u)
  })
})

describe('the conversation mode: a set of languages, every ordered pair translatable', () => {
  const three = support({
    speech_languages: ['vi', 'en', 'fr'],
    reachable: [
      { source_lang: 'vi', target_lang: 'en' },
      { source_lang: 'en', target_lang: 'vi' },
      { source_lang: 'en', target_lang: 'fr' },
      // fr -> en is missing: fr and en are not a conversation pair
    ],
  })

  it('vi + en can start; with the set full the others are locked without a reason', async () => {
    const t = build()
    expect(t.routers.evaluateConversation([])).toBeDefined()
    await t.routers.prepare()
    const view = t.routers.evaluateConversation(['vi', 'en'])
    expect(view.startable).toBe(true)
    expect(view.options.map((o) => [o.code, o.selected, o.locked])).toEqual([['vi', true, false], ['en', true, false]])
  })

  it('a pair that cannot be translated both ways is locked with the reason, and cannot start', async () => {
    const t = build({ languages: () => ok(three) })
    await t.routers.prepare()
    const view = t.routers.evaluateConversation(['en'])
    const fr = view.options.find((o) => o.code === 'fr')
    expect(fr).toMatchObject({ selected: false, locked: true, lockedReason: TEXT(CFG.conversationLockedText) })
    expect(view.options.find((o) => o.code === 'vi')).toMatchObject({ locked: false, lockedReason: null })
    expect(view.startable).toBe(false)
  })

  const full = (codes: string[]) => support({ speech_languages: codes, reachable: codes.flatMap((a) => codes.filter((b) => b !== a).map((b) => ({ source_lang: a, target_lang: b }))) })

  it('more than max_lanes (3) languages are never offered: the fourth is locked and nothing starts', async () => {
    const t = build({ languages: () => ok(full(['vi', 'en', 'fr', 'de'])) })
    await t.routers.prepare()
    expect(CFG.maxLanes).toBe(3)
    const view = t.routers.evaluateConversation(['vi', 'en', 'fr'])
    expect(view.options.find((o) => o.code === 'de')).toMatchObject({ selected: false, locked: true, lockedReason: null })
    expect(view.options.filter((o) => o.selected).map((o) => o.code)).toEqual(['vi', 'en', 'fr'])
    expect(view.startable).toBe(true)
    expect(t.routers.evaluateConversation(['vi', 'en', 'fr', 'de']).startable).toBe(false)
  })

  it('three languages are offered while the set has room: the third is not locked, and every ordered pair of the three is checked', async () => {
    const t = build({ languages: () => ok(full(['vi', 'en', 'fr'])) })
    await t.routers.prepare()
    const two = t.routers.evaluateConversation(['vi', 'en'])
    expect(two.options.find((o) => o.code === 'fr')).toMatchObject({ locked: false })
    expect(t.routers.evaluateConversation(['vi', 'en', 'fr']).startable).toBe(true)
  })

  it('a pair that does not translate (reachable lacks one direction) keeps the three from starting; a path through English counts as reachable', async () => {
    const missing = support({
      speech_languages: ['vi', 'en', 'fr'],
      reachable: [['vi', 'en'], ['en', 'vi'], ['en', 'fr'], ['fr', 'en'], ['vi', 'fr'], ['fr', 'vi']]
        .filter(([a, b]) => !(a === 'fr' && b === 'vi'))
        .map(([a, b]) => ({ source_lang: a, target_lang: b })),
    })
    const t = build({ languages: () => ok(missing) })
    await t.routers.prepare()
    expect(t.routers.evaluateConversation(['vi', 'en', 'fr']).startable).toBe(false)
    expect(t.routers.evaluateConversation(['vi', 'en']).options.find((o) => o.code === 'fr')).toMatchObject({ locked: true })
    const t2 = build({ languages: () => ok(full(['vi', 'en', 'fr'])) })
    await t2.routers.prepare()
    expect(t2.routers.evaluateConversation(['vi', 'fr']).startable).toBe(true)
  })

  it('the language name comes from the message source (Intl.DisplayNames), never a hard-coded string', async () => {
    const t = build({ languages: () => ok(full(['vi', 'en', 'ru'])) })
    await t.routers.prepare()
    const ru = t.routers.evaluateConversation([]).options.find((o) => o.code === 'ru')
    expect(ru?.label).toBe(new Intl.DisplayNames(['vi'], { type: 'language' }).of('ru'))
    expect(ru?.label).toBe(MESSAGES.languageName('ru'))
  })

  it('one language is not a conversation', async () => {
    const t = build()
    await t.routers.prepare()
    expect(t.routers.evaluateConversation(['vi']).startable).toBe(false)
    expect(t.routers.evaluateConversation([]).startable).toBe(false)
  })

  it('prepare offers the saved set when it still works, else the first pair that works both ways', async () => {
    const saved = (languages: string[]) => ({ sourceLang: 'vi', targetLang: 'en', sessionMode: 'conversation' as const, conversationLanguages: languages, deviceName: null, hostApi: null, measurementMode: false })
    const keep = await build({ languages: () => ok(three) }, { saved: saved(['vi', 'en']) }).routers.prepare()
    expect(keep.kind === 'ok' && keep.view.selectedConversationLanguages).toEqual(['vi', 'en'])
    expect(keep.kind === 'ok' && keep.view.selectedMode).toBe('conversation')
    const broken = await build({ languages: () => ok(three) }, { saved: saved(['en', 'fr']) }).routers.prepare()
    expect(broken.kind === 'ok' && broken.view.selectedConversationLanguages).toEqual(['vi', 'en'])
    const none = await build({ languages: () => ok(support({ speech_languages: ['vi'], reachable: [] })) }, { saved: saved(['vi', 'en']) }).routers.prepare()
    expect(none.kind === 'ok' && none.view.selectedMode).toBe('one_way')
  })

  it('the lanes of a conversation: one for each language, the other languages as its targets, in the order chosen', () => {
    expect(buildConversationLanes(['vi', 'en'])).toEqual([
      { source_lang: 'vi', target_langs: ['en'] },
      { source_lang: 'en', target_langs: ['vi'] },
    ])
    expect(buildConversationLanes(['en', 'vi'])).toEqual([
      { source_lang: 'en', target_langs: ['vi'] },
      { source_lang: 'vi', target_langs: ['en'] },
    ])
    expect(buildConversationLanes(['vi', 'en', 'fr'])[2]).toEqual({ source_lang: 'fr', target_langs: ['vi', 'en'] })
  })
})

describe('prepare', () => {
  it('lists the default micro first, then each device with its driver; nothing is selected but the default', async () => {
    const t = build()
    const r = await t.routers.prepare()
    expect(r.kind).toBe('ok')
    if (r.kind !== 'ok') return
    expect(r.view.devices.map((d) => d.label)).toEqual([TEXT(CFG.defaultDeviceLabel), 'Mic A (Windows WASAPI)', 'Mic B (MME)'])
    expect(new Set(r.view.devices.map((d) => d.id)).size).toBe(3)
    expect(r.view.selectedDeviceId).toBe('')
    expect([r.view.selectedMode, r.view.selectedSourceLang, r.view.selectedTargetLang]).toEqual(['one_way', 'vi', 'en'])
    expect(r.view.session).toEqual({ running: false, sessionId: null, stopping: false, recordsText: false, runningText: null, listenOptions: [], listeningText: null, sessionLanguages: [], canStart: true, canStop: false })
  })

  it('the saved micro and languages come back selected; a saved one that no longer exists falls back', async () => {
    const t = build({}, { saved: { sourceLang: 'en', targetLang: 'vi', sessionMode: 'one_way', conversationLanguages: [], deviceName: 'Mic B', hostApi: 'MME', measurementMode: false } })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && [r.view.selectedSourceLang, r.view.selectedTargetLang]).toEqual(['en', 'vi'])
    expect(r.kind === 'ok' && r.view.devices.find((d) => d.id === r.view.selectedDeviceId)?.label).toBe('Mic B (MME)')
    const gone = build({}, { saved: { sourceLang: 'fr', targetLang: 'de', sessionMode: 'one_way', conversationLanguages: [], deviceName: 'Unplugged', hostApi: null, measurementMode: false } })
    const g = await gone.routers.prepare()
    expect(g.kind === 'ok' && g.view.selectedDeviceId).toBe('')
    expect(g.kind === 'ok' && [g.view.selectedSourceLang, g.view.selectedTargetLang]).toEqual(['vi', 'en'])
  })

  it('a running session is reported as running, with its languages', async () => {
    const t = build({ state: () => ok({ active: true, current: sessionStarted() }) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.session).toMatchObject({ running: true, canStart: false, canStop: true })
    expect(r.kind === 'ok' && r.view.session.runningText).toContain(TEXT(CFG.runningText).slice(0, 5))
    expect(r.kind === 'ok' && r.view.session.runningText).toContain(CFG.arrow)
  })

  it.each([
    ['devices', { devices: () => labelled(500, errorBody('ERR_INTERNAL')) }, 'rejected'],
    ['languages', { languages: () => unreachable }, 'unreachable'],
    ['state', { state: () => ok({ nonsense: 1 }) }, 'contract_violation'],
  ] as const)('a failed %s call stops the chain and is shown as %s', async (_n, routes, kind) => {
    const t = build(routes)
    expect((await t.routers.prepare()).kind).toBe(kind)
    expect(t.http.calls.length).toBeLessThanOrEqual(3)
    if (kind !== 'contract_violation') expect(t.calls('/session/current')).toHaveLength(0)
  })

  it('unreadable saved settings are not an error', async () => {
    const t = build({}, { saved: null })
    expect((await t.routers.prepare()).kind).toBe('ok')
  })
})

describe('refreshDevices', () => {
  it('keeps the selection when the micro is still there, falls back to the default when it was unplugged', async () => {
    let list = [device('Mic A'), device('Mic B', 'MME')]
    const t = build({ devices: () => ok(list) })
    const p = await t.routers.prepare()
    const bId = p.kind === 'ok' ? (p.view.devices.find((d) => d.label.startsWith('Mic B'))?.id ?? 'x') : 'x'
    expect(await t.routers.refreshDevices(bId)).toMatchObject({ kind: 'ok', view: { selectedDeviceId: bId } })
    list = [device('Mic A')]
    const r = await t.routers.refreshDevices(bId)
    expect(r).toMatchObject({ kind: 'ok', view: { selectedDeviceId: '' } })
    expect(r.kind === 'ok' && r.view.devices).toHaveLength(2)
  })

  it('a failure is shown, the old list is kept', async () => {
    const t = build({ devices: () => unreachable })
    expect((await t.routers.refreshDevices('')).kind).toBe('unreachable')
  })
})

describe('probe (the guidance for each status)', () => {
  const prepared = async (probe: () => ReturnType<typeof ok>) => {
    const t = build({ probe })
    await t.routers.prepare()
    return t
  }
  const body = (status: string, rms: number | null, bluetooth = false) =>
    ok({ status, rms_dbfs: rms, native_sample_rate: 48000, low_quality_bluetooth_suspected: bluetooth })

  it('ok: green and a meter fraction', async () => {
    const t = await prepared(() => body('ok', -30))
    const r = await t.routers.probe({ deviceId: '' })
    expect(r).toMatchObject({ kind: 'ok', view: { severity: 'ok', statusText: TEXT(CFG.probeTexts.ok.text), levelFraction: 0.5, qualityNote: null } })
    expect(t.calls('/audio/probe')[0]?.body).toEqual({ device_name: null, host_api: null, duration_ms: CFG.probeDurationMs })
  })

  it.each([
    ['digital_silence', -120, 'problem'],
    ['too_quiet', -55, 'warning'],
    ['open_failed', null, 'problem'],
  ] as const)('%s gives advice of severity %s', async (status, rms, severity) => {
    const t = await prepared(() => body(status, rms))
    const r = await t.routers.probe({ deviceId: '' })
    expect(r).toMatchObject({ kind: 'ok', view: { severity, statusText: TEXT(CFG.probeTexts[status].text) } })
    if (rms === null) expect(r.kind === 'ok' && r.view.levelFraction).toBeNull()
    else expect(r.kind === 'ok' && r.view.levelFraction).toBeCloseTo(Math.max(0, (rms + 60) / 60), 5)
  })

  it('the meter fraction is clamped to 0..1', async () => {
    const loud = await (await prepared(() => body('ok', 5))).routers.probe({ deviceId: '' })
    expect(loud.kind === 'ok' && loud.view.levelFraction).toBe(1)
  })

  it('the meter fraction is clamped at the quiet end too (U-006c: a level below the floor is empty, never negative)', async () => {
    const quiet = await (await prepared(() => body('digital_silence', -140))).routers.probe({ deviceId: '' })
    expect(quiet.kind === 'ok' && quiet.view.levelFraction).toBe(0)
  })

  it.each(['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const)('the view carries the probe status (%s) for the icon beside the bars', async (status) => {
    const r = await (await prepared(() => body(status, status === 'open_failed' ? null : -30))).routers.probe({ deviceId: '' })
    expect(r.kind === 'ok' && r.view.status).toBe(status)
  })

  it('a suspected low-quality (Bluetooth) micro adds the note', async () => {
    const t = await prepared(() => body('ok', -25, true))
    const r = await t.routers.probe({ deviceId: '' })
    expect(r.kind === 'ok' && r.view.qualityNote).toBe(TEXT(CFG.bluetoothNote))
  })

  it('probes the chosen device by name and driver', async () => {
    const t = await prepared(() => body('ok', -20))
    const p = await t.routers.prepare()
    const id = p.kind === 'ok' ? (p.view.devices.find((d) => d.label.startsWith('Mic B'))?.id ?? '') : ''
    await t.routers.probe({ deviceId: id })
    expect(t.calls('/audio/probe')[0]?.body).toMatchObject({ device_name: 'Mic B', host_api: 'MME' })
  })

  it('424 ERR_DEVICE_UNAVAILABLE is rejected with the device sentence', async () => {
    const t = await prepared(() => labelled(424, errorBody('ERR_DEVICE_UNAVAILABLE')))
    expect(await t.routers.probe({ deviceId: '' })).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_DEVICE_UNAVAILABLE', message: sentenceOf(CFG.errorMessages.ERR_DEVICE_UNAVAILABLE) })
  })

  it('a device id that is not in the list is rejected before any call', async () => {
    const t = await prepared(() => body('ok', -20))
    const r = await t.routers.probe({ deviceId: 'ghost' })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { deviceId: 'IN_not_in_list' } })
    expect(t.calls('/audio/probe')).toHaveLength(0)
  })

  it('unreachable and a violating body are shown as such', async () => {
    expect((await (await prepared(() => unreachable)).routers.probe({ deviceId: '' })).kind).toBe('unreachable')
    expect((await (await prepared(() => ok({ status: 'ok' }))).routers.probe({ deviceId: '' })).kind).toBe('contract_violation')
  })
})

describe('start and stop', () => {
  const startedOnce = async (over = {}) => {
    const t = build({}, over)
    await t.routers.prepare()
    return t
  }

  it('sends the chosen micro and direction, remembers the choice first, and reports the session as running', async () => {
    const t = await startedOnce()
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    const r = await t.routers.start(oneWay('vi', 'en'))
    expect(r).toMatchObject({ kind: 'ok', view: { running: true, canStart: false, canStop: true } })
    expect(t.calls('/session/start')[0]?.body).toEqual({
      source: { kind: 'microphone', device_name: null, host_api: null, file_path: null, realtime_factor: 1 },
      lanes: [{ source_lang: 'vi', target_langs: ['en'] }],
      log_text: false,
    })
    expect(t.savedSelections).toEqual([{ sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way', conversationLanguages: [], deviceName: null, hostApi: null }])
    expect(JSON.stringify(t.calls('/session/start')[0]?.body)).not.toContain('direction')
    expect(seen[seen.length - 1]?.running).toBe(true)
  })

  it('subtitles only: the target is the language itself, and it stays a subtitles-only lane', async () => {
    const t = await startedOnce()
    await t.routers.start(oneWay('vi', 'vi'))
    expect(t.calls('/session/start')[0]?.body).toMatchObject({ lanes: [{ source_lang: 'vi', target_langs: ['vi'] }] })
  })

  it('a conversation sends one lane for each language, in the order chosen, and remembers the set and the mode', async () => {
    const t = await startedOnce()
    const r = await t.routers.start(conversation(['en', 'vi']))
    expect(r.kind).toBe('ok')
    expect(t.calls('/session/start')[0]?.body).toMatchObject({
      lanes: [
        { source_lang: 'en', target_langs: ['vi'] },
        { source_lang: 'vi', target_langs: ['en'] },
      ],
    })
    expect(t.savedSelections[0]).toMatchObject({ sessionMode: 'conversation', conversationLanguages: ['en', 'vi'] })
  })

  it('a running conversation says the languages and the one being heard (by name), from the lanes of the session', async () => {
    const lanes = [
      { lane_id: 1, source_lang: 'en', target_langs: ['vi'], pivot_used: false, ready: true },
      { lane_id: 2, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: false },
    ]
    const t = build({ start: () => ok(sessionStarted({ lanes, active_lane_id: 1 })) })
    await t.routers.prepare()
    const r = await t.routers.start(conversation(['en', 'vi']))
    const text = r.kind === 'ok' ? (r.view.runningText ?? '') : ''
    expect(text).toContain(CFG.conversationArrow)
    expect(text).toContain(t.services.evaluateConversation(['en']).options[0]?.label ?? '?')
    expect(text).toContain(TEXT(CFG.listeningText, { language: MESSAGES.languageName('en') }).replace('.', ''))
  })

  it('log_text follows the measurement mode of the saved settings and is off otherwise', async () => {
    const on = await startedOnce({ saved: { sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way', conversationLanguages: [], deviceName: null, hostApi: null, measurementMode: true } })
    await on.routers.start(oneWay('vi', 'en'))
    expect(on.calls('/session/start')[0]?.body).toMatchObject({ log_text: true })
  })

  it('a named micro is sent by name and driver', async () => {
    const t = await startedOnce()
    const p = await t.routers.prepare()
    const id = p.kind === 'ok' ? (p.view.devices.find((d) => d.label.startsWith('Mic B'))?.id ?? '') : ''
    await t.routers.start(oneWay('vi', 'en', id))
    expect(t.calls('/session/start')[0]?.body).toMatchObject({ source: { device_name: 'Mic B', host_api: 'MME' } })
  })

  it('503 ERR_NOT_READY: the machine profile is applied and the start is tried once more (plan Q4)', async () => {
    let n = 0
    const t = build({ start: () => (++n === 1 ? labelled(503, errorBody('ERR_NOT_READY')) : ok(sessionStarted())) })
    await t.routers.prepare()
    const r = await t.routers.start(oneWay('vi', 'en'))
    expect(r.kind).toBe('ok')
    expect(t.ensureCalls()).toBe(1)
    expect(t.calls('/session/start')).toHaveLength(2)
  })

  it('503 twice: only one retry, then the ERR_NOT_READY sentence', async () => {
    const t = build({ start: () => labelled(503, errorBody('ERR_NOT_READY')) })
    await t.routers.prepare()
    expect(await t.routers.start(oneWay('vi', 'en'))).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_READY', message: sentenceOf(CFG.errorMessages.ERR_NOT_READY) })
    expect(t.calls('/session/start')).toHaveLength(1 + CFG.notReadyRetries)
    expect(t.ensureCalls()).toBe(CFG.notReadyRetries)
  })

  it('503 and the profile could not be applied: no second start', async () => {
    const t = build({ start: () => labelled(503, errorBody('ERR_NOT_READY')) }, { ensure: () => Promise.resolve(false) })
    await t.routers.prepare()
    expect((await t.routers.start(oneWay('vi', 'en'))).kind).toBe('rejected')
    expect(t.calls('/session/start')).toHaveLength(1)
  })

  it('other declared errors are not retried', async () => {
    const t = build({ start: () => labelled(409, errorBody('ERR_CONFLICT')) })
    await t.routers.prepare()
    expect(await t.routers.start(oneWay('vi', 'en'))).toMatchObject({ kind: 'rejected', code: 'ERR_CONFLICT' })
    expect(t.ensureCalls()).toBe(0)
    expect((await t.routers.prepare()).kind === 'ok').toBe(true)
  })

  it.each([
    [404, 'ERR_PACK_MISSING'],
    [422, 'ERR_PACK_INVALID'],
    [424, 'ERR_DEVICE_UNAVAILABLE'],
    [400, 'ERR_VALIDATION'],
  ])('start %s -> the sentence of %s, not running', async (label, code) => {
    const t = build({ start: () => labelled(label, errorBody(code)) })
    await t.routers.prepare()
    const r = await t.routers.start(oneWay('vi', 'en'))
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code, message: sentenceOf(CFG.errorMessages[code]) })
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]?.running).toBe(false)
  })

  it('unreachable and contract violations on start are shown as such and nothing runs', async () => {
    const a = build({ start: () => unreachable })
    await a.routers.prepare()
    expect((await a.routers.start(oneWay('vi', 'en'))).kind).toBe('unreachable')
    const b = build({ start: () => ok({ nonsense: true }) })
    await b.routers.prepare()
    expect((await b.routers.start(oneWay('vi', 'en'))).kind).toBe('contract_violation')
  })

  it('Routers reject empty or malformed languages without calling out; Services reject languages, a set or a device that are not offered', async () => {
    const t = await startedOnce()
    const before = t.http.calls.length
    expect(await t.routers.start({ ...oneWay('', ''), sourceLang: '' })).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { sourceLang: 'IN_required', targetLang: 'IN_required' } })
    expect(await t.routers.start(oneWay('vie', 'en'))).toMatchObject({ kind: 'rejected', fieldErrors: { sourceLang: 'IN_violates' } })
    expect(await t.routers.start(oneWay('fr', 'de'))).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { sourceLang: 'IN_not_in_list' } })
    expect(await t.routers.start(oneWay('vi', 'fr'))).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { targetLang: 'IN_not_in_list' } })
    expect(await t.routers.start(oneWay('vi', 'en', 'ghost'))).toMatchObject({ kind: 'rejected', fieldErrors: { deviceId: 'IN_not_in_list' } })
    expect(await t.routers.start({ ...oneWay('vi', 'en'), mode: 'meeting' as 'one_way' })).toMatchObject({ kind: 'rejected', fieldErrors: { mode: 'IN_not_in_list' } })
    // conversation: none, too many (above max_lanes), a bad code, a set that is not a pair that translates
    expect(await t.routers.start(conversation([]))).toMatchObject({ kind: 'rejected', fieldErrors: { conversationLanguages: 'IN_required' } })
    expect(await t.routers.start(conversation(['vi', 'en', 'fr', 'de']))).toMatchObject({ kind: 'rejected', fieldErrors: { conversationLanguages: 'IN_violates' } })
    expect(await t.routers.start(conversation(['vi', 'en', 'fr']))).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { conversationLanguages: 'IN_not_in_list' } })
    expect(await t.routers.start(conversation(['vi', 'EN']))).toMatchObject({ kind: 'rejected', fieldErrors: { conversationLanguages: 'IN_violates' } })
    expect(await t.routers.start(conversation(['vi']))).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { conversationLanguages: 'IN_not_in_list' } })
    expect(await t.routers.start(conversation(['vi', 'fr']))).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { conversationLanguages: 'IN_not_in_list' } })
    expect(t.http.calls.length).toBe(before)
    expect(t.savedSelections).toEqual([])
  })

  it('stop sends the running session id, reports no count (U-006c S8), and the session is no longer running', async () => {
    const t = await startedOnce()
    await t.routers.start(oneWay('vi', 'en'))
    const r = await t.routers.stop()
    expect(t.calls('/session/stop')[0]?.body).toEqual({ session_id: SESSION_ID })
    expect(r).toEqual({ kind: 'ok', view: { text: TEXT(CFG.stopTexts.user_stop) } })
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]).toMatchObject({ running: false, canStart: true, canStop: false })
  })

  it('stop with nothing running makes no call', async () => {
    const t = await startedOnce()
    expect((await t.routers.stop()).kind).toBe('ok')
    expect(t.calls('/session/stop')).toHaveLength(0)
  })

  it('stop answered 404: the session was already gone, so it is no longer shown as running, and the user is told', async () => {
    const t = build({ stop: () => labelled(404, errorBody('ERR_NOT_FOUND')) })
    await t.routers.prepare()
    await t.routers.start(oneWay('vi', 'en'))
    expect(await t.routers.stop()).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_FOUND', message: sentenceOf(CFG.errorMessages.ERR_NOT_FOUND) })
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]?.running).toBe(false)
  })

  it('stop unreachable keeps the session shown as running (it may still be)', async () => {
    const t = build({ stop: () => unreachable })
    await t.routers.prepare()
    await t.routers.start(oneWay('vi', 'en'))
    expect((await t.routers.stop()).kind).toBe('unreachable')
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]?.running).toBe(true)
  })
})

describe('the frame stream (plan Q7)', () => {
  const ENDING: NoticeCodeName[] = ['source_ended', 'recognition_failed', 'translation_failed']

  it.each(ENDING)('%s turns a running session back to "can start"', async (code) => {
    const t = build()
    await t.routers.prepare()
    await t.routers.start(oneWay('vi', 'en'))
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    t.frame(t.noticeFrame(code))
    expect(seen[seen.length - 1]).toMatchObject({ running: false, canStart: true })
  })

  it('session_ready from a session started elsewhere shows it as running; other notices change nothing', async () => {
    const t = build()
    await t.routers.prepare()
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    t.frame(t.noticeFrame('mic_lost'))
    expect(seen[seen.length - 1]?.running).toBe(false)
    t.frame(t.noticeFrame('session_ready'))
    expect(seen[seen.length - 1]).toMatchObject({ running: true, canStop: true })
  })

  it('every one of the 14 notice codes has an effect in Configs', () => {
    expect(Object.keys(CFG.noticeEffects)).toHaveLength(14)
    for (const effect of Object.values(CFG.noticeEffects)) expect(['running', 'ended', 'none']).toContain(effect)
  })
})

describe('Configs', () => {
  it('every error code declared by the endpoints has a sentence (walked from the label tables)', () => {
    const codes = new Set<string>()
    for (const ep of Object.values(CFG.endpoints)) for (const label of Object.values(ep.labels)) if (label !== 'ok') codes.add(label)
    expect(codes.size).toBeGreaterThanOrEqual(8)
    for (const code of codes) expect(CFG.errorMessages[code] !== undefined || (MESSAGES.errors as Record<string, string>)[code] !== undefined, code).toBe(true)
  })

  it('every probe status has guidance', () => {
    for (const status of ['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const) expect(TEXT(CFG.probeTexts[status].text).length).toBeGreaterThan(10)
  })

  it('the probe duration is within the contract range and the microphone factor is 1.0', () => {
    expect(CFG.probeDurationMs).toBeGreaterThanOrEqual(1000)
    expect(CFG.probeDurationMs).toBeLessThanOrEqual(2000)
    expect(CFG.microphoneRealtimeFactor).toBe(1)
  })
})
