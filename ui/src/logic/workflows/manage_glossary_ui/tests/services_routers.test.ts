import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { errorBody, labelled, ok, unreachable } from '../../../shared/tests/fakes'
import { MANAGE_GLOSSARY_UI_CONFIGS as CFG } from '../configs'
import { EN_ASR, MT, VI_ASR, build, pack, table } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const directionIds = async (packs: unknown[]) => {
  const t = build({ packs: () => ok(packs) })
  const r = await t.routers.prepare()
  return r.kind === 'ok' ? r.view.directions.map((d) => d.id) : r.kind
}

describe('prepare: the directions come from the installed packs (plan P10)', () => {
  it('translation directions of mt packs whose source language an asr pack hears', async () => {
    expect(await directionIds([VI_ASR, EN_ASR, MT])).toEqual(['en>vi', 'vi>en'])
    expect(await directionIds([VI_ASR, MT])).toEqual(['vi>en'])
  })

  it('subtitles-only directions have no glossary; no mt pack -> none, with the guiding sentence', async () => {
    const t = build({ packs: () => ok([VI_ASR]) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view).toEqual({ directions: [], selectedDirectionId: null, noDirectionText: CFG.noDirectionText })
  })

  it('a pack whose integrity failed is ignored (same rule as the session set-up)', async () => {
    expect(await directionIds([VI_ASR, EN_ASR, { ...MT, integrity: 'failed' }])).toEqual([])
    expect(await directionIds([{ ...VI_ASR, integrity: 'failed' }, EN_ASR, MT])).toEqual(['en>vi'])
    expect(await directionIds([VI_ASR, { ...EN_ASR, integrity: 'not_verified' }, MT])).toEqual(['en>vi', 'vi>en'])
  })

  it('a direction listed by two mt packs appears once; labels name both languages', async () => {
    const t = build({ packs: () => ok([VI_ASR, MT, pack({ ...MT, pack_id: 'mt-2' })]) })
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.directions).toHaveLength(1)
    expect(r.kind === 'ok' && r.view.directions[0]?.label).toContain(CFG.arrow)
    expect(r.kind === 'ok' && r.view.selectedDirectionId).toBe('vi>en')
  })

  it('every kind of CallResult maps to its ViewResult', async () => {
    expect(await build({ packs: () => unreachable }).routers.prepare()).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect((await build({ packs: () => ok({ x: 1 }) }).routers.prepare()).kind).toBe('contract_violation')
    expect(await build({ packs: () => labelled(500, errorBody('ERR_INTERNAL')) }).routers.prepare()).toMatchObject({
      kind: 'rejected',
      code: 'ERR_INTERNAL',
      message: CFG.errorMessages.common?.ERR_INTERNAL,
    })
  })
})

describe('load', () => {
  const prepared = async (routes = {}) => {
    const t = build(routes)
    await t.routers.prepare()
    return t
  }

  it('asks for the direction in the query string and shows the rows', async () => {
    const t = await prepared({ get: () => ok(table('vi', 'en', [['xin chào', 'hello'], ['tạm biệt', 'goodbye']])) })
    const r = await t.routers.load('vi>en')
    expect(t.calls('/glossary')[0]).toMatchObject({ method: 'GET', query: { source_lang: 'vi', target_lang: 'en' }, body: null })
    expect(r).toEqual({
      kind: 'ok',
      view: { directionId: 'vi>en', rows: [{ source: 'xin chào', target: 'hello' }, { source: 'tạm biệt', target: 'goodbye' }] },
    })
  })

  it('an empty table is an empty list of rows', async () => {
    const t = await prepared()
    expect(await t.routers.load('vi>en')).toEqual({ kind: 'ok', view: { directionId: 'vi>en', rows: [] } })
  })

  it('a direction that is not offered is refused before any call; a malformed id too', async () => {
    const t = await prepared()
    expect(await t.routers.load('fr>de')).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { directionId: 'IN_not_in_list' } })
    expect(await t.routers.load('')).toMatchObject({ fieldErrors: { directionId: 'IN_required' } })
    expect(await t.routers.load('viet>en')).toMatchObject({ fieldErrors: { directionId: 'IN_violates' } })
    expect(t.calls('/glossary')).toHaveLength(0)
  })

  it('400 / unreachable / violation; an answer for another direction is a violation', async () => {
    expect(await (await prepared({ get: () => labelled(400, errorBody('ERR_VALIDATION')) })).routers.load('vi>en')).toMatchObject({
      kind: 'rejected',
      code: 'ERR_VALIDATION',
      message: CFG.errorMessages.load?.ERR_VALIDATION,
    })
    expect((await (await prepared({ get: () => unreachable })).routers.load('vi>en')).kind).toBe('unreachable')
    expect((await (await prepared({ get: () => ok({ direction: 1 }) })).routers.load('vi>en')).kind).toBe('contract_violation')
    expect((await (await prepared({ get: () => ok(table('en', 'vi', [])) })).routers.load('vi>en')).kind).toBe('contract_violation')
  })
})

describe('save (plan P10)', () => {
  const loaded = async (entries: Array<[string, string]> = [['a', 'b']], routes: Record<string, unknown> = {}) => {
    const t = build({ get: () => ok(table('vi', 'en', entries)), ...routes })
    await t.routers.prepare()
    await t.routers.load('vi>en')
    return t
  }
  const rows = (...pairs: Array<[string, string]>) => pairs.map(([source, target]) => ({ source, target }))

  it('sends the whole table with the terms trimmed, in the contract shape, and shows what the engine confirmed', async () => {
    const t = await loaded()
    const r = await t.routers.save({ directionId: 'vi>en', rows: rows(['  xin chào ', ' hello'], ['tạm biệt', 'goodbye  ']) })
    expect(t.calls('/glossary').find((c) => c.method === 'PUT')?.body).toEqual({
      direction: { source_lang: 'vi', target_lang: 'en' },
      entries: [
        { source_term: 'xin chào', target_term: 'hello' },
        { source_term: 'tạm biệt', target_term: 'goodbye' },
      ],
    })
    expect(r).toEqual({
      kind: 'ok',
      view: { directionId: 'vi>en', rows: rows(['xin chào', 'hello'], ['tạm biệt', 'goodbye']), text: CFG.savedText },
    })
  })

  it('an empty table can be saved (it removes every term)', async () => {
    const t = await loaded()
    expect((await t.routers.save({ directionId: 'vi>en', rows: [] })).kind).toBe('ok')
  })

  it.each([
    ['an empty source cell', rows(['', 'x']), { 'row0.source': CFG.rowTexts.empty_source }],
    ['a blank target cell', rows(['x', '   ']), { 'row0.target': CFG.rowTexts.empty_target }],
    ['a repeated source term', rows(['a', 'x'], ['b', 'y'], [' a ', 'z']), { 'row2.source': CFG.rowTexts.duplicate_source }],
    ['both cells of a new blank row', rows(['a', 'x'], ['', '']), { 'row1.source': CFG.rowTexts.empty_source, 'row1.target': CFG.rowTexts.empty_target }],
  ])('%s is refused with the cell named, and nothing is sent', async (_name, given, fieldErrors) => {
    const t = await loaded()
    const r = await t.routers.save({ directionId: 'vi>en', rows: given })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input', code: 'INPUT_FORMAT', message: CFG.rowSummary, fieldErrors })
    expect(t.calls('/glossary').filter((c) => c.method === 'PUT')).toHaveLength(0)
  })

  it('every other limit is the engine: its 400 gives a sentence and the table is NOT marked saved', async () => {
    const t = await loaded([['a', 'b']], { put: () => labelled(400, errorBody('ERR_VALIDATION')) })
    const r = await t.routers.save({ directionId: 'vi>en', rows: rows(['a', 'b'], ['c', 'd']) })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_VALIDATION', message: CFG.errorMessages.save?.ERR_VALIDATION })
    expect(t.routers.hasChanges('vi>en', rows(['a', 'b'], ['c', 'd']))).toBe(true)
  })

  it('unreachable / violation / an answer for another direction', async () => {
    expect(((await (await loaded([], { put: () => unreachable })).routers.save({ directionId: 'vi>en', rows: [] }))).kind).toBe('unreachable')
    expect(((await (await loaded([], { put: () => ok({}) })).routers.save({ directionId: 'vi>en', rows: [] }))).kind).toBe('contract_violation')
    expect(((await (await loaded([], { put: () => ok(table('en', 'vi', [])) })).routers.save({ directionId: 'vi>en', rows: [] }))).kind).toBe('contract_violation')
  })

  it('a direction that is not offered is refused', async () => {
    const t = await loaded()
    expect(await t.routers.save({ directionId: 'fr>de', rows: [] })).toMatchObject({ kind: 'rejected', origin: 'input' })
  })
})

describe('hasChanges: unsaved changes are noticed (plan P10)', () => {
  it('false right after load; true after an edit, an added row or a removed row; false again when put back or saved', async () => {
    const t = build({ get: () => ok(table('vi', 'en', [['a', 'b'], ['c', 'd']])) })
    await t.routers.prepare()
    await t.routers.load('vi>en')
    const same = [{ source: 'a', target: 'b' }, { source: 'c', target: 'd' }]
    expect(t.routers.hasChanges('vi>en', same)).toBe(false)
    expect(t.routers.hasChanges('vi>en', [{ source: 'a', target: 'B' }, same[1] as never])).toBe(true)
    expect(t.routers.hasChanges('vi>en', [...same, { source: '', target: '' }])).toBe(true)
    expect(t.routers.hasChanges('vi>en', [same[0] as never])).toBe(true)
    expect(t.routers.hasChanges('vi>en', [{ source: ' a ', target: 'b ' }, same[1] as never])).toBe(false) // spaces at the ends do not count
    const edited = [...same, { source: 'e', target: 'f' }]
    await t.routers.save({ directionId: 'vi>en', rows: edited })
    expect(t.routers.hasChanges('vi>en', edited)).toBe(false)
  })

  it('nothing loaded (or another direction) means nothing to lose', async () => {
    const t = build()
    await t.routers.prepare()
    expect(t.routers.hasChanges('vi>en', [{ source: 'x', target: 'y' }])).toBe(false)
    await t.routers.load('vi>en')
    expect(t.routers.hasChanges('en>vi', [{ source: 'x', target: 'y' }])).toBe(false)
  })

  it('a failed load leaves nothing to compare with', async () => {
    const t = build({ get: () => unreachable })
    await t.routers.prepare()
    await t.routers.load('vi>en')
    expect(t.routers.hasChanges('vi>en', [{ source: 'x', target: 'y' }])).toBe(false)
  })
})
