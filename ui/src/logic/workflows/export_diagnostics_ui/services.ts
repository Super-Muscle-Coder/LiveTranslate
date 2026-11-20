// ===WCA-CHECKPOINT-START===
// workflow: export_diagnostics_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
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
//   - id: export_diagnostics_ui-EXP-003
//     content: >
//       U-005: in the application window (bridge present) "Tải về máy" asks a Windows dialog where to save (suggesting the
//       engine's file name) and sends POST /diagnostics/export {target_path} again, so the engine writes a second copy at the
//       chosen place; the bundle made by the first button stays in the engine's folder. Closing the dialog is an ok result with
//       view null. The text says only the file name that was written, never the folder.
//
//   - id: export_diagnostics_ui-EXP-004
//     content: >
//       U-006b R4 (open_items B4): exportAndSave is the single action behind "Lưu tệp báo lỗi…" and sends ONE POST /diagnostics/export
//       per call (the old two-step page sent a second one in the application window). The wording of supportText is limited to what
//       data_schema export_diagnostics says: no audio, no text unless the session was in measurement mode. The older explanation
//       line "engine đã xóa chúng khi đóng gói" (hidden Diagnostics page) is NOT in the contract text; left as it was.
//
//   - id: logic-workflows-export_diagnostics_ui-services-EXP-U007a
//     content: >
//       U-007a: only the sentences the Settings page reaches (support text, saved/downloaded, the two overrides) are dictionary keys; the Diagnostics page (hidden) keeps its Vietnamese Configs.
//   - id: export_diagnostics_ui-EXP-U007b
//     content: >
//       U-007b: the explanation lines and the file count are dictionary keys; the size of the file is formatted for the interface language of the moment.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [export_diagnostics_ui-EV-002]
//       2026-11-01 (U-006b), `npm run check` x3 exit 0 (Node of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 67 files, 1177 tests each run (baseline at the start of U-006b: 61 files, 1098). export_and_save.test.ts 12: one POST per call in both paths (counted), cancel = ok null, a refusal is a sentence. Not run: the real dialog of Windows.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
//   - claim: >
//       [export_diagnostics_ui-EV-001]
//       2026-10-27: 20 logic tests (+ 8 downloader tests in scaffold_ui, 16 Main-level in src/tests/main_u004.test.tsx). Real
//       engine (web mode, data root in a temp folder, Chromium pane): bundle made (diagnostics-...zip, 2,1 KB, 6 files: five
//       logs and settings.json, no audio), GET /diagnostics/download answered 200 with the token only in the query, the page
//       said "Đã tải ... về máy.". Bite: token in the call, a direct <a href> - caught.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-27
//
// NOTES:
//   - content: >
//       U-005 evidence: 2026-10-31, `npm run check` three times in a row (Node/npm of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 57 files, 1027 tests passed each run (944 before + 83 new), exit 0. save dialog: 7 logic tests, 4 screen tests, 2 through Main with a fake bridge.
//     written_at: 2026-10-31
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForErrorKey, systemRejection, unreachableMessage } from '../../shared/results'
import type { CallResult, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { ExportDiagnosticsUiAdapters } from './adapters'
import type { ExportDiagnosticsUiConfigs } from './configs'
import type { BundleView, DiagnosticBundle, DownloadView, ExplanationView } from './entities'

export function createExportDiagnosticsUiServices(
  adapters: ExportDiagnosticsUiAdapters,
  cfg: ExportDiagnosticsUiConfigs,
  messages: ResultMessages,
) {
  const sizes = {
    format: (value: number): string =>
      new Intl.NumberFormat(cfg.displayLocales[messages.language()] ?? cfg.displayLocales.vi, {
        minimumFractionDigits: cfg.sizeFractionDigits,
        maximumFractionDigits: cfg.sizeFractionDigits,
      }).format(value),
  }
  let fileName: string | null = null

  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return systemRejection(r.error, sentenceForErrorKey(r.error.code, cfg.errorMessages, messages))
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
    return { fileName: name, sizeText: sizeText(bundle.size_bytes), filesText: messages.text(cfg.filesText, { count: bundle.files_included }) }
  }

  // Fixed function for Routers: Routers detect, Services choose the words.
  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  return {
    explanation(): ExplanationView {
      const e = cfg.explanation
      return { lines: [e.contents, e.noAudio, e.noText, e.local].map((key) => messages.text(key)) }
    },

    async createBundle(): Promise<ViewResult<BundleView>> {
      const made = await adapters.exportBundle(cfg.exportRequest)
      if (made.kind !== 'ok') return failureOf(made)
      const name = lastPart(made.data.zip_path)
      if (name === '') return { kind: 'contract_violation', message: messages.contractViolation }
      fileName = name
      return { kind: 'ok', view: bundleView(made.data, name) }
    },

    // Saves the bundle made last. The name is the engine's own; there is nothing to type. In the application window the
    // person picks the place in the dialog of Windows and the engine writes the bundle there (target_path); in a browser the
    // file is fetched and saved by the browser. Closing the dialog is not an error: the view is null and nothing changed.
    async download(): Promise<ViewResult<DownloadView | null>> {
      if (fileName === null) return rejectInput({ bundle: 'required' })
      const name = fileName
      if (adapters.nativeAvailable()) {
        const picked = await adapters.pickSavePath(name)
        if (picked.kind === 'cancelled') return { kind: 'ok', view: null }
        if (picked.kind === 'failed') {
          return { kind: 'rejected', origin: 'system', code: cfg.nativeFailedCode, message: picked.message, fieldErrors: {} }
        }
        const made = await adapters.exportBundle({ target_path: picked.path })
        if (made.kind !== 'ok') return failureOf(made)
        return { kind: 'ok', view: { text: messages.text(cfg.savedTextKey, { file: lastPart(made.data.zip_path) || name }) } }
      }
      const done = await adapters.downloadBundle({ file_name: name })
      if (done.kind !== 'ok') return failureOf(done)
      return { kind: 'ok', view: { text: messages.text(cfg.downloadedTextKey, { file: name }) } }
    },

    // U-006b R4: ONE action for the "Lưu tệp báo lỗi…" button: exactly ONE POST /diagnostics/export per call, in both paths.
    // Application window: the Windows dialog first, then the POST with the chosen place. Browser: the POST (the engine keeps
    // the bundle in its folder), then the download of that bundle. Closing the dialog is an ok result with a null view.
    async exportAndSave(): Promise<ViewResult<DownloadView | null>> {
      if (adapters.nativeAvailable()) {
        const picked = await adapters.pickSavePath(cfg.suggestedFileName)
        if (picked.kind === 'cancelled') return { kind: 'ok', view: null }
        if (picked.kind === 'failed') {
          return { kind: 'rejected', origin: 'system', code: cfg.nativeFailedCode, message: picked.message, fieldErrors: {} }
        }
        const made = await adapters.exportBundle({ target_path: picked.path })
        if (made.kind !== 'ok') return failureOf(made)
        return { kind: 'ok', view: { text: messages.text(cfg.savedTextKey, { file: lastPart(made.data.zip_path) || lastPart(picked.path) }) } }
      }
      const made = await adapters.exportBundle(cfg.exportRequest)
      if (made.kind !== 'ok') return failureOf(made)
      const name = lastPart(made.data.zip_path)
      if (name === '') return { kind: 'contract_violation', message: messages.contractViolation }
      const done = await adapters.downloadBundle({ file_name: name })
      if (done.kind !== 'ok') return failureOf(done)
      return { kind: 'ok', view: { text: messages.text(cfg.downloadedTextKey, { file: name }) } }
    },

    // The sentence under "Gửi báo lỗi": true while measurement mode is on (the bundle may then hold recognised text).
    supportText(recordingText: boolean): string {
      return messages.text(recordingText ? cfg.supportTexts.recordingText : cfg.supportTexts.normal)
    },

    rejectInput,
  }
}

export type ExportDiagnosticsUiServices = ReturnType<typeof createExportDiagnosticsUiServices>
