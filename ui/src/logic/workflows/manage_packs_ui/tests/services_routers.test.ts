import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, errorBody, labelled, ok, unreachable } from '../../../shared/tests/fakes'
import type { UploadProgressView } from '../entities'
import { MANAGE_PACKS_UI_CONFIGS as CFG } from '../configs'
import { MT, PUNCT, VAD, build, checkReport, file, importResult, installedPack, licenseEntry } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

describe('list', () => {
  it('rows are sorted by kind (vad, asr, mt) then name, with readable sizes, languages and the removal question', async () => {
    const t = build(() => ok([MT, installedPack(), VAD]))
    const r = await t.routers.list()
    expect(r.kind).toBe('ok')
    if (r.kind !== 'ok') return
    expect(r.view.rows.map((x) => x.packId)).toEqual(['vad-silero', 'asr-vi', 'mt-envit5'])
    expect(r.view.emptyText).toBeNull()
    const asr = r.view.rows[1]
    expect(asr?.sizeText).toBe('123,5 MB')
    expect(asr?.kindText).toBe(MESSAGES.text(CFG.kindTexts.asr as never))
    expect(asr?.integrityText).toBe(MESSAGES.text((CFG.integrityTexts.ok?.text ?? 'result.unreachable') as never))
    expect(asr?.originText).toBe(MESSAGES.text(CFG.notBundledText))
    expect(asr?.removeConfirmText).toContain('asr-vi 1.0.0')
    expect(asr?.removeConfirmText).toContain('chiều dịch')
    expect(r.view.rows[2]?.directionsText).toContain(CFG.arrow)
    expect(r.view.rows[2]?.sizeText).toBe('1,5 KB')
  })

  it('no packs -> an empty list with the guiding sentence', async () => {
    const r = await build(() => ok([])).routers.list()
    expect(r).toEqual({ kind: 'ok', view: { rows: [], emptyText: MESSAGES.text(CFG.emptyListText), checkFailed: false } })
  })

  it('a damaged pack and a pack not checked yet are worded differently', async () => {
    const r = await build(() => ok([installedPack({ integrity: 'failed' }), installedPack({ pack_id: 'b', integrity: 'not_verified' })])).routers.list()
    expect(r.kind === 'ok' && r.view.rows.map((x) => x.integrityTone)).toEqual(['danger', 'neutral'])
  })

  it('a punct pack gets its kind label, comes after mt, and shows with no directions', async () => {
    const r = await build(() => ok([PUNCT, MT, VAD])).routers.list()
    expect(r.kind).toBe('ok')
    if (r.kind !== 'ok') return
    expect(r.view.rows.map((x) => x.packId)).toEqual(['vad-silero', 'mt-envit5', 'punct-en'])
    expect(r.view.rows[2]?.kindText).toBe(MESSAGES.text('packs.kind.punct'))
    expect(CFG.kindTexts.punct).toBe('packs.kind.punct')
  })

  it('every kind of CallResult maps to its ViewResult', async () => {
    expect(await build(() => unreachable).routers.list()).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(await build(() => ok({ nonsense: 1 })).routers.list()).toEqual({ kind: 'contract_violation', message: 'MSG_VIOLATION' })
    expect(await build(() => labelled(401, errorBody('ERR_UNAUTHORIZED'))).routers.list()).toMatchObject({
      kind: 'rejected',
      origin: 'system',
      code: 'ERR_UNAUTHORIZED',
      message: MESSAGES.text((CFG.errorMessages.common?.ERR_UNAUTHORIZED ?? 'result.unreachable') as never),
    })
  })
})

describe('upload (plan P1)', () => {
  const progressOf = (t: ReturnType<typeof build>) => {
    const seen: UploadProgressView[] = []
    t.routers.subscribeUpload((v) => seen.push(v))
    return seen
  }

  it('two phases: "Đang tải lên x%" in steps of ten, then "Đang kiểm và cài gói…", then idle; ok names the pack', async () => {
    const t = build()
    const seen = progressOf(t)
    const pending = t.routers.upload(file('asr-vi.zip'))
    t.upload.progress(250, 1000)
    t.upload.progress(299, 1000)
    t.upload.progress(1000, 1000)
    t.upload.sent()
    t.upload.finish(ok(importResult({ replaced_version: '0.9.0' })))
    const r = await pending
    expect(seen.map((v) => v.phase)).toEqual(['idle', 'uploading', 'uploading', 'uploading', 'uploading', 'installing', 'idle'])
    expect(seen.map((v) => v.text)).toEqual([
      '',
      `${MESSAGES.text(CFG.uploadTexts.uploading)} 0%`,
      `${MESSAGES.text(CFG.uploadTexts.uploading)} 20%`,
      `${MESSAGES.text(CFG.uploadTexts.uploading)} 20%`,
      `${MESSAGES.text(CFG.uploadTexts.uploading)} 100%`,
      MESSAGES.text(CFG.uploadTexts.installing),
      '',
    ])
    expect(seen.map((v) => v.percent)).toEqual([null, 0, 25, 29, 100, null, null])
    expect(r).toEqual({
      kind: 'ok',
      view: { packId: 'asr-vi', version: '1.0.0', text: `${MESSAGES.text(CFG.uploadTexts.installed, { pack: 'asr-vi', version: '1.0.0' })}${MESSAGES.text(CFG.uploadTexts.replaced, { version: '0.9.0' })}` },
    })
    expect(t.changed()).toBe(1)
  })

  it('a listener that subscribes later hears the current progress at once', async () => {
    const t = build()
    const pending = t.routers.upload(file())
    t.upload.progress(1, 2)
    const late: UploadProgressView[] = []
    t.routers.subscribeUpload((v) => late.push(v))
    expect(late[0]?.percent).toBe(50)
    t.upload.finish(ok(importResult()))
    await pending
  })

  it('400 and 422 give the sentence of the code plus the engine details; nothing is announced as changed', async () => {
    for (const [label, code] of [
      [400, 'ERR_VALIDATION'],
      [422, 'ERR_PACK_INVALID'],
    ] as const) {
      const t = build()
      const pending = t.routers.upload(file())
      t.upload.finish(labelled(label, { code, message: 'm', details: 'manifest.json is missing' }))
      const r = await pending
      expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code })
      expect(r.kind === 'rejected' && r.message).toBe(`${MESSAGES.text((CFG.errorMessages.upload?.[code] ?? 'result.unreachable') as never)} manifest.json is missing`)
      expect(t.changed()).toBe(0)
    }
  })

  it('409 (the pack is in use by the running session) says so in its own sentence, not the generic one (plan H7)', async () => {
    const t = build()
    const pending = t.routers.upload(file())
    t.upload.finish(labelled(409, { code: 'ERR_CONFLICT', message: 'm', details: null }))
    const r = await pending
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_CONFLICT' })
    expect(r.kind === 'rejected' && r.message).toBe('Gói này đang được dùng trong phiên dịch. Dừng phiên rồi thử lại.')
    expect(t.changed()).toBe(0)
  })

  it('connection lost half-way -> unreachable, progress back to idle, nothing announced', async () => {
    const t = build()
    const seen = progressOf(t)
    const pending = t.routers.upload(file())
    t.upload.progress(1, 2)
    t.upload.finish(unreachable)
    expect(await pending).toEqual({ kind: 'unreachable', message: 'MSG_UNREACHABLE' })
    expect(seen[seen.length - 1]?.phase).toBe('idle')
    expect(t.changed()).toBe(0)
  })

  it('time-out is the same as unreachable (the transport reports it so)', async () => {
    const t = build()
    const pending = t.routers.upload(file())
    t.upload.finish({ kind: 'unreachable', reason: 'TimeoutError' })
    expect((await pending).kind).toBe('unreachable')
  })

  it('a contract-violating answer is never shown as success', async () => {
    const t = build()
    const pending = t.routers.upload(file())
    t.upload.finish(ok({ pack_id: 'a' }))
    expect((await pending).kind).toBe('contract_violation')
    expect(t.changed()).toBe(0)
  })

  it('a second upload while one runs is refused locally and does not reach the network', async () => {
    const t = build()
    const first = t.routers.upload(file())
    const second = await t.routers.upload(file('other.zip'))
    expect(second).toMatchObject({ kind: 'rejected', code: CFG.busyCode, message: MESSAGES.text(CFG.uploadTexts.busy) })
    expect(t.upload.calls).toHaveLength(1)
    t.upload.finish(ok(importResult()))
    await first
    // and the busy flag is gone afterwards
    const third = t.routers.upload(file('third.zip'))
    expect(t.upload.calls).toHaveLength(2)
    t.upload.finish(ok(importResult()))
    await third
  })

  it('Routers refuse an empty file name before any call', async () => {
    const t = build()
    const r = await t.routers.upload({ fileName: '  ', content: new Blob([]) })
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input', code: 'INPUT_FORMAT', fieldErrors: { fileName: 'IN_required' } })
    expect(t.upload.calls).toHaveLength(0)
  })

  it('the file is not judged here: a name without .zip still goes to the engine (it decides)', async () => {
    const t = build()
    const pending = t.routers.upload(file('pack.bin'))
    expect(t.upload.calls).toHaveLength(1)
    t.upload.finish(labelled(422, errorBody('ERR_PACK_INVALID')))
    await pending
  })
})

describe('remove (plan P2)', () => {
  it('ok: sends the pack id, says so, and announces the change', async () => {
    const t = build(() => ok(null))
    const r = await t.routers.remove({ packId: 'mt-envit5' })
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text(CFG.removeTexts.done, { name: 'mt-envit5' }) } })
    expect(t.http.calls[0]?.body).toEqual({ pack_id: 'mt-envit5' })
    expect(t.changed()).toBe(1)
  })

  it('409 (in use by the session): tells the user to stop the session first; nothing announced', async () => {
    const t = build(() => labelled(409, errorBody('ERR_CONFLICT')))
    const r = await t.routers.remove({ packId: 'x' })
    expect(r).toMatchObject({ kind: 'rejected', code: 'ERR_CONFLICT' })
    expect(r.kind === 'rejected' && r.message).toContain('dừng phiên')
    expect(t.changed()).toBe(0)
  })

  it('404 (gone already): says so AND announces a change so the list is read again', async () => {
    const t = build(() => labelled(404, errorBody('ERR_NOT_FOUND')))
    const r = await t.routers.remove({ packId: 'x' })
    expect(r).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_FOUND' })
    expect(t.changed()).toBe(1)
  })

  it('unreachable and contract_violation; empty id refused in Routers', async () => {
    expect((await build(() => unreachable).routers.remove({ packId: 'x' })).kind).toBe('unreachable')
    expect((await build(() => ok({ x: 1 })).routers.remove({ packId: 'x' })).kind).toBe('ok') // ref none: the body is not looked at
    const t = build()
    expect(await t.routers.remove({ packId: '' })).toMatchObject({ kind: 'rejected', origin: 'input', fieldErrors: { packId: 'IN_required' } })
    expect(t.http.calls).toHaveLength(0)
  })
})

describe('verify (plan P3)', () => {
  it('all ok -> one sentence and a row per pack; the change is announced so directions are rebuilt', async () => {
    const t = build(() => ok([checkReport(), checkReport({ pack_id: 'mt-envit5', files_checked: 9 })]))
    const r = await t.routers.verify()
    expect(r.kind === 'ok' && r.view).toEqual({
      rows: [
        { packId: 'asr-vi', ok: true, text: MESSAGES.text(CFG.verifyTexts.packOk, { checked: 5 }) },
        { packId: 'mt-envit5', ok: true, text: MESSAGES.text(CFG.verifyTexts.packOk, { checked: 9 }) },
      ],
      summaryText: MESSAGES.text(CFG.verifyTexts.allOk),
      allOk: true,
    })
    expect(t.changed()).toBe(1)
  })

  it('a failed pack shows the number of files and the engine reason', async () => {
    const t = build(() => ok([checkReport({ ok: false, files_failed: ['a', 'b'], reason: 'sha256 mismatch' })]))
    const r = await t.routers.verify()
    expect(r.kind === 'ok' && r.view.allOk).toBe(false)
    expect(r.kind === 'ok' && r.view.rows[0]?.text).toBe(`${MESSAGES.text(CFG.verifyTexts.packFailed, { failed: 2 })} sha256 mismatch`)
    expect(r.kind === 'ok' && r.view.summaryText).toBe(MESSAGES.text(CFG.verifyTexts.someFailed, { count: 1 }))
  })

  it('no pack at all is not "all ok"', async () => {
    const r = await build(() => ok([])).routers.verify()
    expect(r.kind === 'ok' && r.view).toEqual({ rows: [], summaryText: MESSAGES.text(CFG.verifyTexts.none), allOk: false })
  })

  it('unreachable / violation; nothing announced when the check did not run', async () => {
    const t = build(() => unreachable)
    expect((await t.routers.verify()).kind).toBe('unreachable')
    expect(t.changed()).toBe(0)
    expect((await build(() => ok(7)).routers.verify()).kind).toBe('contract_violation')
  })
})

describe('licenses (plan P5)', () => {
  it('every field of license_entry reaches the view, including the long text', async () => {
    const r = await build(() => ok([licenseEntry()])).routers.licenses()
    expect(r).toEqual({
      kind: 'ok',
      view: {
        entries: [
          {
            packId: 'asr-vi',
            componentName: 'Zipformer-vi',
            licenseName: 'CC-BY-NC-SA-4.0',
            attributionText: 'Model by the authors.',
            upstreamUrl: 'https://example.org/model',
            licenseText: 'Full license text\nline two',
          },
        ],
      },
    })
  })

  it('failures', async () => {
    expect((await build(() => unreachable).routers.licenses()).kind).toBe('unreachable')
    expect((await build(() => ok([{ pack_id: 'a' }])).routers.licenses()).kind).toBe('contract_violation')
  })
})

describe('Configs', () => {
  it('every error code of every operation has a sentence, walked from the label tables', () => {
    const forOperation: Record<string, string> = {
      listPacks: 'list',
      uploadPack: 'upload',
      importPack: 'import',
      removePack: 'remove',
      verifyPacks: 'verify',
      listLicenses: 'licenses',
    }
    for (const [key, ep] of Object.entries(CFG.endpoints)) {
      for (const code of Object.values(ep.labels)) {
        if (code === 'ok') continue
        const sentence = CFG.errorMessages[forOperation[key] ?? '']?.[code] ?? CFG.errorMessages.common?.[code]
        expect(sentence, `${key} ${code}`).toBeTruthy()
      }
    }
  })
})
