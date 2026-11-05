// Plan U-005 Viec 2.2: in the application window a Windows dialog picks where to save and POST /diagnostics/export writes there.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createExportDiagnosticsUiAdapters } from '../adapters'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS as CFG } from '../configs'
import { createExportDiagnosticsUiRouters } from '../routers'
import { createExportDiagnosticsUiServices } from '../services'
import { FakeDownloader, FakeHttp, FakeNativePort, MESSAGES, errorBody, labelled, ok, sentenceOf } from '../../../shared/tests/fakes'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const bundle = (path: string) => ({ zip_path: path, size_bytes: 2048, files_included: 6 })
const MADE = 'C:\\ProgramData\\exports\\diagnostics-20261031T100000.zip'

function build(native: FakeNativePort, chosen = 'D:\\Reports\\my-bundle.zip') {
  const http = new FakeHttp((c) => {
    const target = (c.body as { target_path: string | null }).target_path
    return ok(bundle(target ?? MADE)) // the engine answers with where it wrote
  })
  const downloader = new FakeDownloader()
  const adapters = createExportDiagnosticsUiAdapters({ http, downloader, native }, CFG)
  const routers = createExportDiagnosticsUiRouters(createExportDiagnosticsUiServices(adapters, CFG, MESSAGES))
  if (native.savePath.kind === 'path') native.savePath = { kind: 'path', path: chosen }
  return { http, downloader, native, routers }
}

describe('with the bridge: the dialog decides where the bundle goes', () => {
  it('suggests the engine file name, then exports to the chosen path and says it was saved (name only)', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'path', path: 'x' }))
    await t.routers.createBundle()
    const r = await t.routers.download()
    expect(t.native.picks).toEqual(['save:diagnostics-20261031T100000.zip'])
    expect(t.http.calls).toHaveLength(2)
    expect(t.http.calls[1]?.body).toEqual({ target_path: 'D:\\Reports\\my-bundle.zip' })
    expect(Object.keys(t.http.calls[1]?.body as object)).toEqual(['target_path'])
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text('support.saved', { file: 'my-bundle.zip' }) } })
    expect(JSON.stringify(r)).not.toContain('Reports')
    expect(t.downloader.calls).toEqual([])
  })

  it('closing the dialog is not an error: a null view, and the engine is not asked to write anything', async () => {
    const t = build(new FakeNativePort(true))
    await t.routers.createBundle()
    expect(await t.routers.download()).toEqual({ kind: 'ok', view: null })
    expect(t.http.calls).toHaveLength(1)
    expect(t.downloader.calls).toEqual([])
  })

  it('a dialog that could not open: its sentence, nothing written', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'failed', message: 'DIALOG_SENTENCE' }))
    await t.routers.createBundle()
    expect(await t.routers.download()).toEqual({ kind: 'rejected', origin: 'system', code: CFG.nativeFailedCode, message: 'DIALOG_SENTENCE', fieldErrors: {} })
    expect(t.http.calls).toHaveLength(1)
  })

  it('the engine refusing the place (400) is shown with the layer sentence', async () => {
    const native = new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'path', path: 'Z:\\nope.zip' })
    const http = new FakeHttp((c) => ((c.body as { target_path: string | null }).target_path === null ? ok(bundle(MADE)) : labelled(400, errorBody('ERR_VALIDATION'))))
    const adapters = createExportDiagnosticsUiAdapters({ http, downloader: new FakeDownloader(), native }, CFG)
    const routers = createExportDiagnosticsUiRouters(createExportDiagnosticsUiServices(adapters, CFG, MESSAGES))
    await routers.createBundle()
    expect(await routers.download()).toMatchObject({ kind: 'rejected', code: 'ERR_VALIDATION', message: sentenceOf(CFG.errorMessages.ERR_VALIDATION) })
  })

  it('before any bundle was made there is nothing to save: refused, the dialog is not opened', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'path', path: 'x' }))
    expect(await t.routers.download()).toMatchObject({ kind: 'rejected', origin: 'input' })
    expect(t.native.picks).toEqual([])
  })
})

describe('without the bridge (a browser): the old download path is untouched', () => {
  it('fetches and saves through the downloader, never opens a dialog, never exports a second time', async () => {
    const t = build(new FakeNativePort(false, { kind: 'path', path: 'x' }, { kind: 'path', path: 'x' }))
    await t.routers.createBundle()
    const r = await t.routers.download()
    expect(t.native.picks).toEqual([])
    expect(t.downloader.saved).toEqual(['diagnostics-20261031T100000.zip'])
    expect(t.http.calls).toHaveLength(1)
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text('support.downloaded', { file: 'diagnostics-20261031T100000.zip' }) } })
  })

  it('the bridge appearing later switches the very next save to the dialog (availability is not remembered)', async () => {
    const native = new FakeNativePort(false, { kind: 'cancelled' }, { kind: 'cancelled' })
    const t = build(native)
    await t.routers.createBundle()
    await t.routers.download()
    expect(t.downloader.saved).toHaveLength(1)
    native.available = true
    await t.routers.download()
    expect(t.downloader.saved).toHaveLength(1)
    expect(native.picks).toEqual(['save:diagnostics-20261031T100000.zip'])
  })
})
