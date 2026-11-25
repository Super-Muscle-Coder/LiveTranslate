// U-007b D5: read_language is a setting of the engine (PUT /settings keeps the other eleven fields as they were).
import { describe, expect, it } from 'vitest'
import { createManageSettingsUiAdapters } from '../adapters'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'
import { createManageSettingsUiRouters } from '../routers'
import { createManageSettingsUiServices } from '../services'
import { FakeHttp, MESSAGES, errorBody, fakeVisibility, labelled, ok, userSettings } from '../../../shared/tests/fakes'

function build(start: Record<string, unknown> = {}, refuse = false) {
  let stored = userSettings(start) as Record<string, unknown>
  const http = new FakeHttp((c) => {
    if (c.method === 'GET') return ok(stored)
    if (refuse) return labelled(400, errorBody('ERR_VALIDATION'))
    stored = c.body as Record<string, unknown>
    return ok(stored)
  })
  const services = createManageSettingsUiServices(createManageSettingsUiAdapters({ http, visibility: fakeVisibility().visibility }, CFG), CFG, MESSAGES)
  const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
  return { http, routers, puts: () => http.calls.filter((c) => c.method === 'PUT') }
}

describe('setReadLanguage', () => {
  it('the view carries the saved read_language (null when none)', async () => {
    expect(await build({ read_language: 'en' }).routers.load()).toMatchObject({ kind: 'ok', view: { readLanguage: 'en' } })
    expect(await build({ read_language: null }).routers.load()).toMatchObject({ kind: 'ok', view: { readLanguage: null } })
  })

  it('writes read_language through PUT /settings, every other field as it was, and tells the listeners', async () => {
    const e = build({ read_language: null, subtitle_font_scale: 1.5, ui_language: 'en', session_mode: 'conversation', conversation_languages: ['vi', 'en'] })
    const heard: Array<string | null> = []
    e.routers.subscribe((v) => heard.push(v.readLanguage))
    const r = await e.routers.setReadLanguage('vi')
    expect(r).toMatchObject({ kind: 'ok', view: { readLanguage: 'vi' } })
    expect(e.puts()).toHaveLength(1)
    expect(e.puts()[0]?.body).toMatchObject({ read_language: 'vi', subtitle_font_scale: 1.5, ui_language: 'en', session_mode: 'conversation', conversation_languages: ['vi', 'en'] })
    expect(Object.keys(e.puts()[0]?.body as object)).toHaveLength(13)
    expect(heard).toContain('vi')
  })

  it('null puts the default back', async () => {
    const e = build({ read_language: 'en' })
    await e.routers.setReadLanguage(null)
    expect(e.puts()[0]?.body).toMatchObject({ read_language: null })
  })

  it('a code that is not a language code is refused with no call; a refusal of the engine is a sentence and nothing is applied', async () => {
    const e = build()
    for (const bad of ['', 'english', 'EN', 'e1']) expect((await e.routers.setReadLanguage(bad)).kind).toBe('rejected')
    expect(e.http.calls).toHaveLength(0)
    const refused = await build({}, true).routers.setReadLanguage('en')
    expect(refused.kind).toBe('rejected')
  })
})
