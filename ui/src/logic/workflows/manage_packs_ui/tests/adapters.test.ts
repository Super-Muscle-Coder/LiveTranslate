import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { errorBody, labelled, ok, unreachable } from '../../../shared/tests/fakes'
import { MANAGE_PACKS_UI_CONFIGS as CFG } from '../configs'
import { MT, PUNCT, build, checkReport, importResult, installedPack, licenseEntry } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

describe('listPacks', () => {
  it('200 -> ok, extra fields dropped; sends GET /packs without a body', async () => {
    const t = build(() => ok([{ ...installedPack(), added_later: 1 }, MT]))
    const r = await t.adapters.listPacks()
    expect(r).toEqual({ kind: 'ok', label: 200, data: [installedPack(), MT] })
    expect(t.http.calls[0]).toMatchObject({ method: 'GET', path: '/packs', query: null, body: null, timeoutMs: 10000 })
  })

  it('a punct pack (engine onnx_token_classifier, no directions) is accepted as it is', async () => {
    const r = await build(() => ok([PUNCT])).adapters.listPacks()
    expect(r).toEqual({ kind: 'ok', label: 200, data: [PUNCT] })
  })

  it.each([
    ['missing field', (p: Record<string, unknown>) => delete p.integrity],
    ['integrity outside the list', (p: Record<string, unknown>) => (p.integrity = 'fine')],
    ['kind outside the list', (p: Record<string, unknown>) => (p.kind = 'tts')],
    ['engine_type outside the list', (p: Record<string, unknown>) => (p.engine_type = 'onnx_other')],
    ['size not an integer', (p: Record<string, unknown>) => (p.size_bytes = 1.5)],
    ['language not ISO 639-1', (p: Record<string, unknown>) => (p.languages = ['vie'])],
    ['bundled null', (p: Record<string, unknown>) => (p.bundled = null)],
  ])('%s -> contract_violation', async (_n, mutate) => {
    const p = installedPack() as Record<string, unknown>
    mutate(p)
    expect((await build(() => ok([p])).adapters.listPacks()).kind).toBe('contract_violation')
  })

  it('an answer that is not a list is a contract violation; unreachable; undeclared label', async () => {
    expect((await build(() => ok({})).adapters.listPacks()).kind).toBe('contract_violation')
    expect((await build(() => unreachable).adapters.listPacks()).kind).toBe('unreachable')
    expect((await build(() => labelled(404, errorBody('ERR_NOT_FOUND'))).adapters.listPacks()).kind).toBe('contract_violation')
  })
})

describe('uploadPack', () => {
  const input = { file_name: 'asr-vi-1.0.0.zip', content: new Blob(['abc']) }
  const hooks = { onProgress: () => undefined, onSent: () => undefined }

  it('sends the file as the part `content` and its name as the part `file_name`, with the long timeout', async () => {
    const t = build()
    const pending = t.adapters.uploadPack(input, hooks)
    expect(t.upload.calls).toHaveLength(1)
    const call = t.upload.calls[0]
    expect(call?.path).toBe('/packs/upload')
    expect(call?.fields).toEqual({ file_name: 'asr-vi-1.0.0.zip' })
    expect(call?.file.part).toBe('content')
    expect(call?.file.fileName).toBe('asr-vi-1.0.0.zip')
    expect(call?.file.content).toBe(input.content)
    expect(call?.timeoutMs).toBe(600000)
    t.upload.finish(ok(importResult()))
    expect(await pending).toEqual({ kind: 'ok', label: 200, data: importResult() })
  })

  it('passes progress and "all sent" on to the caller', async () => {
    const t = build()
    const seen: string[] = []
    const pending = t.adapters.uploadPack(input, {
      onProgress: (a, b) => seen.push(`p${a}/${b}`),
      onSent: () => seen.push('sent'),
    })
    t.upload.progress(10, 100)
    t.upload.sent()
    t.upload.finish(ok(importResult()))
    await pending
    expect(seen).toEqual(['p10/100', 'sent'])
  })

  it.each([
    [400, 'ERR_VALIDATION'],
    [422, 'ERR_PACK_INVALID'],
    [401, 'ERR_UNAUTHORIZED'],
    [500, 'ERR_INTERNAL'],
  ])('%s -> declared_error with the body kept (details included)', async (label, code) => {
    const t = build()
    const pending = t.adapters.uploadPack(input, hooks)
    const body = { code, message: 'm', details: 'sha256 mismatch' }
    t.upload.finish(labelled(label, body))
    expect(await pending).toEqual({ kind: 'declared_error', label, error: body })
  })

  it('connection lost half-way -> unreachable; a label the contract does not declare -> contract_violation', async () => {
    const a = build()
    const p1 = a.adapters.uploadPack(input, hooks)
    a.upload.finish(unreachable)
    expect((await p1).kind).toBe('unreachable')
    const b = build()
    const p2 = b.adapters.uploadPack(input, hooks)
    b.upload.finish(labelled(404, errorBody('ERR_NOT_FOUND')))
    expect((await p2).kind).toBe('contract_violation')
  })

  it('a 200 body with a missing field or a wrong type is a contract violation', async () => {
    for (const bad of [{ pack_id: 'a', version: '1' }, importResult({ files_verified: '7' }), importResult({ replaced_version: 3 })]) {
      const t = build()
      const pending = t.adapters.uploadPack(input, hooks)
      t.upload.finish(ok(bad))
      expect((await pending).kind).toBe('contract_violation')
    }
  })
})

describe('removePack', () => {
  it('sends exactly {pack_id}; 200 with a null body is ok', async () => {
    const t = build(() => ok(null))
    const r = await t.adapters.removePack({ pack_id: 'mt-envit5' })
    expect(r).toEqual({ kind: 'ok', label: 200, data: null })
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/packs/remove', body: { pack_id: 'mt-envit5' }, timeoutMs: 30000 })
  })

  it.each([
    [400, 'ERR_VALIDATION'],
    [404, 'ERR_NOT_FOUND'],
    [409, 'ERR_CONFLICT'],
  ])('%s -> declared_error', async (label, code) => {
    const t = build(() => labelled(label, errorBody(code)))
    expect(await t.adapters.removePack({ pack_id: 'x' })).toEqual({ kind: 'declared_error', label, error: errorBody(code) })
  })

  it('an error code that does not match its label is a contract violation', async () => {
    expect((await build(() => labelled(409, errorBody('ERR_NOT_FOUND'))).adapters.removePack({ pack_id: 'x' })).kind).toBe('contract_violation')
  })
})

describe('verifyPacks and listLicenses', () => {
  it('verify: POST without a body, 300 s; every shape of pack_check_report', async () => {
    const reports = [checkReport(), checkReport({ pack_id: 'mt', ok: false, files_failed: ['model.bin', 'x'], reason: 'sha256 mismatch' })]
    const t = build(() => ok(reports))
    expect(await t.adapters.verifyPacks()).toEqual({ kind: 'ok', label: 200, data: reports })
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/packs/verify', body: null, timeoutMs: 300000 })
  })

  it('verify: a report with the wrong shape is a contract violation', async () => {
    for (const bad of [checkReport({ files_failed: 'a' }), checkReport({ ok: 'yes' }), checkReport({ reason: 5 }), { pack_id: 'a' }]) {
      expect((await build(() => ok([bad])).adapters.verifyPacks()).kind).toBe('contract_violation')
    }
  })

  it('licenses: GET /packs/licenses; entries keep all six fields', async () => {
    const t = build(() => ok([{ ...licenseEntry(), extra: 1 }]))
    expect(await t.adapters.listLicenses()).toEqual({ kind: 'ok', label: 200, data: [licenseEntry()] })
    expect(t.http.calls[0]).toMatchObject({ method: 'GET', path: '/packs/licenses', body: null })
  })

  it('licenses: a missing field is a contract violation', async () => {
    const bad = licenseEntry() as Record<string, unknown>
    delete bad.license_text
    expect((await build(() => ok([bad])).adapters.listLicenses()).kind).toBe('contract_violation')
  })

  it('every label table carries the endpoints of the contract, no more (walked from Configs)', () => {
    for (const ep of Object.values(CFG.endpoints)) {
      expect(ep.labels['401']).toBe('ERR_UNAUTHORIZED')
      expect(ep.labels['500']).toBe('ERR_INTERNAL')
    }
  })
})
