import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createManageSettingsUiAdapters } from '../adapters'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'
import { FakeHttp, fakeVisibility, errorBody, labelled, ok, unreachable, userSettings } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const build = (t: Transport) => {
  const http = new FakeHttp(() => t)
  return { http, adapters: createManageSettingsUiAdapters({ http, visibility: fakeVisibility().visibility }, CFG) }
}

describe('getSettings', () => {
  it('200 with a valid body -> ok, extra fields dropped', async () => {
    const { adapters, http } = build(ok({ ...userSettings(), added_later: 1 }))
    const r = await adapters.getSettings()
    expect(r).toEqual({ kind: 'ok', label: 200, data: userSettings() })
    expect(http.calls[0]).toMatchObject({ method: 'GET', path: '/settings', query: null, body: null, timeoutMs: 10000 })
  })

  it.each([
    ['401', 'ERR_UNAUTHORIZED'],
    ['500', 'ERR_INTERNAL'],
  ])('%s -> declared_error with the body kept', async (label, code) => {
    const { adapters } = build(labelled(Number(label), errorBody(code)))
    expect(await adapters.getSettings()).toEqual({ kind: 'declared_error', label: Number(label), error: errorBody(code) })
  })

  it('unreachable', async () => {
    expect((await build(unreachable).adapters.getSettings()).kind).toBe('unreachable')
  })

  it('a label that is not declared is a contract violation', async () => {
    expect((await build(labelled(404, errorBody('ERR_NOT_FOUND'))).adapters.getSettings()).kind).toBe('contract_violation')
  })

  it('an error code that does not match its label is a contract violation', async () => {
    expect((await build(labelled(401, errorBody('ERR_INTERNAL'))).adapters.getSettings()).kind).toBe('contract_violation')
  })

  it.each([
    ['missing field', (s: Record<string, unknown>) => delete s.show_source_line],
    ['wrong type', (s: Record<string, unknown>) => (s.subtitle_font_scale = '1.5')],
    ['theme outside the list', (s: Record<string, unknown>) => (s.subtitle_theme = 'sepia')],
    ['ui_theme outside the list', (s: Record<string, unknown>) => (s.ui_theme = 'sepia')],
    ['ui_theme missing', (s: Record<string, unknown>) => delete s.ui_theme],
    ['language not ISO 639-1', (s: Record<string, unknown>) => (s.ui_language = 'vie')],
    ['null where null is not allowed', (s: Record<string, unknown>) => (s.glossary_enabled = null)],
    ['direction is not an object', (s: Record<string, unknown>) => (s.direction = 'vi->en')],
  ])('%s -> contract_violation', async (_n, mutate) => {
    const body = userSettings() as Record<string, unknown>
    mutate(body)
    expect((await build(ok(body)).adapters.getSettings()).kind).toBe('contract_violation')
  })

  it('a body that is not an object is a contract violation', async () => {
    expect((await build(ok([1, 2])).adapters.getSettings()).kind).toBe('contract_violation')
  })
})

describe('saveSettings', () => {
  it('sends exactly the nine contract fields (nested direction with two)', async () => {
    const { adapters, http } = build(ok(userSettings()))
    const input = { ...userSettings(), extra: 'x' } as unknown as Parameters<typeof adapters.saveSettings>[0]
    await adapters.saveSettings(input)
    const body = http.calls[0]?.body as Record<string, unknown>
    expect(Object.keys(body).sort()).toEqual(Object.keys(userSettings()).sort())
    expect(Object.keys(body.direction as object).sort()).toEqual(['source_lang', 'target_lang'])
    expect(http.calls[0]).toMatchObject({ method: 'PUT', path: '/settings' })
  })

  it('400 -> declared_error (ERR_VALIDATION)', async () => {
    const r = await build(labelled(400, errorBody('ERR_VALIDATION'))).adapters.saveSettings(userSettings() as never)
    expect(r.kind).toBe('declared_error')
  })

  it('200 -> ok; unreachable -> unreachable; 409 (undeclared) -> contract_violation', async () => {
    expect((await build(ok(userSettings())).adapters.saveSettings(userSettings() as never)).kind).toBe('ok')
    expect((await build(unreachable).adapters.saveSettings(userSettings() as never)).kind).toBe('unreachable')
    expect((await build(labelled(409, errorBody('ERR_CONFLICT'))).adapters.saveSettings(userSettings() as never)).kind).toBe(
      'contract_violation',
    )
  })
})
