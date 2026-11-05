// Plan U-004 G1-G3: create a diagnostic bundle and save it, with a fake engine and a fake downloader.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createExportDiagnosticsUiAdapters } from '../adapters'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS as CFG } from '../configs'
import { createExportDiagnosticsUiRouters } from '../routers'
import { createExportDiagnosticsUiServices } from '../services'
import { FakeDownloader, FakeHttp, FakeNativePort, MESSAGES, errorBody, labelled, ok, unreachable, sentenceOf } from '../../../shared/tests/fakes'
import type { DownloadTransport, Transport } from '../../../shared/resources'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const bundle = (over: Record<string, unknown> = {}) => ({
  zip_path: 'C:\\Users\\An\\AppData\\Local\\LiveTranslate\\exports\\diagnostics-20261027T091500.zip',
  size_bytes: 123_456,
  files_included: 7,
  ...over,
})

function build(http: (path: string) => Transport = () => ok(bundle()), download?: () => DownloadTransport, native: FakeNativePort = new FakeNativePort()) {
  const fakeHttp = new FakeHttp((c) => http(c.path))
  const downloader = new FakeDownloader(download)
  const adapters = createExportDiagnosticsUiAdapters({ http: fakeHttp, downloader, native }, CFG)
  const routers = createExportDiagnosticsUiRouters(createExportDiagnosticsUiServices(adapters, CFG, MESSAGES))
  return { http: fakeHttp, downloader, native, routers }
}

describe('G2: making the bundle', () => {
  it('sends exactly {target_path: null} and shows the file name, a readable size and the file count', async () => {
    const t = build()
    const r = await t.routers.createBundle()
    expect(t.http.calls).toHaveLength(1)
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/diagnostics/export', body: { target_path: null } })
    expect(Object.keys(t.http.calls[0]?.body as object)).toEqual(['target_path'])
    expect(r).toEqual({
      kind: 'ok',
      view: { fileName: 'diagnostics-20261027T091500.zip', sizeText: `${new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 1 }).format(120.6)} KB`, filesText: '7 tệp' },
    })
  })

  it('never shows the folder the engine keeps the bundle in', async () => {
    const r = await build().routers.createBundle()
    expect(JSON.stringify(r)).not.toContain('AppData')
    expect(JSON.stringify(r)).not.toContain('C:')
  })

  it('reads sizes in KB below 1 MB and in MB above; a path with forward slashes gives the same name', async () => {
    const small = await build(() => ok(bundle({ size_bytes: 2048 }))).routers.createBundle()
    expect(small.kind === 'ok' && small.view.sizeText).toMatch(/KB$/)
    const big = await build(() => ok(bundle({ size_bytes: 5 * 1024 * 1024, zip_path: '/tmp/exports/d.zip' }))).routers.createBundle()
    expect(big).toMatchObject({ kind: 'ok', view: { fileName: 'd.zip' } })
    expect(big.kind === 'ok' && big.view.sizeText).toMatch(/MB$/)
  })

  it('400 gives the engine sentence, with the engine details kept for "Chi tiết kỹ thuật"', async () => {
    const t = build(() => labelled(400, { code: 'ERR_VALIDATION', message: 'm', details: 'target_path: unexpected' }))
    expect(await t.routers.createBundle()).toMatchObject({
      kind: 'rejected',
      code: 'ERR_VALIDATION',
      message: sentenceOf(CFG.errorMessages.ERR_VALIDATION),
      details: 'target_path: unexpected',
    })
  })

  it('unreachable, a timeout and a body that breaks the contract each have their own result', async () => {
    expect(await build(() => unreachable).routers.createBundle()).toEqual({ kind: 'unreachable', message: MESSAGES.unreachable })
    expect(await build(() => ({ kind: 'unreachable', reason: 'AbortError' })).routers.createBundle()).toEqual({
      kind: 'unreachable',
      message: MESSAGES.timedOut,
    })
    for (const bad of [{ zip_path: 'a.zip', size_bytes: 1 }, bundle({ size_bytes: '1' }), bundle({ files_included: 1.5 }), 'zip']) {
      expect((await build(() => ok(bad)).routers.createBundle()).kind).toBe('contract_violation')
    }
  })

  it('extra fields in the answer are dropped', async () => {
    const r = await build(() => ok({ ...bundle(), extra: 1 })).routers.createBundle()
    expect(r.kind).toBe('ok')
  })
})

describe('G3: saving the bundle', () => {
  it('asks for exactly the file name the engine gave, nothing built here, and saves it once', async () => {
    const t = build()
    await t.routers.createBundle()
    const r = await t.routers.download()
    expect(t.downloader.calls).toEqual([
      { path: '/diagnostics/download', query: { file_name: 'diagnostics-20261027T091500.zip' }, fileName: 'diagnostics-20261027T091500.zip', timeoutMs: 120000 },
    ])
    expect(t.downloader.saved).toEqual(['diagnostics-20261027T091500.zip'])
    expect(r).toEqual({ kind: 'ok', view: { text: 'Đã tải diagnostics-20261027T091500.zip về máy.' } })
  })

  it('the token is not known here: it is not in any call this workflow makes', async () => {
    const t = build()
    await t.routers.createBundle()
    await t.routers.download()
    const everything = JSON.stringify([t.downloader.calls, t.http.calls])
    expect(everything.toLowerCase()).not.toContain('token')
  })

  it('404 says the bundle is gone and the engine keeps 5; nothing is saved', async () => {
    const t = build(undefined, () => ({ kind: 'response', label: 404, body: errorBody('ERR_NOT_FOUND') }))
    await t.routers.createBundle()
    const r = await t.routers.download()
    expect(r).toMatchObject({ kind: 'rejected', code: 'ERR_NOT_FOUND', message: 'Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới.' })
    expect(t.downloader.saved).toEqual([])
  })

  it('400, a lost connection, a timeout and an undeclared label save nothing and report each in its own way', async () => {
    const cases: Array<[DownloadTransport, string]> = [
      [{ kind: 'response', label: 400, body: errorBody('ERR_VALIDATION') }, 'rejected'],
      [{ kind: 'unreachable', reason: 'TypeError' }, 'unreachable'],
      [{ kind: 'unreachable', reason: 'AbortError' }, 'unreachable'],
      [{ kind: 'response', label: 418, body: errorBody('ERR_INTERNAL') }, 'contract_violation'],
      [{ kind: 'response', label: 404, body: { not: 'an error body' } }, 'contract_violation'],
    ]
    for (const [answer, kind] of cases) {
      const t = build(undefined, () => answer)
      await t.routers.createBundle()
      expect((await t.routers.download()).kind).toBe(kind)
      expect(t.downloader.saved).toEqual([])
    }
  })

  it('saving before any bundle was made is refused locally', async () => {
    const t = build()
    const r = await t.routers.download()
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input' })
    expect(t.downloader.calls).toEqual([])
  })

  it('a failed second bundle keeps the first one downloadable', async () => {
    let n = 0
    const t = build(() => (n++ === 0 ? ok(bundle()) : labelled(400, errorBody('ERR_VALIDATION'))))
    await t.routers.createBundle()
    expect((await t.routers.createBundle()).kind).toBe('rejected')
    expect((await t.routers.download()).kind).toBe('ok')
  })
})

describe('G1: what the page says about the bundle', () => {
  it('says what is in it, that there is no audio and no recognised text, and that it stays on this machine', () => {
    const e = CFG.explanation
    const say = (key: Parameters<typeof MESSAGES.text>[0]) => MESSAGES.text(key)
    expect(say(e.contents)).toContain('nhật ký')
    expect(say(e.contents)).toContain('cài đặt')
    expect(say(e.noAudio)).toContain('không có âm thanh')
    expect(say(e.noText)).toContain('không có chữ nhận dạng')
    expect(say(e.local)).toContain('trên máy này')
  })
})
