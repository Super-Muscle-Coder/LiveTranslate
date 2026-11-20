// ===WCA-CHECKPOINT-START===
// workflow: native_dialogs_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: native_dialogs_ui-EXP-001
//     content: >
//       The bridge of the application window (window.pywebview.api) appears AFTER the page loaded (event pywebviewready), so
//       nothing here remembers "there is no bridge": isAvailable() is asked again at every use, and subscribe() tells a screen
//       that shows a web control now when it can switch to the dialog. In a browser the bridge never appears and the old
//       upload / download / link paths stay (one source, two paths; no build flag, no User-Agent).
//   - id: native_dialogs_ui-EXP-002
//     content: >
//       Cancelling a dialog ({path: null}) is an ok answer with path null; callers go back quietly. A bridge error comes back
//       as a returned object with a `code` (not an exception); the sentence shown is always this workflow's own, never the
//       bridge's `message` (it may hold a path or English text). A bridge answering a code other than ERR_INTERNAL (for
//       example ERR_VALIDATION, which the contract does not list for these entries) is a contract violation, shown with the
//       same friendly sentence.
//
//   - id: logic-workflows-native_dialogs_ui-services-EXP-U007a
//     content: >
//       U-007a: the two operation sentences are dictionary keys (messages.text).
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [native_dialogs_ui-EV-001]
//       2026-10-31, `npm run check` three times in a row (Node/npm of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 57 files, 1027 tests passed each run (944 before + 83 new), exit 0. This workflow: 23 logic tests + 7 contract conformance (addresses, labels, input literals against api_contract.yaml);
//       createNativeChannel 10 tests in scaffold_ui (a fake global `pywebview`, the event pywebviewready).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-31
//   - claim: >
//       [native_dialogs_ui-EV-002]
//       Bite evidence (a temporary edit each, restored, whole suite run): 12 of 12 caught - a cancelled dialog treated as a failure, the dialog used without a bridge, availability read once (no subscription), an extra field in POST /packs/import, the bridge's own message shown, a cancelled save treated as saved, the dialog used by diagnostics without a bridge, the mic guide always a link, a thrown bridge treated as ok, a returned error object treated as ok, a wrong path sent on, a wrong settings target.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [native_dialogs_ui-EV-003]
//       NOT run for real: the dialogs of Windows in the application window (cua so pywebview). Everything above uses a fake bridge.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//
// NOTES:
//   - content: >
//       The bridge function is called with ONE positional argument (pick_save_path(suggested_name), open_system_settings(target)),
//       as pywebview passes JS arguments. Whether the Python side declares exactly those parameters was not read (engine is
//       outside this lane); the real application window decides.
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE } from '../../shared/results'
import type { CallResult, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { NativeDialogsUiAdapters } from './adapters'
import type { NativeDialogsUiConfigs } from './configs'
import type { PathReply, PickedPathView, SettingsOpenedView } from './entities'

export function createNativeDialogsUiServices(adapters: NativeDialogsUiAdapters, cfg: NativeDialogsUiConfigs, messages: ResultMessages) {
  // Whatever went wrong, the person gets the sentence of the operation: the engine is not involved, so the layer's sentence
  // about "no connection to the engine" would be wrong here.
  function failureOf(sentence: string, r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return { kind: 'rejected', origin: 'system', code: r.error.code, message: sentence, fieldErrors: {} }
      case 'unreachable':
        return { kind: 'unreachable', message: sentence }
      case 'contract_violation':
        return { kind: 'contract_violation', message: sentence }
      default:
        return assertNever(r)
    }
  }

  function pathView(r: CallResult<PathReply>): ViewResult<PickedPathView> {
    if (r.kind !== 'ok') return failureOf(messages.text(cfg.dialogFailedText), r)
    return { kind: 'ok', view: { path: r.data.path } }
  }

  return {
    isAvailable(): boolean {
      return adapters.isAvailable()
    },

    subscribe(listener: () => void): () => void {
      return adapters.subscribe(listener)
    },

    async pickPackArchive(): Promise<ViewResult<PickedPathView>> {
      return pathView(await adapters.pickPackArchive())
    },

    async pickSavePath(suggestedName: string): Promise<ViewResult<PickedPathView>> {
      return pathView(await adapters.pickSavePath({ suggested_name: suggestedName }))
    },

    async openMicrophoneSettings(): Promise<ViewResult<SettingsOpenedView>> {
      const r = await adapters.openSystemSettings({ target: cfg.microphonePrivacyTarget })
      if (r.kind !== 'ok') return failureOf(messages.text(cfg.settingsFailedText), r)
      return { kind: 'ok', view: { opened: true } }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type NativeDialogsUiServices = ReturnType<typeof createNativeDialogsUiServices>
