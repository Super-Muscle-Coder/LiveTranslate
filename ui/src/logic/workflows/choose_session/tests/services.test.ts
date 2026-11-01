import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { NoticeCodeName } from '../../../shared/frames'
import { SESSION_ID, errorBody, labelled, ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import type { SessionView } from '../entities'
import { EN_ASR, MT, VAD, VI_ASR, build, device, pack } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const directionIds = async (packs: unknown[]) => {
  const t = build({ packs: () => ok(packs) })
  const r = await t.routers.prepare()
  return r.kind === 'ok' ? r.view.directions.map((d) => d.id) : r.kind
}

describe('directions come from the installed packs (plan Q3)', () => {
  it('vi + en recognition and the envit5 translation pack: both translations, then both subtitles-only', async () => {
    expect(await directionIds([VAD, VI_ASR, EN_ASR, MT])).toEqual(['en>vi', 'vi>en', 'vi>vi', 'en>en'])
  })

  it('only a Vietnamese recognition pack: subtitles only (vi>vi), no translation even if an mt pack exists', async () => {
    expect(await directionIds([VAD, VI_ASR, MT])).toEqual(['vi>en', 'vi>vi'])
    expect(await directionIds([VAD, VI_ASR])).toEqual(['vi>vi'])
  })

  it('no recognition pack: no direction, with the guidance sentence', async () => {
    const t = build({ packs: () => ok([VAD, MT]) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.directions).toEqual([])
    expect(r.kind === 'ok' && r.view.noDirectionText).toBe(CFG.noDirectionText)
    expect(r.kind === 'ok' && r.view.selectedDirectionId).toBeNull()
  })

  it('a pack whose integrity failed is ignored; not_verified is used', async () => {
    expect(await directionIds([VI_ASR, { ...EN_ASR, integrity: 'failed' }, MT])).toEqual(['vi>en', 'vi>vi'])
    expect(await directionIds([{ ...VI_ASR, integrity: 'not_verified' }])).toEqual(['vi>vi'])
  })

  it('a language only some mt pack knows is not offered (no pivot through a third language)', async () => {
    const odd = pack({ pack_id: 'mt-x', kind: 'mt', languages: ['fr', 'de'], directions: [{ source_lang: 'fr', target_lang: 'de' }], engine_type: 'ct2_seq2seq' })
    expect(await directionIds([VI_ASR, odd])).toEqual(['vi>vi'])
  })

  it('labels name the languages; subtitles-only says so; duplicates across packs are listed once', async () => {
    const t = build({ packs: () => ok([VI_ASR, { ...VI_ASR, pack_id: 'asr-vi-2' }, MT]) })
    const r = await t.routers.prepare()
    const labels = r.kind === 'ok' ? r.view.directions.map((d) => d.label) : []
    expect(labels).toHaveLength(2)
    expect(labels[0]).toContain(CFG.arrow)
    expect(labels[1]).toContain(CFG.subtitlesOnlyLabel)
    // U-006b A3: the language name keeps its capital, as everywhere else
    expect(labels[1]).toMatch(/: \p{Lu}/u)
    expect(r.kind === 'ok' && r.view.directions[1]?.subtitlesOnly).toBe(true)
    expect(r.kind === 'ok' && r.view.directions[0]?.subtitlesOnly).toBe(false)
  })
})

describe('prepare', () => {
  it('lists the default micro first, then each device with its driver; nothing is selected but the default', async () => {
    const t = build()
    const r = await t.routers.prepare()
    expect(r.kind).toBe('ok')
    if (r.kind !== 'ok') return
    expect(r.view.devices.map((d) => d.label)).toEqual([CFG.defaultDeviceLabel, 'Mic A (Windows WASAPI)', 'Mic B (MME)'])
    expect(new Set(r.view.devices.map((d) => d.id)).size).toBe(3)
    expect(r.view.selectedDeviceId).toBe('')
    expect(r.view.selectedDirectionId).toBe('en>vi')
    expect(r.view.session).toEqual({ running: false, recordsText: false, runningText: null, canStart: true, canStop: false })
  })

  it('the saved micro and direction come back selected; a saved one that no longer exists falls back', async () => {
    const t = build({}, { saved: { sourceLang: 'vi', targetLang: 'en', deviceName: 'Mic B', hostApi: 'MME', measurementMode: false } })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.selectedDirectionId).toBe('vi>en')
    expect(r.kind === 'ok' && r.view.devices.find((d) => d.id === r.view.selectedDeviceId)?.label).toBe('Mic B (MME)')
    const gone = build({}, { saved: { sourceLang: 'fr', targetLang: 'de', deviceName: 'Unplugged', hostApi: null, measurementMode: false } })
    const g = await gone.routers.prepare()
    expect(g.kind === 'ok' && g.view.selectedDeviceId).toBe('')
    expect(g.kind === 'ok' && g.view.selectedDirectionId).toBe('en>vi')
  })

  it('a running session is reported as running, with its direction', async () => {
    const t = build({ state: () => ok({ active: true, current: sessionStarted() }) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.session).toMatchObject({ running: true, canStart: false, canStop: true })
    expect(r.kind === 'ok' && r.view.session.runningText).toContain(CFG.runningText)
    expect(r.kind === 'ok' && r.view.session.runningText).toContain(CFG.arrow)
  })

  it.each([
    ['devices', { devices: () => labelled(500, errorBody('ERR_INTERNAL')) }, 'rejected'],
    ['packs', { packs: () => unreachable }, 'unreachable'],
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

  it('ok: green, a meter fraction and the level text', async () => {
    const t = await prepared(() => body('ok', -30))
    const r = await t.routers.probe({ deviceId: '' })
    expect(r).toMatchObject({ kind: 'ok', view: { severity: 'ok', statusText: CFG.probeTexts.ok.text, levelFraction: 0.5, levelText: '-30,0 dBFS', qualityNote: null } })
    expect(t.calls('/audio/probe')[0]?.body).toEqual({ device_name: null, host_api: null, duration_ms: CFG.probeDurationMs })
  })

  it.each([
    ['digital_silence', -120, 'problem'],
    ['too_quiet', -55, 'warning'],
    ['open_failed', null, 'problem'],
  ] as const)('%s gives advice of severity %s', async (status, rms, severity) => {
    const t = await prepared(() => body(status, rms))
    const r = await t.routers.probe({ deviceId: '' })
    expect(r).toMatchObject({ kind: 'ok', view: { severity, statusText: CFG.probeTexts[status].text } })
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
    expect(r.kind === 'ok' && r.view.qualityNote).toBe(CFG.bluetoothNote)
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
    expect(await t.routers.probe({ deviceId: '' })).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_DEVICE_UNAVAILABLE', message: CFG.errorMessages.ERR_DEVICE_UNAVAILABLE })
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
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(r).toMatchObject({ kind: 'ok', view: { running: true, canStart: false, canStop: true } })
    expect(t.calls('/session/start')[0]?.body).toEqual({
      source: { kind: 'microphone', device_name: null, host_api: null, file_path: null, realtime_factor: 1 },
      direction: { source_lang: 'vi', target_lang: 'en' },
      log_text: false,
    })
    expect(t.savedSelections).toEqual([{ sourceLang: 'vi', targetLang: 'en', deviceName: null, hostApi: null }])
    expect(seen[seen.length - 1]?.running).toBe(true)
  })

  it('subtitles only: the same language on both sides', async () => {
    const t = await startedOnce()
    await t.routers.start({ deviceId: '', directionId: 'vi>vi' })
    expect(t.calls('/session/start')[0]?.body).toMatchObject({ direction: { source_lang: 'vi', target_lang: 'vi' } })
  })

  it('log_text follows the measurement mode of the saved settings and is off otherwise', async () => {
    const on = await startedOnce({ saved: { sourceLang: 'vi', targetLang: 'en', deviceName: null, hostApi: null, measurementMode: true } })
    await on.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(on.calls('/session/start')[0]?.body).toMatchObject({ log_text: true })
  })

  it('a named micro is sent by name and driver', async () => {
    const t = await startedOnce()
    const p = await t.routers.prepare()
    const id = p.kind === 'ok' ? (p.view.devices.find((d) => d.label.startsWith('Mic B'))?.id ?? '') : ''
    await t.routers.start({ deviceId: id, directionId: 'vi>en' })
    expect(t.calls('/session/start')[0]?.body).toMatchObject({ source: { device_name: 'Mic B', host_api: 'MME' } })
  })

  it('503 ERR_NOT_READY: the machine profile is applied and the start is tried once more (plan Q4)', async () => {
    let n = 0
    const t = build({ start: () => (++n === 1 ? labelled(503, errorBody('ERR_NOT_READY')) : ok(sessionStarted())) })
    await t.routers.prepare()
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(r.kind).toBe('ok')
    expect(t.ensureCalls()).toBe(1)
    expect(t.calls('/session/start')).toHaveLength(2)
  })

  it('503 twice: only one retry, then the ERR_NOT_READY sentence', async () => {
    const t = build({ start: () => labelled(503, errorBody('ERR_NOT_READY')) })
    await t.routers.prepare()
    expect(await t.routers.start({ deviceId: '', directionId: 'vi>en' })).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_READY', message: CFG.errorMessages.ERR_NOT_READY })
    expect(t.calls('/session/start')).toHaveLength(1 + CFG.notReadyRetries)
    expect(t.ensureCalls()).toBe(CFG.notReadyRetries)
  })

  it('503 and the profile could not be applied: no second start', async () => {
    const t = build({ start: () => labelled(503, errorBody('ERR_NOT_READY')) }, { ensure: () => Promise.resolve(false) })
    await t.routers.prepare()
    expect((await t.routers.start({ deviceId: '', directionId: 'vi>en' })).kind).toBe('rejected')
    expect(t.calls('/session/start')).toHaveLength(1)
  })

  it('other declared errors are not retried', async () => {
    const t = build({ start: () => labelled(409, errorBody('ERR_CONFLICT')) })
    await t.routers.prepare()
    expect(await t.routers.start({ deviceId: '', directionId: 'vi>en' })).toMatchObject({ kind: 'rejected', code: 'ERR_CONFLICT' })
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
    const r = await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code, message: CFG.errorMessages[code] })
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]?.running).toBe(false)
  })

  it('unreachable and contract violations on start are shown as such and nothing runs', async () => {
    const a = build({ start: () => unreachable })
    await a.routers.prepare()
    expect((await a.routers.start({ deviceId: '', directionId: 'vi>en' })).kind).toBe('unreachable')
    const b = build({ start: () => ok({ nonsense: true }) })
    await b.routers.prepare()
    expect((await b.routers.start({ deviceId: '', directionId: 'vi>en' })).kind).toBe('contract_violation')
  })

  it('Routers reject an empty or malformed direction without calling out; Services reject a direction/device not offered', async () => {
    const t = await startedOnce()
    const before = t.http.calls.length
    expect(await t.routers.start({ deviceId: '', directionId: '' })).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { directionId: 'IN_required' } })
    expect(await t.routers.start({ deviceId: '', directionId: 'vi-en' })).toMatchObject({ kind: 'rejected', fieldErrors: { directionId: 'IN_violates' } })
    expect(await t.routers.start({ deviceId: '', directionId: 'fr>de' })).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { directionId: 'IN_not_in_list' } })
    expect(await t.routers.start({ deviceId: 'ghost', directionId: 'vi>en' })).toMatchObject({ kind: 'rejected', fieldErrors: { deviceId: 'IN_not_in_list' } })
    expect(t.http.calls.length).toBe(before)
    expect(t.savedSelections).toEqual([])
  })

  it('stop sends the running session id, reports no count (U-006c S8), and the session is no longer running', async () => {
    const t = await startedOnce()
    await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    const r = await t.routers.stop()
    expect(t.calls('/session/stop')[0]?.body).toEqual({ session_id: SESSION_ID })
    expect(r).toEqual({ kind: 'ok', view: { text: CFG.stopTexts.user_stop } })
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
    await t.routers.start({ deviceId: '', directionId: 'vi>en' })
    expect(await t.routers.stop()).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_FOUND', message: CFG.errorMessages.ERR_NOT_FOUND })
    const seen: SessionView[] = []
    t.routers.subscribeSession((v) => seen.push(v))
    expect(seen[0]?.running).toBe(false)
  })

  it('stop unreachable keeps the session shown as running (it may still be)', async () => {
    const t = build({ stop: () => unreachable })
    await t.routers.prepare()
    await t.routers.start({ deviceId: '', directionId: 'vi>en' })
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
    await t.routers.start({ deviceId: '', directionId: 'vi>en' })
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

  it('every one of the 12 notice codes has an effect in Configs', () => {
    expect(Object.keys(CFG.noticeEffects)).toHaveLength(12)
    for (const effect of Object.values(CFG.noticeEffects)) expect(['running', 'ended', 'none']).toContain(effect)
  })
})

describe('Configs', () => {
  it('every error code declared by the endpoints has a sentence (walked from the label tables)', () => {
    const codes = new Set<string>()
    for (const ep of Object.values(CFG.endpoints)) for (const label of Object.values(ep.labels)) if (label !== 'ok') codes.add(label)
    expect(codes.size).toBeGreaterThanOrEqual(8)
    for (const code of codes) expect(CFG.errorMessages[code], code).toBeTruthy()
  })

  it('every probe status has guidance', () => {
    for (const status of ['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const) expect(CFG.probeTexts[status].text.length).toBeGreaterThan(10)
  })

  it('the probe duration is within the contract range and the microphone factor is 1.0', () => {
    expect(CFG.probeDurationMs).toBeGreaterThanOrEqual(1000)
    expect(CFG.probeDurationMs).toBeLessThanOrEqual(2000)
    expect(CFG.microphoneRealtimeFactor).toBe(1)
  })
})
