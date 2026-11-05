// U-006b R4 (open_items B4): "Lưu tệp báo lỗi…" is ONE action and sends ONE POST /diagnostics/export per call, in both paths.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createExportDiagnosticsUiAdapters } from '../adapters'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS as CFG } from '../configs'
import { createExportDiagnosticsUiRouters } from '../routers'
import { createExportDiagnosticsUiServices } from '../services'
import { FakeDownloader, FakeHttp, FakeNativePort, MESSAGES, errorBody, labelled, ok, unreachable, sentenceOf } from '../../../shared/tests/fakes'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const MADE = 'C:\\ProgramData\\exports\\diagnostics-20261101T100000.zip'
const bundle = (path: string) => ({ zip_path: path, size_bytes: 2048, files_included: 6 })

function build(native: FakeNativePort, handler?: ConstructorParameters<typeof FakeHttp>[0]) {
  const http = new FakeHttp(handler ?? ((c) => ok(bundle((c.body as { target_path: string | null }).target_path ?? MADE))))
  const downloader = new FakeDownloader()
  const adapters = createExportDiagnosticsUiAdapters({ http, downloader, native }, CFG)
  const routers = createExportDiagnosticsUiRouters(createExportDiagnosticsUiServices(adapters, CFG, MESSAGES))
  const posts = () => http.calls.filter((c) => c.method === 'POST' && c.path === '/diagnostics/export')
  return { http, downloader, native, routers, posts }
}

describe('the browser (no bridge)', () => {
  it('ONE export with target_path null, then the download of the file the engine named; says the name', async () => {
    const t = build(new FakeNativePort(false))
    const r = await t.routers.exportAndSave()
    expect(t.posts()).toHaveLength(1)
    expect(t.posts()[0]?.body).toEqual({ target_path: null })
    expect(t.downloader.calls).toHaveLength(1)
    expect(t.downloader.saved).toEqual(['diagnostics-20261101T100000.zip'])
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text('support.downloaded', { file: 'diagnostics-20261101T100000.zip' }) } })
    expect(JSON.stringify(r)).not.toContain('ProgramData')
  })

  it('two presses are two exports, one each', async () => {
    const t = build(new FakeNativePort(false))
    await t.routers.exportAndSave()
    await t.routers.exportAndSave()
    expect(t.posts()).toHaveLength(2)
  })

  it('an engine refusal of the export is a sentence and nothing is downloaded', async () => {
    const t = build(new FakeNativePort(false), () => labelled(400, errorBody('ERR_VALIDATION')))
    expect(await t.routers.exportAndSave()).toMatchObject({ kind: 'rejected', message: sentenceOf(CFG.errorMessages.ERR_VALIDATION) })
    expect(t.downloader.calls).toEqual([])
  })

  it('an unreachable engine is the unreachable sentence', async () => {
    const t = build(new FakeNativePort(false), () => unreachable)
    expect((await t.routers.exportAndSave()).kind).toBe('unreachable')
    expect(t.downloader.calls).toEqual([])
  })

  it('a download that fails is a sentence, not "saved"', async () => {
    const t = build(new FakeNativePort(false))
    t.downloader.handler = () => labelled(404, errorBody('ERR_NOT_FOUND'))
    const r = await t.routers.exportAndSave()
    expect(r).toMatchObject({ kind: 'rejected', message: sentenceOf(CFG.errorMessages.ERR_NOT_FOUND) })
    expect(t.downloader.saved).toEqual([])
  })
})

describe('the application window (bridge present)', () => {
  it('the dialog first (suggesting the file name of the configuration), then ONE export to the chosen path; says the name only', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'path', path: 'D:\\Reports\\bao-loi.zip' }))
    const r = await t.routers.exportAndSave()
    expect(t.native.picks).toEqual([`save:${CFG.suggestedFileName}`])
    expect(t.posts()).toHaveLength(1)
    expect(t.posts()[0]?.body).toEqual({ target_path: 'D:\\Reports\\bao-loi.zip' })
    expect(r).toEqual({ kind: 'ok', view: { text: MESSAGES.text('support.saved', { file: 'bao-loi.zip' }) } })
    expect(JSON.stringify(r)).not.toContain('Reports')
    expect(t.downloader.calls).toEqual([])
  })

  it('closing the dialog is not an error and nothing is exported', async () => {
    const t = build(new FakeNativePort(true))
    expect(await t.routers.exportAndSave()).toEqual({ kind: 'ok', view: null })
    expect(t.http.calls).toHaveLength(0)
  })

  it('a dialog that could not open: its sentence, nothing exported', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'failed', message: 'DIALOG_SENTENCE' }))
    expect(await t.routers.exportAndSave()).toEqual({ kind: 'rejected', origin: 'system', code: CFG.nativeFailedCode, message: 'DIALOG_SENTENCE', fieldErrors: {} })
    expect(t.http.calls).toHaveLength(0)
  })

  it('the engine refusing the place (400) is a sentence; still one export', async () => {
    const t = build(new FakeNativePort(true, { kind: 'cancelled' }, { kind: 'path', path: 'Z:\\no.zip' }), () => labelled(400, errorBody('ERR_VALIDATION')))
    expect(await t.routers.exportAndSave()).toMatchObject({ kind: 'rejected', message: sentenceOf(CFG.errorMessages.ERR_VALIDATION) })
    expect(t.posts()).toHaveLength(1)
  })

  it('the bridge appearing late is seen at the moment of the press (it is read each time)', async () => {
    const native = new FakeNativePort(false, { kind: 'cancelled' }, { kind: 'path', path: 'D:\\x.zip' })
    const t = build(native)
    await t.routers.exportAndSave()
    expect(t.downloader.calls).toHaveLength(1)
    native.available = true
    await t.routers.exportAndSave()
    expect(t.native.picks).toEqual([`save:${CFG.suggestedFileName}`])
  })
})

describe('what the card says about the contents (only what the contract says)', () => {
  const t = build(new FakeNativePort(false))

  it('says no audio; says text is there only if the session recorded text', () => {
    const normal = t.routers.supportText(false)
    expect(normal).toContain('Không có âm thanh')
    expect(normal).toMatch(/chỉ có nếu đã bật ghi chữ/)
    expect(normal).not.toMatch(/không có (lời nói|chữ)/i) // no flat denial that the contract does not make
  })

  it('while recording is on it says the file may hold the words and the translation', () => {
    const recording = t.routers.supportText(true)
    expect(recording).toContain('Không có âm thanh')
    expect(recording).toMatch(/có thể chứa lời nói và bản dịch/)
  })
})
