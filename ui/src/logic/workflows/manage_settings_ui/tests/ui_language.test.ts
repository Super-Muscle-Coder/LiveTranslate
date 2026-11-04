// U-007a Q2: the interface language is a setting of the engine (user_settings.ui_language), never a browser storage (quy ước 12).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createManageSettingsUiAdapters } from '../adapters'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'
import { createManageSettingsUiRouters } from '../routers'
import { createManageSettingsUiServices } from '../services'
import { FakeHttp, MESSAGES, errorBody, fakeVisibility, labelled, ok, unreachable, userSettings } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import type { HttpCall } from '../../../shared/tests/fakes'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

function build(start: Record<string, unknown> = {}, handler?: (c: HttpCall, stored: Record<string, unknown>) => Transport | null) {
  let stored = userSettings(start) as Record<string, unknown>
  const http = new FakeHttp((c) => {
    const special = handler?.(c, stored)
    if (special) return special
    if (c.method === 'GET') return ok(stored)
    stored = c.body as Record<string, unknown>
    return ok(stored)
  })
  const heard: string[] = []
  const services = createManageSettingsUiServices(
    createManageSettingsUiAdapters({ http, visibility: fakeVisibility().visibility }, CFG),
    CFG,
    MESSAGES,
    { set: (code) => heard.push(code) },
  )
  const routers = createManageSettingsUiRouters(services, new RegExp(CFG.languageCodePattern), CFG.uiLanguages)
  return { http, routers, heard, stored: () => stored, puts: () => http.calls.filter((c) => c.method === 'PUT') }
}

describe('setUiLanguage', () => {
  it('writes ui_language through PUT /settings (all twelve fields, the others as they were) and only then applies it', async () => {
    const e = build({ ui_language: 'vi', subtitle_font_scale: 1.5, session_mode: 'conversation', conversation_languages: ['vi', 'en'], read_language: 'en' })
    const r = await e.routers.setUiLanguage('en')
    expect(r).toMatchObject({ kind: 'ok', view: { uiLanguage: 'en' } })
    expect(e.puts()).toHaveLength(1)
    expect(e.puts()[0]?.body).toEqual({ ...userSettings({ ui_language: 'vi', subtitle_font_scale: 1.5, session_mode: 'conversation', conversation_languages: ['vi', 'en'], read_language: 'en' }), ui_language: 'en' })
    expect(e.heard).toEqual(['en'])
  })

  it('the engine refusing it (400): the language is NOT changed and the sentence says why', async () => {
    const e = build({}, (c) => (c.method === 'PUT' ? labelled(400, errorBody('ERR_VALIDATION')) : null))
    const r = await e.routers.setUiLanguage('en')
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_VALIDATION' })
    expect(e.heard).toEqual([])
  })

  it('the engine unreachable: the language is not changed', async () => {
    const e = build({}, () => unreachable)
    expect((await e.routers.setUiLanguage('en')).kind).toBe('unreachable')
    expect(e.heard).toEqual([])
  })

  it.each(['fr', 'ru', '', 'EN', 'english'])('a language the application does not have (%j) is refused before any call', async (code) => {
    const e = build()
    const r = await e.routers.setUiLanguage(code)
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { uiLanguage: 'IN_not_in_list' } })
    expect(e.http.calls).toHaveLength(0)
    expect(e.heard).toEqual([])
  })

  it('never touches browser storage', async () => {
    const set = vi.spyOn(Storage.prototype, 'setItem')
    const get = vi.spyOn(Storage.prototype, 'getItem')
    const e = build()
    await e.routers.setUiLanguage('en')
    await e.routers.applySavedLanguage()
    expect(set).not.toHaveBeenCalled()
    expect(get).not.toHaveBeenCalled()
  })
})

describe('applySavedLanguage (at start-up)', () => {
  it('takes the language saved in the settings', async () => {
    const e = build({ ui_language: 'en' })
    expect((await e.routers.applySavedLanguage()).kind).toBe('ok')
    expect(e.heard).toEqual(['en'])
    expect(e.puts()).toHaveLength(0) // reading never writes
  })

  it('a saved code the application does not have leaves the language as it is', async () => {
    const e = build({ ui_language: 'ru' })
    await e.routers.applySavedLanguage()
    expect(e.heard).toEqual([])
  })

  it('unreadable settings leave the language as it is, and say so', async () => {
    const e = build({}, () => unreachable)
    expect((await e.routers.applySavedLanguage()).kind).toBe('unreachable')
    expect(e.heard).toEqual([])
  })

  it('the supported languages are the ones of Configs, English and Vietnamese', () => {
    expect([...CFG.uiLanguages].sort()).toEqual(['en', 'vi'])
  })
})

describe('the session choice carries the mode and the languages of a conversation', () => {
  it('saveSelection writes session_mode and conversation_languages and keeps ui_language and read_language', async () => {
    const e = build({ ui_language: 'en', read_language: 'vi' })
    await e.routers.saveSelection({ sourceLang: 'en', targetLang: 'vi', sessionMode: 'conversation', conversationLanguages: ['en', 'vi'], deviceName: null, hostApi: null })
    expect(e.puts()[0]?.body).toMatchObject({ ui_language: 'en', read_language: 'vi', session_mode: 'conversation', conversation_languages: ['en', 'vi'], direction: { source_lang: 'en', target_lang: 'vi' } })
  })

  it('a mode that is not one of the two, or a bad language code, is refused before any call', async () => {
    const e = build()
    const base = { sourceLang: 'en', targetLang: 'vi', conversationLanguages: [] as string[], deviceName: null, hostApi: null }
    expect(await e.routers.saveSelection({ ...base, sessionMode: 'meeting' as never })).toMatchObject({ kind: 'rejected', fieldErrors: { sessionMode: 'IN_not_in_list' } })
    expect(await e.routers.saveSelection({ ...base, sessionMode: 'conversation', conversationLanguages: ['vie'] })).toMatchObject({ kind: 'rejected', fieldErrors: { conversationLanguages: 'IN_violates' } })
    expect(e.http.calls).toHaveLength(0)
  })

  it('a settings answer with a bad session_mode or conversation list is a contract violation', async () => {
    for (const bad of [{ session_mode: 'meeting' }, { conversation_languages: ['vie'] }, { conversation_languages: 'vi' }, { read_language: 'vie' }]) {
      const e = build(bad)
      expect((await e.routers.load()).kind, JSON.stringify(bad)).toBe('contract_violation')
    }
  })
})
