// Plan U-005 Viec 2.1: in the application window a Windows dialog picks the archive and POST /packs/import takes its path.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { FakeNativePort, MESSAGES, errorBody } from '../../../shared/tests/fakes'
import { build, importResult, labelled, ok } from './support'
import { MANAGE_PACKS_UI_CONFIGS as CFG } from '../configs'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const picking = (path = 'C:\\Users\\An\\Downloads\\asr-vi.zip') => new FakeNativePort(true, { kind: 'path', path })

describe('importing from the dialog', () => {
  it('sends exactly {archive_path} to POST /packs/import and shows the same sentence as an upload', async () => {
    const t = build(() => ok(importResult()), picking())
    const r = await t.routers.importFromDialog()
    expect(t.http.calls).toHaveLength(1)
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/packs/import', body: { archive_path: 'C:\\Users\\An\\Downloads\\asr-vi.zip' } })
    expect(Object.keys(t.http.calls[0]?.body as object)).toEqual(['archive_path'])
    expect(r).toEqual({ kind: 'ok', view: { packId: 'asr-vi', version: '1.0.0', text: MESSAGES.text(CFG.uploadTexts.installed, { pack: 'asr-vi', version: '1.0.0' }) } })
    expect(t.upload.calls ?? []).toHaveLength(0)
  })

  it('says which version it replaced, and announces that the packs changed', async () => {
    const t = build(() => ok(importResult({ replaced_version: '0.9.0' })), picking())
    const r = await t.routers.importFromDialog()
    expect(r.kind === 'ok' && r.view?.text).toContain(MESSAGES.text(CFG.uploadTexts.replaced, { version: '0.9.0' }))
    expect(t.changed()).toBe(1)
  })

  it('closing the dialog is not an error: a null view, no call to the engine, nothing announced', async () => {
    const t = build(() => ok(importResult()), new FakeNativePort(true, { kind: 'cancelled' }))
    expect(await t.routers.importFromDialog()).toEqual({ kind: 'ok', view: null })
    expect(t.http.calls).toEqual([])
    expect(t.changed()).toBe(0)
  })

  it('a dialog that could not open is a rejected result with its own sentence, and the engine is not called', async () => {
    const t = build(() => ok(importResult()), new FakeNativePort(true, { kind: 'failed', message: 'DIALOG_SENTENCE' }))
    expect(await t.routers.importFromDialog()).toEqual({ kind: 'rejected', origin: 'system', code: CFG.nativeFailedCode, message: 'DIALOG_SENTENCE', fieldErrors: {} })
    expect(t.http.calls).toEqual([])
  })

  it.each([
    [400, 'ERR_VALIDATION'],
    [404, 'ERR_NOT_FOUND'],
    [409, 'ERR_CONFLICT'],
    [422, 'ERR_PACK_INVALID'],
  ])('a %i answer (%s) is shown with the sentence of the import, and nothing is announced', async (label, code) => {
    const t = build(() => labelled(label, { ...errorBody(code), details: 'why' }), picking())
    const r = await t.routers.importFromDialog()
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code })
    expect(r.kind === 'rejected' && r.message).toContain(MESSAGES.text((CFG.errorMessages.import?.[code] ?? 'result.unreachable') as never))
    expect(r.kind === 'rejected' && r.message).toContain('why')
    expect(t.changed()).toBe(0)
  })

  it('an answer that breaks the contract is a contract violation', async () => {
    const r = await build(() => ok({ pack_id: 'asr-vi' }), picking()).routers.importFromDialog()
    expect(r).toEqual({ kind: 'contract_violation', message: MESSAGES.contractViolation })
  })

  it('a second import while one runs is refused (the dialog is part of it), and the guard is released afterwards', async () => {
    let release: () => void = () => undefined
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    const native = picking()
    native.pickPackArchive = async () => {
      await gate
      return { kind: 'cancelled' }
    }
    const t = build(() => ok(importResult()), native)
    const first = t.routers.importFromDialog()
    const second = await t.routers.importFromDialog()
    expect(second).toMatchObject({ kind: 'rejected', code: CFG.busyCode })
    release()
    expect(await first).toEqual({ kind: 'ok', view: null })
    expect((await t.routers.importFromDialog()).kind).toBe('ok')
  })

  it('shows the installing phase while the engine imports, then goes idle', async () => {
    const t = build(() => ok(importResult()), picking())
    const seen: string[] = []
    t.routers.subscribeUpload((v) => seen.push(v.phase))
    await t.routers.importFromDialog()
    expect(seen).toEqual(['idle', 'installing', 'idle'])
  })
})
