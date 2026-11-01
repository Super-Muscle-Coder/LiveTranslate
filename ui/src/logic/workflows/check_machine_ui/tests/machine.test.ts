import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createCheckMachineUiAdapters } from '../adapters'
import { CHECK_MACHINE_UI_CONFIGS as CFG } from '../configs'
import { createCheckMachineUiRouters } from '../routers'
import { createCheckMachineUiServices } from '../services'
import type { MachineView } from '../entities'
import { sentenceForError } from '../../../shared/results'
import { FakeHttp, MESSAGES, errorBody, labelled, ok, unreachable } from '../../../shared/tests/fakes'
import type { HttpCall } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const profile = (over: Record<string, unknown> = {}) => ({
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: { asr_rtf: 0.6, finalize_ms: 1331, translate_ms: 400 },
  advice: ['use_light_mode'],
  calibrated_wall_ms: 1_700_000_000_000,
  pack_fingerprint: 'abc',
  ...over,
})

function build(handler: (call: HttpCall) => Transport | Promise<Transport>) {
  const http = new FakeHttp(handler)
  const adapters = createCheckMachineUiAdapters({ http }, CFG)
  const services = createCheckMachineUiServices(adapters, CFG, MESSAGES)
  const routers = createCheckMachineUiRouters(services, CFG.tierChoiceIds)
  const views: MachineView[] = []
  routers.subscribeState((v) => views.push(v))
  return { http, adapters, routers, views, last: () => views[views.length - 1] as MachineView }
}

describe('Adapters', () => {
  it('GET profile: 200 ok (extra field dropped), 404 and 401/500 declared errors, unreachable, undeclared label', async () => {
    const a = (t: Transport) => build(() => t).adapters
    expect(await a(ok({ ...profile(), extra: 1 })).getProfile()).toEqual({ kind: 'ok', label: 200, data: profile() })
    expect((await a(labelled(404, errorBody('ERR_NOT_FOUND'))).getProfile()).kind).toBe('declared_error')
    expect((await a(labelled(500, errorBody('ERR_INTERNAL'))).getProfile()).kind).toBe('declared_error')
    expect((await a(unreachable).getProfile()).kind).toBe('unreachable')
    expect((await a(labelled(409, errorBody('ERR_CONFLICT'))).getProfile()).kind).toBe('contract_violation')
    expect((await a(labelled(404, errorBody('ERR_CONFLICT'))).getProfile()).kind).toBe('contract_violation')
  })

  it.each([
    ['tier outside the list', (p: Record<string, unknown>) => (p.tier = 'great')],
    ['tier_source outside the list', (p: Record<string, unknown>) => (p.tier_source = 'guess')],
    ['advice code outside the list', (p: Record<string, unknown>) => (p.advice = ['buy_a_new_pc'])],
    ['advice not a list', (p: Record<string, unknown>) => (p.advice = 'use_light_mode')],
    ['missing tuning field', (p: Record<string, unknown>) => delete (p.tuning as Record<string, unknown>).mt_threads],
    ['unsafe integer', (p: Record<string, unknown>) => (p.calibrated_wall_ms = 2 ** 60)],
    ['fraction where an integer is promised', (p: Record<string, unknown>) => ((p.measurements as Record<string, unknown>).finalize_ms = 1.5)],
    ['measurements wrong type', (p: Record<string, unknown>) => (p.measurements = 'none')],
    ['missing pack_fingerprint', (p: Record<string, unknown>) => delete p.pack_fingerprint],
  ])('profile body with %s -> contract_violation', async (_n, mutate) => {
    const body = profile() as Record<string, unknown>
    mutate(body)
    expect((await build(() => ok(body)).adapters.runAssessment({ force_recalibration: false })).kind).toBe('contract_violation')
  })

  it('measurements may be null', async () => {
    const r = await build(() => ok(profile({ measurements: null }))).adapters.getProfile()
    expect(r.kind === 'ok' && r.data.measurements).toBeNull()
  })

  it('POST assess sends exactly the contract field with the long timeout; 400/404/409 are declared errors', async () => {
    const t = build(() => ok(profile()))
    await t.adapters.runAssessment({ force_recalibration: false })
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/machine/assess', body: { force_recalibration: false }, timeoutMs: 180000 })
    expect(Object.keys(t.http.calls[0]?.body as object)).toEqual(['force_recalibration'])
    for (const [label, code] of [[400, 'ERR_VALIDATION'], [404, 'ERR_PACK_MISSING'], [409, 'ERR_CONFLICT']] as const) {
      const r = await build(() => labelled(label, errorBody(code))).adapters.runAssessment({ force_recalibration: false })
      expect(r).toMatchObject({ kind: 'declared_error', error: { code } })
    }
    expect((await build(() => labelled(503, errorBody('ERR_NOT_READY'))).adapters.runAssessment({ force_recalibration: false })).kind).toBe(
      'contract_violation',
    )
  })
})

describe('Services: the start-up path (plan U-002 Q4)', () => {
  it('no profile yet (404) -> shows the "measuring 20-60 s" text, then assesses once and ends ready', async () => {
    const t = build((c) => (c.path === '/machine/profile' ? labelled(404, errorBody('ERR_NOT_FOUND')) : ok(profile())))
    const r = await t.routers.ensureProfile()
    expect(t.http.calls.map((c) => `${c.method} ${c.path}`)).toEqual(['GET /machine/profile', 'POST /machine/assess'])
    expect(t.views.map((v) => v.progressText).filter((x) => x !== null)).toContain(CFG.measuringText)
    expect(r).toMatchObject({ kind: 'ok', view: { status: 'ready', tierText: CFG.tierTexts.minimum, severity: 'caution', progressText: null } })
    expect(t.last().adviceTexts).toEqual([CFG.adviceTexts.use_light_mode])
    expect(t.last().sourceText).toBe(CFG.tierSourceTexts.calibration)
  })

  it('a saved profile (200) -> only the short checking text; assess is still called to apply it', async () => {
    const t = build(() => ok(profile({ tier: 'recommended', tier_source: 'manual', advice: [] })))
    await t.routers.ensureProfile()
    expect(t.http.calls.map((c) => c.path)).toEqual(['/machine/profile', '/machine/assess'])
    expect(t.views.map((v) => v.progressText)).not.toContain(CFG.measuringText)
    expect(t.last()).toMatchObject({ status: 'ready', severity: 'ok', sourceText: CFG.tierSourceTexts.manual, adviceTexts: [] })
  })

  it('once ready the result is cached: a second ensureProfile makes no call; reassess does', async () => {
    const t = build(() => ok(profile()))
    await t.routers.ensureProfile()
    const calls = t.http.calls.length
    await t.routers.ensureProfile()
    expect(t.http.calls).toHaveLength(calls)
    await t.routers.reassess()
    expect(t.http.calls.length).toBeGreaterThan(calls)
  })

  it('two calls at the same time share one assessment', async () => {
    const t = build(() => ok(profile()))
    const [a, b] = await Promise.all([t.routers.ensureProfile(), t.routers.ensureProfile()])
    expect(t.http.calls.filter((c) => c.path === '/machine/assess')).toHaveLength(1)
    expect(a).toEqual(b)
  })

  it('tiers map to severities; the below_minimum tier is a problem', async () => {
    const t = build(() => ok(profile({ tier: 'below_minimum', advice: ['machine_unsupported'] })))
    await t.routers.ensureProfile()
    expect(t.last()).toMatchObject({ severity: 'problem', tierText: CFG.tierTexts.below_minimum })
  })

  it('ERR_PACK_MISSING (404) from assess -> rejected with the "no pack or calibration clip" sentence, state failed', async () => {
    const t = build((c) => (c.path === '/machine/profile' ? labelled(404, errorBody('ERR_NOT_FOUND')) : labelled(404, errorBody('ERR_PACK_MISSING'))))
    const r = await t.routers.ensureProfile()
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_PACK_MISSING', message: CFG.errorMessages.ERR_PACK_MISSING })
    expect(t.last()).toMatchObject({ status: 'failed', failureText: CFG.errorMessages.ERR_PACK_MISSING })
  })

  // U-006b A1: the sentence says WHICH measurement clip is missing, when the engine names it in `details`
  describe('a missing measurement clip is named (A1)', () => {
    const missing = (details: string | null) =>
      build((c) => (c.path === '/machine/profile' ? labelled(404, errorBody('ERR_NOT_FOUND')) : labelled(404, { ...errorBody('ERR_PACK_MISSING'), details })))

    it.each([
      ['cal_vi.wav', 'Thiếu đoạn mẫu đo máy (cal_vi.wav).'],
      ['C:\\Program Files\\engine\\cal_en.wav', 'Thiếu đoạn mẫu đo máy (cal_en.wav).'],
      ['/opt/lt/calibration/cal_vi.wav', 'Thiếu đoạn mẫu đo máy (cal_vi.wav).'],
    ])('details %s -> %s (the folder is never shown)', async (details, sentence) => {
      const t = missing(details)
      const r = await t.routers.ensureProfile()
      expect(r).toMatchObject({ kind: 'rejected', code: 'ERR_PACK_MISSING', message: sentence })
      expect(t.last()).toMatchObject({ status: 'failed', failureText: sentence })
      expect(JSON.stringify(t.views)).not.toMatch(/Program Files|opt/)
    })

    it.each([null, '', 'calibration clip is missing for this language', 'a b'])('details %j that is not a plain file name keeps the general sentence', async (details) => {
      const r = await missing(details).routers.ensureProfile()
      expect(r).toMatchObject({ kind: 'rejected', message: CFG.errorMessages.ERR_PACK_MISSING })
    })

    it('other codes are not touched by it', async () => {
      const t = build((c) => (c.path === '/machine/profile' ? ok(profile()) : labelled(409, { ...errorBody('ERR_CONFLICT'), details: 'cal_vi.wav' })))
      expect(await t.routers.ensureProfile()).toMatchObject({ message: CFG.errorMessages.ERR_CONFLICT })
    })
  })

  it('409 from assess -> rejected with the "try again after the session stops" sentence', async () => {
    const t = build((c) => (c.path === '/machine/profile' ? ok(profile()) : labelled(409, errorBody('ERR_CONFLICT'))))
    expect(await t.routers.ensureProfile()).toMatchObject({ kind: 'rejected', code: 'ERR_CONFLICT', message: CFG.errorMessages.ERR_CONFLICT })
  })

  it('a failed attempt can be retried', async () => {
    let first = true
    const t = build(() => {
      if (first) {
        first = false
        return unreachable
      }
      return ok(profile())
    })
    expect((await t.routers.ensureProfile()).kind).toBe('unreachable')
    expect(t.last().status).toBe('failed')
    expect((await t.routers.ensureProfile()).kind).toBe('ok')
    expect(t.last().status).toBe('ready')
  })

  it('unreachable on the profile read stops the chain: assess is not called', async () => {
    const t = build(() => unreachable)
    expect(await t.routers.ensureProfile()).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(t.http.calls).toHaveLength(1)
  })

  it('a contract-violating profile or assessment is a contract_violation, never ready', async () => {
    const a = build(() => ok({ nonsense: true }))
    expect((await a.routers.ensureProfile()).kind).toBe('contract_violation')
    expect(a.last().status).toBe('failed')
    const b = build((c) => (c.path === '/machine/profile' ? ok(profile()) : ok({ nonsense: true })))
    expect((await b.routers.ensureProfile()).kind).toBe('contract_violation')
    expect(b.last().status).not.toBe('ready')
  })

  it('an unexpected error on the profile read (500) is rejected, not treated as "no profile"', async () => {
    const t = build(() => labelled(500, errorBody('ERR_INTERNAL')))
    expect(await t.routers.ensureProfile()).toMatchObject({ kind: 'rejected', code: 'ERR_INTERNAL' })
    expect(t.http.calls).toHaveLength(1)
  })

  it('every error code, tier and advice code has a sentence in Configs (walked, not listed by hand)', () => {
    const codes = new Set<string>()
    for (const ep of Object.values(CFG.endpoints)) for (const label of Object.values(ep.labels)) if (label !== 'ok') codes.add(label)
    // a code with no sentence of its own here falls back to the layer's common table, never to the contract-violation text
    for (const code of codes) expect(sentenceForError(code, CFG.errorMessages, MESSAGES), code).not.toBe(MESSAGES.contractViolation)
    for (const tier of ['below_minimum', 'minimum', 'recommended'] as const) {
      expect(CFG.tierTexts[tier]).toBeTruthy()
      expect(CFG.tierSeverities[tier]).toBeTruthy()
    }
    for (const advice of ['add_second_ram_stick', 'use_light_mode', 'machine_unsupported', 'plug_in_power'] as const) {
      expect(CFG.adviceTexts[advice], advice).toBeTruthy()
    }
  })
})
