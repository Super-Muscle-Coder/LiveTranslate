// ===WCA-CHECKPOINT-START===
// workflow: export_diagnostics_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-10-27#U004
// last_updated_at: 2026-10-27T09:00:00+07:00
//
// EXPERIENCES:
//   - id: export_diagnostics_ui-EXP-001
//     content: >
//       The file name used for the download is exactly the last part of the zip_path the engine answered (plan G2/G3): it
//       is never built here. It is kept inside Services, so the screen cannot ask for another name. The token for
//       GET /diagnostics/download is added by the platform downloader (scaffold_ui) at the moment of the fetch; this
//       workflow never sees it, so it cannot reach state, the page or the console.
//   - id: export_diagnostics_ui-EXP-002
//     content: >
//       The download is a fetch to a Blob saved through a temporary link. A plain link to the engine would save the JSON
//       error body as a file when the bundle is gone (404); with fetch the status is read first and nothing is saved on an
//       error.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: export_diagnostics_ui-EV-001
//     content: >
//       2026-10-27: 20 logic tests (+ 8 downloader tests in scaffold_ui, 16 Main-level in src/tests/main_u004.test.tsx). Real
//       engine (web mode, data root in a temp folder, Chromium pane): bundle made (diagnostics-...zip, 2,1 KB, 6 files: five
//       logs and settings.json, no audio), GET /diagnostics/download answered 200 with the token only in the query, the page
//       said "Đã tải ... về máy.". Bite: token in the call, a direct <a href> - caught.
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForError, systemRejection, unreachableMessage } from '../../shared/results'
import type { CallResult, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { ExportDiagnosticsUiAdapters } from './adapters'
import type { ExportDiagnosticsUiConfigs } from './configs'
import type { BundleView, DiagnosticBundle, DownloadView, ExplanationView } from './entities'

export function createExportDiagnosticsUiServices(
  adapters: ExportDiagnosticsUiAdapters,
  cfg: ExportDiagnosticsUiConfigs,
  messages: ResultMessages,
) {
  const sizes = new Intl.NumberFormat(cfg.displayLocale, {
    minimumFractionDigits: cfg.sizeFractionDigits,
    maximumFractionDigits: cfg.sizeFractionDigits,
  })
  let fileName: string | null = null

  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return systemRejection(r.error, sentenceForError(r.error.code, cfg.errorMessages, messages))
      case 'unreachable':
        return { kind: 'unreachable', message: unreachableMessage(r.reason, messages) }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  function sizeText(bytes: number): string {
    const kilobytes = bytes / cfg.bytesPerKilobyte
    if (kilobytes < cfg.kilobytesPerMegabyte) return `${sizes.format(kilobytes)} ${cfg.units.kilobyte}`
    return `${sizes.format(kilobytes / cfg.kilobytesPerMegabyte)} ${cfg.units.megabyte}`
  }

  // The last part of the path only: the screen never shows where on the disk the engine keeps the bundle.
  function lastPart(path: string): string {
    const parts = path.split(cfg.pathSeparators)
    return parts[parts.length - 1] ?? path
  }

  function bundleView(bundle: DiagnosticBundle, name: string): BundleView {
    return { fileName: name, sizeText: sizeText(bundle.size_bytes), filesText: cfg.filesText(bundle.files_included) }
  }

  // Fixed function for Routers: Routers detect, Services choose the words.
  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  return {
    explanation(): ExplanationView {
      const e = cfg.explanation
      return { lines: [e.contents, e.noAudio, e.noText, e.local] }
    },

    async createBundle(): Promise<ViewResult<BundleView>> {
      const made = await adapters.exportBundle(cfg.exportRequest)
      if (made.kind !== 'ok') return failureOf(made)
      const name = lastPart(made.data.zip_path)
      if (name === '') return { kind: 'contract_violation', message: messages.contractViolation }
      fileName = name
      return { kind: 'ok', view: bundleView(made.data, name) }
    },

    // Saves the bundle made last. The name is the engine's own; there is nothing to type.
    async download(): Promise<ViewResult<DownloadView>> {
      if (fileName === null) return rejectInput({ bundle: 'required' })
      const name = fileName
      const done = await adapters.downloadBundle({ file_name: name })
      if (done.kind !== 'ok') return failureOf(done)
      return { kind: 'ok', view: { text: cfg.downloadedText(name) } }
    },

    rejectInput,
  }
}

export type ExportDiagnosticsUiServices = ReturnType<typeof createExportDiagnosticsUiServices>
