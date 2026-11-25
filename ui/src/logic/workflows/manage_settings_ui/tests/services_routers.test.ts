import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createManageSettingsUiAdapters } from '../adapters'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'
import { createManageSettingsUiRouters } from '../routers'
import { createManageSettingsUiServices } from '../services'
import { FakeHttp, MESSAGES, fakeVisibility, errorBody, labelled, ok, unreachable, userSettings, sentenceOf } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import type { HttpCall } from '../../../shared/tests/fakes'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

function build(handler: (call: HttpCall) => Transport) {
  const http = new FakeHttp(handler)
  const visible = fakeVisibility()
  const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: visible.visibility }, CFG), CFG, MESSAGES)
  const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
  return { http, services, routers, showTab: visible.show }
}

describe('load', () => {
  it('ok -> view with theme, source line flag and the session choice', async () => {
    const t = build(() => ok(userSettings({ ui_theme: 'dark', subtitle_theme: 'light', show_source_line: false, input_device_name: 'Mic' })))
    expect(await t.routers.load()).toEqual({
      kind: 'ok',
      view: {
        uiLanguage: 'vi',
        readLanguage: null,
        fontScale: 1.5,
        fontScaleText: '150%',
        theme: 'dark',
        showSourceLine: false,
        measurementMode: false,
        canSmaller: true,
        canLarger: true,
        fontControl: { percent: 150, min: 50, max: 300, step: 10, percentScale: 100 },
        timing: { sliderCommitMs: 600, savedNoticeMs: 3000 },
        selection: { sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way' as const, conversationLanguages: [], deviceName: 'Mic', hostApi: null, measurementMode: false },
      },
    })
  })

  // The interface holds no font-size range (backlog 1.2.0 item 16): the engine decides what it accepts. Only a value that
  // cannot be a scale at all is replaced.
  it.each([
    [0.1, 0.1],
    [9, 9],
    [0, 1],
    [-2, 1],
    [2, 2],
  ])('font scale %s is shown as %s', async (given, shown) => {
    const t = build(() => ok(userSettings({ subtitle_font_scale: given })))
    const r = await t.routers.load()
    expect(r.kind === 'ok' && r.view.fontScale).toBe(shown)
  })

  it('every kind of CallResult maps to its ViewResult', async () => {
    expect(await build(() => unreachable).routers.load()).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(await build(() => ok({ nonsense: 1 })).routers.load()).toEqual({ kind: 'contract_violation', message: 'MSG_VIOLATION' })
    const r = await build(() => labelled(401, errorBody('ERR_UNAUTHORIZED'))).routers.load()
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_UNAUTHORIZED', message: sentenceOf(CFG.errorMessages.ERR_UNAUTHORIZED) })
  })

  it('every error code of the endpoints has a sentence in Configs (walked from the label tables)', () => {
    const codes = new Set<string>()
    for (const ep of Object.values(CFG.endpoints)) for (const label of Object.values(ep.labels)) if (label !== 'ok') codes.add(label)
    expect(codes.size).toBeGreaterThan(0)
    for (const code of codes) expect(CFG.errorMessages[code], code).toBeTruthy()
  })
})

describe('saveSelection', () => {
  const draft = { sourceLang: 'en', targetLang: 'vi', sessionMode: 'one_way' as const, conversationLanguages: [], deviceName: 'USB Mic', hostApi: 'WASAPI' }

  it('reads the settings, then writes all of them back with only the choice changed', async () => {
    const t = build((c) => (c.method === 'GET' ? ok(userSettings({ show_source_line: false, measurement_mode: true })) : ok(userSettings())))
    const r = await t.routers.saveSelection(draft)
    expect(r.kind).toBe('ok')
    expect(t.http.calls.map((c) => c.method)).toEqual(['GET', 'PUT'])
    expect(t.http.calls[1]?.body).toEqual({
      ...userSettings({ show_source_line: false, measurement_mode: true }),
      direction: { source_lang: 'en', target_lang: 'vi' },
      input_device_name: 'USB Mic',
      input_host_api: 'WASAPI',
    })
  })

  it('a failed read stops the chain: nothing is written', async () => {
    const t = build(() => unreachable)
    expect(await t.routers.saveSelection(draft)).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(t.http.calls).toHaveLength(1)
  })

  it('a rejected write is shown with the sentence for its code', async () => {
    const t = build((c) => (c.method === 'GET' ? ok(userSettings()) : labelled(400, errorBody('ERR_VALIDATION'))))
    expect(await t.routers.saveSelection(draft)).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_VALIDATION', message: sentenceOf(CFG.errorMessages.ERR_VALIDATION) })
  })

  it('a contract-violating answer to the write is a contract_violation, never ok', async () => {
    const t = build((c) => (c.method === 'GET' ? ok(userSettings()) : ok({ nope: true })))
    expect((await t.routers.saveSelection(draft)).kind).toBe('contract_violation')
  })

  it.each([
    [{ ...draft, sourceLang: '' }, { sourceLang: 'required' }],
    [{ ...draft, targetLang: '' }, { targetLang: 'required' }],
    [{ ...draft, sourceLang: 'English' }, { sourceLang: 'violates_type_constraint' }],
    [{ ...draft, sourceLang: 'EN', targetLang: '' }, { sourceLang: 'violates_type_constraint', targetLang: 'required' }],
  ])('Routers reject a bad language code before any call (%#)', async (bad, fields) => {
    const t = build(() => ok(userSettings()))
    const r = await t.routers.saveSelection(bad)
    expect(r.kind === 'rejected' && r.origin === 'input' && r.code === 'INPUT_FORMAT').toBe(true)
    if (r.kind === 'rejected') {
      expect(Object.keys(r.fieldErrors).sort()).toEqual(Object.keys(fields).sort())
      expect(r.message).toBe('MSG_INPUT')
    }
    expect(t.http.calls).toHaveLength(0)
  })

  it('a null device (the default micro) is passed through as null', async () => {
    const t = build((c) => ok(userSettings(c.method === 'PUT' ? {} : {})))
    await t.routers.saveSelection({ ...draft, deviceName: null, hostApi: null })
    expect(t.http.calls[1]?.body).toMatchObject({ input_device_name: null, input_host_api: null })
  })
})
