// Plan U-004 H2 and M1-M8: the machine page's workflow functions, through Routers, with a fake engine.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createCheckMachineUiAdapters } from '../adapters'
import { CHECK_MACHINE_UI_CONFIGS as CFG } from '../configs'
import { createCheckMachineUiRouters } from '../routers'
import { createCheckMachineUiServices } from '../services'
import type { MachineView } from '../entities'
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

const hardware = (over: Record<string, unknown> = {}) => ({
  os_name: 'Windows 11',
  os_build: '26100',
  cpu_name: 'Intel(R) Core(TM) i5',
  cpu_physical_cores: 4,
  cpu_logical_threads: 8,
  cpu_has_avx2: true,
  ram_total_mb: 8192,
  ram_stick_count: 1,
  ram_channel_mode: 'single',
  disk_free_mb: 102400,
  webview2_version: null,
  power_source: 'battery',
  ...over,
})

type Route = (call: HttpCall) => Transport | Promise<Transport>
function machine(over: { hardware?: Route; profile?: Route; assess?: Route; tier?: Route } = {}) {
  const http = new FakeHttp((c) => {
    switch (`${c.method} ${c.path}`) {
      case 'GET /machine/hardware':
        return over.hardware?.(c) ?? ok(hardware())
      case 'GET /machine/profile':
        return over.profile?.(c) ?? ok(profile())
      case 'POST /machine/assess':
        return over.assess?.(c) ?? ok(profile())
      case 'PUT /machine/tier':
        return over.tier?.(c) ?? ok(profile({ tier_source: 'manual' }))
      default:
        return labelled(404, errorBody('ERR_NOT_FOUND'))
    }
  })
  const adapters = createCheckMachineUiAdapters({ http }, CFG)
  const routers = createCheckMachineUiRouters(createCheckMachineUiServices(adapters, CFG, MESSAGES), CFG.tierChoiceIds)
  const views: MachineView[] = []
  routers.subscribeState((v) => views.push(v))
  return { http, routers, views, last: () => views[views.length - 1] as MachineView }
}
type Machine = ReturnType<typeof machine>

const assessBodies = (t: Machine) => t.http.calls.filter((c) => c.path === '/machine/assess').map((c) => c.body)
const detailOf = async (t: Machine) => {
  const r = await t.routers.loadDetails()
  if (r.kind !== 'ok') throw new Error('loadDetails did not succeed')
  return r.view
}

describe('H2: the assessment sentences', () => {
  it('422 says the calibration clip cannot be used, 404 that a pack or clip is missing; the details travel along', async () => {
    const t = machine({
      assess: () => labelled(422, { code: 'ERR_PACK_INVALID', message: 'm', details: 'cal_vi.wav: only 3 s' }),
    })
    const r = await t.routers.ensureProfile()
    expect(r).toMatchObject({
      kind: 'rejected',
      code: 'ERR_PACK_INVALID',
      message: 'Đoạn mẫu dùng để đo máy không dùng được.',
      details: 'cal_vi.wav: only 3 s',
    })
    const m = machine({ assess: () => labelled(404, errorBody('ERR_PACK_MISSING')) })
    expect(await m.routers.ensureProfile()).toMatchObject({ message: 'Thiếu gói ngôn ngữ hoặc đoạn mẫu dùng để đo máy.' })
  })

  it('the 422 sentence is not the internal-error sentence, and the details are not parsed to pick a sentence', async () => {
    const t = machine({ assess: () => labelled(422, { code: 'ERR_PACK_INVALID', message: 'm', details: 'ERR_INTERNAL' }) })
    const r = await t.routers.ensureProfile()
    expect(r.kind === 'rejected' && r.message).not.toBe(MESSAGES.errors.ERR_INTERNAL)
    expect(r.kind === 'rejected' && r.message).toBe(CFG.errorMessages.ERR_PACK_INVALID)
  })
})

describe('M1: opening the page', () => {
  it('reads hardware and profile and never measures', async () => {
    const t = machine()
    const view = await detailOf(t)
    expect(t.http.calls.map((c) => `${c.method} ${c.path}`).sort()).toEqual(['GET /machine/hardware', 'GET /machine/profile'])
    expect(view.profile).not.toBeNull()
    expect(assessBodies(t)).toEqual([])
  })

  it('404 on the profile -> "Chưa đo máy" with the hardware still shown', async () => {
    const t = machine({ profile: () => labelled(404, errorBody('ERR_NOT_FOUND')) })
    const view = await detailOf(t)
    expect(view).toMatchObject({ profile: null, noProfileText: 'Chưa đo máy' })
    expect(view.hardware.length).toBeGreaterThan(0)
  })

  it('an unreachable engine or a broken answer is an unreachable / contract_violation result', async () => {
    expect((await machine({ hardware: () => unreachable }).routers.loadDetails()).kind).toBe('unreachable')
    expect((await machine({ hardware: () => ok(hardware({ power_source: 'solar' })) }).routers.loadDetails()).kind).toBe('contract_violation')
    expect((await machine({ profile: () => ok(profile({ tier: 'great' })) }).routers.loadDetails()).kind).toBe('contract_violation')
  })

  it('a timeout is told apart from a lost connection', async () => {
    const r = await machine({ hardware: () => ({ kind: 'unreachable', reason: 'AbortError' }) }).routers.loadDetails()
    expect(r).toEqual({ kind: 'unreachable', message: MESSAGES.timedOut })
  })
})

describe('M2/M3/M5: tier, numbers and advice', () => {
  it('names the three tiers; below_minimum says the machine may not keep up', async () => {
    for (const [tier, text] of [
      ['below_minimum', 'Dưới mức tối thiểu: máy có thể không theo kịp lời nói'],
      ['minimum', 'Mức tối thiểu'],
      ['recommended', 'Mức khuyến nghị'],
    ] as const) {
      const view = await detailOf(machine({ profile: () => ok(profile({ tier })) }))
      expect(view.profile?.tierText).toBe(text)
    }
  })

  it('a measured tier says when it was measured; a manual one says it was chosen by hand', async () => {
    const measured = await detailOf(machine())
    const at = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(1_700_000_000_000)
    expect(measured.profile).toMatchObject({ sourceText: `Theo lần đo lúc ${at}`, tierChoiceId: 'auto' })
    const manual = await detailOf(machine({ profile: () => ok(profile({ tier_source: 'manual', tier: 'minimum' })) }))
    expect(manual.profile).toMatchObject({ sourceText: 'Chọn bằng tay', tierChoiceId: 'minimum' })
  })

  it('shows the three numbers with a sentence each and no threshold or verdict', async () => {
    const view = await detailOf(machine())
    const rows = view.profile?.measurements ?? []
    expect(rows.map((r) => r.label)).toEqual(['Thời gian chốt câu', 'Thời gian dịch một câu', 'Hệ số nhận dạng'])
    expect(rows.map((r) => r.value)).toEqual([`${new Intl.NumberFormat('vi-VN').format(1331)} ms`, '400 ms', '0,60'])
    for (const row of rows) expect(row.explanation.length).toBeGreaterThan(20)
    const everything = JSON.stringify(view).toLowerCase()
    for (const word of ['đạt', 'ngưỡng', 'threshold', 'pass', 'fail']) expect(everything).not.toContain(word)
  })

  it('measurements null -> "Chưa có số đo"', async () => {
    const view = await detailOf(machine({ profile: () => ok(profile({ tier_source: 'manual', measurements: null })) }))
    expect(view.profile).toMatchObject({ measurements: null, noMeasurementsText: 'Chưa có số đo' })
  })

  it('the four advice codes become different sentences; the RAM one says what to do', async () => {
    const view = await detailOf(
      machine({ profile: () => ok(profile({ advice: ['add_second_ram_stick', 'use_light_mode', 'machine_unsupported', 'plug_in_power'] })) }),
    )
    expect(view.profile?.adviceTexts).toHaveLength(4)
    expect(view.profile?.adviceTexts[0]).toBe(
      'Máy đang dùng một thanh RAM. Lắp thêm một thanh cùng loại để RAM chạy kênh đôi sẽ dịch nhanh hơn.',
    )
    expect(new Set(view.profile?.adviceTexts).size).toBe(4)
  })
})

describe('M4: the hardware table', () => {
  it('has a row with a unit for every field; a stick count that is null reads "không đọc được"; no WebView2 reads as not needed', async () => {
    const view = await detailOf(machine({ hardware: () => ok(hardware({ ram_stick_count: null })) }))
    const rows = Object.fromEntries(view.hardware.map((r) => [r.label, r.value]))
    expect(Object.keys(rows)).toHaveLength(11)
    expect(rows['Số thanh RAM']).toBe('không đọc được')
    expect(rows['WebView2']).toBe('không có (chế độ web không cần)')
    expect(rows['RAM']).toBe(`${new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 1 }).format(8)} GB`)
    expect(rows['Ổ đĩa còn trống']).toMatch(/GB$/)
    expect(rows['Nguồn điện']).toBe('Đang dùng pin')
    expect(rows['Hỗ trợ AVX2']).toBe('Có')
    expect(rows['Hệ điều hành']).toBe('Windows 11 (bản dựng 26100)')
  })

  it('shows a WebView2 version when there is one', async () => {
    const view = await detailOf(machine({ hardware: () => ok(hardware({ webview2_version: '130.0.1' })) }))
    expect(view.hardware.find((r) => r.label === 'WebView2')?.value).toBe('130.0.1')
  })
})

describe('M6: measuring again', () => {
  it('"Đo lại máy" sends force_recalibration true; the start-up path still sends false', async () => {
    const t = machine()
    await t.routers.remeasure()
    expect(assessBodies(t)).toEqual([{ force_recalibration: true }])
    const u = machine()
    await u.routers.ensureProfile()
    expect(assessBodies(u)).toEqual([{ force_recalibration: false }])
  })

  it('shows the measuring text while it runs and the new tier at the end (M8: the set-up page view follows)', async () => {
    const t = machine({ assess: () => ok(profile({ tier: 'recommended' })) })
    await t.routers.ensureProfile()
    await t.routers.remeasure()
    expect(t.views.some((v) => v.status === 'checking' && v.progressText === CFG.measuringText)).toBe(true)
    expect(t.last()).toMatchObject({ status: 'ready', tierText: CFG.tierTexts.recommended })
  })

  it.each([
    [409, 'ERR_CONFLICT', 'Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại.'],
    [404, 'ERR_PACK_MISSING', 'Thiếu gói ngôn ngữ hoặc đoạn mẫu dùng để đo máy.'],
    [422, 'ERR_PACK_INVALID', 'Đoạn mẫu dùng để đo máy không dùng được.'],
  ])('%i from the forced assessment gives its own sentence and leaves the previous profile as it was', async (label, code, sentence) => {
    let forced = false
    const t = machine({
      assess: (c) => {
        const wants = (c.body as { force_recalibration: boolean }).force_recalibration
        if (wants) forced = true
        return wants ? labelled(label, errorBody(code)) : ok(profile())
      },
    })
    await t.routers.ensureProfile()
    const before = t.last()
    const r = await t.routers.remeasure()
    expect(forced).toBe(true)
    expect(r).toMatchObject({ kind: 'rejected', code, message: sentence })
    expect(t.last()).toEqual(before)
  })

  it('unreachable (the wait ran out) says it waited too long', async () => {
    const t = machine({ assess: () => ({ kind: 'unreachable', reason: 'AbortError' }) })
    expect(await t.routers.remeasure()).toEqual({ kind: 'unreachable', message: MESSAGES.timedOut })
  })

  it('waits at most 180 s', () => {
    expect(CFG.endpoints.runAssessment.timeoutMs).toBe(180000)
  })

  it('a second measurement while one runs is refused locally and does not reach the network', async () => {
    let release: (t: Transport) => void = () => undefined
    const gate = new Promise<Transport>((resolve) => (release = resolve))
    const t = machine({ assess: () => gate })
    const first = t.routers.remeasure()
    const second = await t.routers.remeasure()
    expect(second).toMatchObject({ kind: 'rejected', code: 'ERR_CONFLICT' })
    release(ok(profile()))
    await first
    expect(assessBodies(t)).toHaveLength(1)
  })
})

describe('M7: choosing a tier by hand', () => {
  it('"auto" sends tier null, a tier sends its name; both send exactly one field', async () => {
    const t = machine()
    await t.routers.chooseTier({ choiceId: 'auto' })
    await t.routers.chooseTier({ choiceId: 'minimum' })
    expect(t.http.calls.filter((c) => c.path === '/machine/tier').map((c) => c.body)).toEqual([{ tier: null }, { tier: 'minimum' }])
  })

  it('offers "Tự động (theo lần đo)" and the three tiers; the answer updates the set-up page view', async () => {
    const t = machine({ tier: () => ok(profile({ tier_source: 'manual', tier: 'below_minimum' })) })
    const r = await t.routers.chooseTier({ choiceId: 'below_minimum' })
    expect(r.kind === 'ok' && r.view.tierChoices.map((c) => c.label)).toEqual([
      'Tự động (theo lần đo)',
      'Dưới mức tối thiểu',
      'Mức tối thiểu',
      'Mức khuyến nghị',
    ])
    expect(r.kind === 'ok' && r.view.appliesLaterText).toBe('Áp dụng từ phiên dịch sau')
    expect(t.last()).toMatchObject({ status: 'ready', tierText: CFG.tierTexts.below_minimum })
  })

  it('a choice outside the list is refused before any call', async () => {
    const t = machine()
    const r = await t.routers.chooseTier({ choiceId: 'ultra' })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { choiceId: MESSAGES.input.not_in_list } })
    expect(t.http.calls).toHaveLength(0)
  })

  it('409 gives the "stop the session first" sentence; a broken answer is a contract violation', async () => {
    const t = machine({ tier: () => labelled(409, errorBody('ERR_CONFLICT')) })
    expect(await t.routers.chooseTier({ choiceId: 'minimum' })).toMatchObject({ kind: 'rejected', message: CFG.errorMessages.ERR_CONFLICT })
    const u = machine({ tier: () => ok({ tier: 'minimum' }) })
    expect((await u.routers.chooseTier({ choiceId: 'minimum' })).kind).toBe('contract_violation')
  })
})
