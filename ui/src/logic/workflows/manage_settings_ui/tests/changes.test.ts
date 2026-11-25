// U-003: changing one setting at a time (plan P6-P9).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createManageSettingsUiAdapters } from '../adapters'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'
import { createManageSettingsUiRouters } from '../routers'
import { createManageSettingsUiServices } from '../services'
import { FakeHttp, MESSAGES, errorBody, fakeVisibility, labelled, ok, unreachable, userSettings, sentenceOf } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import type { HttpCall } from '../../../shared/tests/fakes'
import type { SettingsView } from '../entities'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const THIRTEEN = [
  'ui_language',
  'direction',
  'session_mode',
  'conversation_languages',
  'read_language',
  'input_device_name',
  'input_host_api',
  'subtitle_font_scale',
  'subtitle_theme',
  'ui_theme',
  'show_source_line',
  'measurement_mode',
  'glossary_enabled',
]

// The engine keeps what it was last given: GET answers the stored settings, PUT stores and echoes the body.
function engine(start: Record<string, unknown> = {}, refuse: (body: Record<string, unknown>) => boolean = () => false) {
  let stored = userSettings(start) as Record<string, unknown>
  const answer = (c: HttpCall): Transport => {
    if (c.method === 'GET') return ok(stored)
    const body = c.body as Record<string, unknown>
    if (refuse(body)) return labelled(400, errorBody('ERR_VALIDATION'))
    stored = body
    return ok(stored)
  }
  const http = new FakeHttp(answer)
  const visible = fakeVisibility()
  const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: visible.visibility }, CFG), CFG, MESSAGES)
  const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
  return { http, routers, showTab: visible.show, stored: () => stored, puts: () => http.calls.filter((c) => c.method === 'PUT') }
}

describe('PUT /settings always carries the thirteen fields (plan P6)', () => {
  const operations: Array<[string, (e: ReturnType<typeof engine>) => Promise<unknown>]> = [
    ['font scale', (e) => e.routers.setFontScale('larger')],
    ['theme', (e) => e.routers.setTheme('dark')],
    ['source line', (e) => e.routers.setShowSourceLine(false)],
    ['measurement mode', (e) => e.routers.setMeasurementMode(true)],
    ['session choice', (e) => e.routers.saveSelection({ sourceLang: 'en', targetLang: 'vi', sessionMode: 'one_way' as const, conversationLanguages: [], deviceName: 'M', hostApi: 'MME' })],
  ]

  it.each(operations)('%s: exactly the thirteen contract fields, no more, no fewer', async (_n, run) => {
    const e = engine()
    await run(e)
    expect(Object.keys(e.puts()[0]?.body as object).sort()).toEqual([...THIRTEEN].sort())
  })

  it.each(operations)('%s: every field the user did not touch is written back as it was read', async (_n, run) => {
    const start = {
      ui_language: 'vi',
      direction: { source_lang: 'en', target_lang: 'vi' },
      session_mode: 'conversation',
      conversation_languages: ['vi', 'en'],
      read_language: 'en',
      input_device_name: 'USB',
      input_host_api: 'WASAPI',
      subtitle_font_scale: 1.5,
      subtitle_theme: 'light',
      ui_theme: 'light',
      show_source_line: false,
      measurement_mode: true,
      glossary_enabled: false,
    }
    const e = engine(start)
    await run(e)
    const sent = e.puts()[0]?.body as Record<string, unknown>
    const touched: Record<string, string[]> = {
      'font scale': ['subtitle_font_scale'],
      theme: ['ui_theme'],
      'source line': ['show_source_line'],
      'measurement mode': ['measurement_mode'],
      'session choice': ['direction', 'session_mode', 'conversation_languages', 'input_device_name', 'input_host_api'],
    }
    for (const key of THIRTEEN) if (!(touched[_n] ?? []).includes(key)) expect(sent[key], key).toEqual((start as Record<string, unknown>)[key])
  })

  // U-019 B: subtitle_theme is gone from the screens but the engine keeps it; PUT must hand back what GET gave, whatever the user changes.
  it.each(operations)('%s: subtitle_theme is sent back exactly as it was read, even a value the screens never offer any more', async (_n, run) => {
    for (const stored of ['light', 'dark', 'system']) {
      const e = engine({ subtitle_theme: stored, ui_theme: 'system' })
      await run(e)
      expect((e.puts()[0]?.body as Record<string, unknown>).subtitle_theme, stored).toBe(stored)
    }
  })

  it('setTheme writes ui_theme and nothing else', async () => {
    const e = engine({ subtitle_theme: 'light', ui_theme: 'light' })
    const r = await e.routers.setTheme('dark')
    expect(r.kind === 'ok' && r.view.theme).toBe('dark')
    expect((e.puts()[0]?.body as Record<string, unknown>).ui_theme).toBe('dark')
    expect((e.stored() as Record<string, unknown>).subtitle_theme).toBe('light')
  })

  it('glossary_enabled is never changed by any operation', async () => {
    for (const initial of [true, false]) {
      for (const [, run] of operations) {
        const e = engine({ glossary_enabled: initial })
        await run(e)
        expect((e.puts()[0]?.body as Record<string, unknown>).glossary_enabled).toBe(initial)
      }
    }
  })

  it('the four values the page does not show (language, direction, micro) survive a font change', async () => {
    const e = engine({ ui_language: 'vi', direction: { source_lang: 'en', target_lang: 'vi' }, input_device_name: 'Mic', input_host_api: 'MME' })
    await e.routers.setFontScale('larger')
    expect(e.stored()).toMatchObject({ ui_language: 'vi', direction: { source_lang: 'en', target_lang: 'vi' }, input_device_name: 'Mic', input_host_api: 'MME' })
  })

  it('a failed read writes nothing', async () => {
    const http = new FakeHttp(() => unreachable)
    const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: fakeVisibility().visibility }, CFG), CFG, MESSAGES)
    const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
    expect(await routers.setTheme('dark')).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(http.calls.map((c) => c.method)).toEqual(['GET'])
  })
})

describe('font size buttons (plan P7)', () => {
  it('"larger" three times from 1.0 reaches 1.33; "smaller" goes back down; "default" sends 1.0', async () => {
    const e = engine({ subtitle_font_scale: 1 })
    for (let i = 0; i < 3; i += 1) await e.routers.setFontScale('larger')
    expect(e.puts().map((c) => (c.body as { subtitle_font_scale: number }).subtitle_font_scale)).toEqual([1.1, 1.21, 1.33])
    await e.routers.setFontScale('smaller')
    expect((e.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1.21)
    const r = await e.routers.setFontScale('default')
    expect((e.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1)
    expect(r.kind === 'ok' && r.view.fontScaleText).toBe('100%')
  })

  it('H3: the buttons stop at the contract range: 3.0 is the biggest and 0.5 the smallest, and the button is off there', async () => {
    const big = engine({ subtitle_font_scale: 2.9 })
    const r = await big.routers.setFontScale('larger')
    expect((big.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(3)
    expect(r.kind === 'ok' && [r.view.canLarger, r.view.canSmaller]).toEqual([false, true])
    const small = engine({ subtitle_font_scale: 0.55 })
    const s = await small.routers.setFontScale('smaller')
    expect((small.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(0.5)
    expect(s.kind === 'ok' && [s.view.canLarger, s.view.canSmaller]).toEqual([true, false])
  })

  it('H3: a stored scale far outside the range is pulled back into it by the next step, never sent as it was', async () => {
    const huge = engine({ subtitle_font_scale: 50 })
    await huge.routers.setFontScale('larger')
    expect((huge.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(3)
    const tiny = engine({ subtitle_font_scale: 0.05 })
    await tiny.routers.setFontScale('smaller')
    expect((tiny.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(0.5)
  })

  it('H3: in the middle of the range both buttons are on', async () => {
    const e = engine({ subtitle_font_scale: 1.5 })
    const r = await e.routers.load()
    expect(r.kind === 'ok' && [r.view.canLarger, r.view.canSmaller]).toEqual([true, true])
  })

  it('a scale that cannot be a scale (0, negative) is stepped from the fallback', async () => {
    const e = engine({ subtitle_font_scale: -3 })
    await e.routers.setFontScale('larger')
    expect((e.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1.1)
  })

  it('the engine refuses (400): the old value stays, nothing changes on screen, and the sentence says which setting', async () => {
    const e = engine({ subtitle_font_scale: 1.5 }, (b) => (b.subtitle_font_scale as number) > 1.6)
    const heard: SettingsView[] = []
    e.routers.subscribe((v) => heard.push(v))
    await e.routers.load()
    const before = heard.length
    const r = await e.routers.setFontScale('larger')
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_VALIDATION', message: sentenceOf(CFG.operationValidationMessages.fontScale) })
    expect(heard).toHaveLength(before) // nobody was told of a change
    expect(heard[heard.length - 1]?.fontScale).toBe(1.5)
    expect((e.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1.5)
  })

  it('an unknown action is refused by Routers before any call', async () => {
    const e = engine()
    expect(await e.routers.setFontScale('huge')).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { action: 'IN_not_in_list' } })
    expect(e.http.calls).toHaveLength(0)
  })

  it('the interface source holds no copy of the engine range (0.5 .. 3.0 or the old 4)', () => {
    expect(JSON.stringify(CFG.fontScale)).not.toMatch(/"min"|"max"/)
  })
})

describe('theme, source line, measurement mode', () => {
  it('each writes its own field and the answer carries the new value', async () => {
    const e = engine()
    const a = await e.routers.setTheme('dark')
    expect(a.kind === 'ok' && a.view.theme).toBe('dark')
    const b = await e.routers.setShowSourceLine(false)
    expect(b.kind === 'ok' && b.view.showSourceLine).toBe(false)
    const c = await e.routers.setMeasurementMode(true)
    expect(c.kind === 'ok' && c.view.measurementMode).toBe(true)
    expect(c.kind === 'ok' && c.view.selection.measurementMode).toBe(true)
  })

  it('a theme that is not one of the three is refused before any call', async () => {
    const e = engine()
    expect(await e.routers.setTheme('sepia')).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { theme: 'IN_not_in_list' } })
    expect(e.http.calls).toHaveLength(0)
  })

  it('a 400 on the write is shown with the general sentence and nothing is announced', async () => {
    const e = engine({}, () => true)
    const heard: SettingsView[] = []
    e.routers.subscribe((v) => heard.push(v))
    expect(await e.routers.setTheme('dark')).toMatchObject({ kind: 'rejected', message: sentenceOf(CFG.errorMessages.ERR_VALIDATION) })
    expect(heard).toHaveLength(0)
  })

  it('an answer that breaks the contract is never shown as success', async () => {
    const http = new FakeHttp((c) => (c.method === 'GET' ? ok(userSettings()) : ok({ nope: 1 })))
    const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: fakeVisibility().visibility }, CFG), CFG, MESSAGES)
    const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
    expect((await routers.setMeasurementMode(true)).kind).toBe('contract_violation')
  })
})

describe('listeners hear the settings (plan P9)', () => {
  it('every successful change is told to every listener; a late listener gets the latest at once', async () => {
    const e = engine()
    const a: SettingsView[] = []
    const b: SettingsView[] = []
    e.routers.subscribe((v) => a.push(v))
    await e.routers.setTheme('dark')
    e.routers.subscribe((v) => b.push(v))
    await e.routers.setFontScale('larger')
    expect(a.map((v) => v.theme)).toEqual(['dark', 'dark'])
    expect(a[1]?.fontScale).toBe(1.65)
    expect(b.map((v) => v.fontScale)).toEqual([1.5, 1.65])
  })

  it('an unsubscribed listener hears nothing more', async () => {
    const e = engine()
    const heard: SettingsView[] = []
    const off = e.routers.subscribe((v) => heard.push(v))
    await e.routers.load()
    off()
    await e.routers.setTheme('dark')
    expect(heard).toHaveLength(1)
  })

  it('load also tells the listeners', async () => {
    const e = engine({ ui_theme: 'dark' })
    const heard: SettingsView[] = []
    e.routers.subscribe((v) => heard.push(v))
    await e.routers.load()
    expect(heard.map((v) => v.theme)).toEqual(['dark'])
  })

  it('when the tab becomes visible again the settings are read again and told (another tab may have changed them)', async () => {
    const e = engine()
    const heard: SettingsView[] = []
    e.routers.subscribe((v) => heard.push(v))
    await e.routers.load()
    // another tab changes the stored settings behind this one's back
    ;(e.stored() as Record<string, unknown>).ui_theme = 'light'
    e.showTab()
    await vi.waitFor(() => expect(heard.map((v) => v.theme)).toEqual(['system', 'light']))
  })

  it('with nobody listening the visible-again event costs no call', async () => {
    const e = engine()
    e.showTab()
    await Promise.resolve()
    expect(e.http.calls).toHaveLength(0)
  })

  it('a failed re-read on visible is silent for the listeners (the old settings stay)', async () => {
    let down = false
    const http = new FakeHttp(() => (down ? unreachable : ok(userSettings())))
    const visible = fakeVisibility()
    const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: visible.visibility }, CFG), CFG, MESSAGES)
    const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
    const heard: SettingsView[] = []
    routers.subscribe((v) => heard.push(v))
    await routers.load()
    down = true
    visible.show()
    await Promise.resolve()
    await Promise.resolve()
    expect(heard).toHaveLength(1)
  })
})

// U-006b R3: the slider asks for a value in percent and goes through the one clamp.
describe('setFontPercent (the slider)', () => {
  it('writes the scale of that percent into subtitle_font_scale, the other twelve fields as they were', async () => {
    const e = engine({ subtitle_font_scale: 1, subtitle_theme: 'light' })
    const r = await e.routers.setFontPercent(130)
    expect(r.kind === 'ok' && r.view.fontScale).toBe(1.3)
    expect(r.kind === 'ok' && r.view.fontControl.percent).toBe(130)
    expect(e.puts()).toHaveLength(1)
    const sent = e.puts()[0]?.body as Record<string, unknown>
    expect(Object.keys(sent).sort()).toEqual([...THIRTEEN].sort())
    expect(sent.subtitle_font_scale).toBe(1.3)
    expect(sent.subtitle_theme).toBe('light')
  })

  it('a value outside the contract range is clamped to it by the same clamp as the steps', async () => {
    const e = engine()
    await e.routers.setFontPercent(9000)
    await e.routers.setFontPercent(1)
    const sent = e.puts().map((c) => (c.body as { subtitle_font_scale: number }).subtitle_font_scale)
    expect(sent).toEqual([CFG.fontScaleRange.max, CFG.fontScaleRange.min])
  })

  it('the view carries the slider range in percent, made from the contract range and nothing else', async () => {
    const e = engine()
    const r = await e.routers.load()
    expect(r.kind === 'ok' && r.view.fontControl).toEqual({
      percent: 150,
      min: CFG.fontScaleRange.min * CFG.fontScale.percentScale,
      max: CFG.fontScaleRange.max * CFG.fontScale.percentScale,
      step: CFG.fontScale.percentStep,
      percentScale: CFG.fontScale.percentScale,
    })
    expect(r.kind === 'ok' && r.view.timing).toEqual(CFG.timing)
  })

  it('a percent that is not a number is refused before any call', async () => {
    const e = engine()
    expect(await e.routers.setFontPercent(Number.NaN)).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { percent: 'IN_not_number' } })
    expect(await e.routers.setFontPercent(Number.POSITIVE_INFINITY)).toMatchObject({ kind: 'rejected', origin: 'input' })
    expect(e.http.calls).toHaveLength(0)
  })

  it('the engine refusing it (400): the specific sentence, nothing announced, the old value stays stored', async () => {
    const e = engine({ subtitle_font_scale: 1.5 }, () => true)
    const heard: SettingsView[] = []
    e.routers.subscribe((v) => heard.push(v))
    expect(await e.routers.setFontPercent(200)).toMatchObject({ kind: 'rejected', message: sentenceOf(CFG.operationValidationMessages.fontScale) })
    expect(heard).toHaveLength(0)
    expect((e.stored() as { subtitle_font_scale: number }).subtitle_font_scale).toBe(1.5)
  })
})
