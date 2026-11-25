// ===WCA-CHECKPOINT-START===
// workflow: manage_packs_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-22#U018
// last_updated_at: 2026-11-22T08:27:40+07:00
//
// EXPERIENCES:
//   - id: manage_packs_ui-EXP-001
//     content: >
//       Upload has two phases the user can tell apart: "Đang tải lên x%" while the body goes out (XMLHttpRequest progress,
//       via the upload resource) and "Đang kiểm và cài gói…" once the whole body is sent and the engine checks SHA-256 and
//       unpacks (timeout 600 s). The written percentage moves in steps of progressTextStep so the live region is not flooded;
//       the number itself (percent) moves continuously for the bar.
//   - id: manage_packs_ui-EXP-002
//     content: >
//       Adding, removing (and 404 on removing) and checking a pack announce "packs changed" through the signal resource Main
//       wired in (R2). choose_session listens and rebuilds the direction list; this workflow never imports it. The machine
//       profile may no longer match the pack set (pack_fingerprint): the interface does NOT measure the machine again; the
//       next session start answers 503 and choose_session's own retry (ensureProfile, then start again) handles it.
//   - id: manage_packs_ui-EXP-003
//     content: >
//       Error details from the engine (error_body.details) are appended to the sentence of the code: for 400/422 on upload
//       they say what was wrong with the file. They are engine text about the file, not recognised or translated text.
//   - id: manage_packs_ui-EXP-004
//     content: >
//       Only one upload at a time: a second call while one runs answers a local 'BUSY' rejection, so two uploads cannot
//       interleave their progress.
//   - id: manage_packs_ui-EXP-005
//     content: >
//       U-005: in the application window (bridge present) the same button "Thêm gói" asks a Windows dialog for the archive and
//       sends POST /packs/import {archive_path} (import_order) instead of uploading the file. The dialog comes in through a
//       port (NativeDialogsPort) that Main wires (R2). Closing the dialog is an ok result with view null: the screen goes
//       back quietly (no alert, no list re-read). The busy guard covers the dialog too. Result text and errors are the
//       upload's (the `import` table in Configs repeats the upload sentences and adds 404 for a path that is gone).
//   - id: manage_packs_ui-EXP-U018
//     content: >
//       U-018 (22/11/2026, contract 2.6.0): PackKind gained 'punct' and EngineType 'onnx_token_classifier' (entities.ts; the adapter
//       lists PACK_KINDS / ENGINE_TYPES; Configs kindOrder puts punct last and kindTexts maps it to packs.kind.punct, "Dấu câu" /
//       "Punctuation"). Services did not change: a punct pack has empty directions and shows like any other row. An unknown kind or
//       engine_type is still a contract violation. Proof: results/ui/u018_report.md.
//   - id: manage_packs_ui-EXP-U007b
//     content: >
//       U-007b: every sentence is a dictionary key (packs.*) read through messages.text() with {placeholders}; language names come from the translator;
//       sizes follow the interface language. The page is shown in Settings > Advanced (closed, built only when opened).
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [manage_packs_ui-EV-004]
//       2026-10-31, `npm run check` three times in a row (Node/npm of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 57 files, 1027 tests passed each run (944 before + 83 new), exit 0. importFromDialog: 11 tests; packs page with and without the bridge, and with the bridge appearing late: 6 tests;
//       through Main with a fake `pywebview`: 8 tests (src/tests/main_u005.test.tsx).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-31
//   - claim: >
//       [manage_packs_ui-EV-001]
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. This workflow: adapters 26, services/routers 24, contract conformance 15 (entities and five endpoints against
//       the YAML, pack_upload parts); packs page 29.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [manage_packs_ui-EV-002]
//       Real engine (--mode web, empty data root) + built ui/dist in the built-in browser, through a test-only proxy (see main
//       NOTES): the four real packs uploaded through the interface. Time from handing the file to the page to "Đã cài gói": vad-silero
//       under 6 s polled (645 KB), asr-vi-zipformer 1.4 s (77 MB), mt-envit5 3.1 s (278 MB), asr-en-parakeet 11.0 s (661 MB); stages
//       "Đang tải lên 0%..90%" then "Đang kiểm và cài gói…" seen on each. "Kiểm tra gói": 1.8 s, all four "Toàn vẹn". Remove mt-envit5:
//       the question showed the focus on "Giữ lại", Escape closed it, "Gỡ gói" removed it and the set-up page then had two
//       directions (both "Chỉ phụ đề"); uploaded again: four directions. Licences: four sections; mt-envit5 opened with attribution,
//       "Nguồn: https://huggingface.co/..." as plain text (0 links) and a 3403-character focusable text box.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [manage_packs_ui-EV-003]
//       Bite evidence (a temporary edit each, restored; whole suite run): the upload without the busy guard, a successful upload
//       or verify not announcing the change, the 404 on remove not reading the list again, remove without the question, the
//       consequence sentence dropped from the question, licence text dropped, remove buttons enabled during an upload, the
//       token in the upload URL, an XMLHttpRequest inside the logic zone (eslint) - all caught.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [manage_packs_ui-EV-U018]
//       U-018: a punct pack (engine onnx_token_classifier, no directions) is read by listPacks, shown with its kind label, sorted after mt; an engine_type outside the list is a contract violation.
//     how: >
//       `npm test` in ui/ (whole suite, once), then a bite: 'punct' removed from PACK_KINDS in manage_packs_ui/adapters.ts, restored after.
//     result: >
//       98 files, 1623 tests passed (1620 before U-018 + 3 new), exit 0. With the bite the 2 new punct tests (adapter, services) failed.
//     recorded_at: 2026-11-22T08:27:40+07:00
//
// NOTES:
//   - content: >
//       Not run for real: a 409 (pack in use by a running session) and a 422 (not a pack) from the real engine; both are proved
//       against the contract shapes in tests only. Connection lost half-way through an upload: tests only.
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForError } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { TextKey } from '../../shared/i18n/translator'
import type { ManagePacksUiAdapters } from './adapters'
import type { ManagePacksUiConfigs } from './configs'
import type {
  InstalledPack,
  LicenseListView,
  PackCheckReport,
  PackListView,
  PackRowView,
  RemoveDoneView,
  RemoveDraft,
  UploadDoneView,
  UploadDraft,
  UploadProgressView,
  VerifyView,
} from './entities'

export type PackOperation = 'common' | 'upload' | 'import' | 'remove' | 'list' | 'verify' | 'licenses'

export function createManagePacksUiServices(adapters: ManagePacksUiAdapters, cfg: ManagePacksUiConfigs, messages: ResultMessages) {
  // the number format follows the interface language of the moment
  const numbers = {
    format: (value: number): string =>
      new Intl.NumberFormat(cfg.displayLocales[messages.language()] ?? cfg.displayLocales.vi, {
        minimumFractionDigits: 0,
        maximumFractionDigits: cfg.sizeFractionDigits,
      }).format(value),
  }

  const idle: UploadProgressView = { phase: 'idle', percent: null, text: '' }
  let uploading = false

  // ---- integrity state of the packs, kept for the whole life of the page (U-020) ----
  // A pack with an entry here shows that entry. A pack without one follows the last sweep: checking while the sweep runs, "could not
  // check" when it failed, "not checked" when it finished without naming the pack. Import puts 'not_verified' on the pack it brought;
  // remove drops the entry. Nothing here checks again by itself after a pack operation.
  type CheckStatus = 'ok' | 'failed' | 'not_verified'
  type Sweep = 'never' | 'running' | 'failed' | 'done'
  const checks = new Map<string, CheckStatus>()
  let sweep: Sweep = 'never'
  let lastPacks: InstalledPack[] | null = null
  let autoVerifyStarted = false
  const checkListeners = new Set<(view: PackListView) => void>()
  let progress: UploadProgressView = idle
  const progressListeners = new Set<(view: UploadProgressView) => void>()

  // ---- presentation helpers ----

  // the name of a language in the interface language (the translator makes it; a code it does not know is shown as it is)
  const languageName = (code: string): string => messages.languageName(code)

  function sizeText(bytes: number): string {
    let value = bytes
    let unit = 0
    while (value >= cfg.bytesPerUnit && unit < cfg.sizeUnits.length - 1) {
      value /= cfg.bytesPerUnit
      unit += 1
    }
    return `${numbers.format(value)} ${cfg.sizeUnits[unit] ?? ''}`
  }

  function integrityKey(p: InstalledPack): string {
    const own = checks.get(p.pack_id)
    if (own !== undefined) return own
    switch (sweep) {
      case 'never':
        return p.integrity
      case 'running':
        return 'checking'
      case 'failed':
        return 'check_failed'
      case 'done':
        return 'not_verified'
      default:
        return assertNever(sweep)
    }
  }

  function rowOf(p: InstalledPack): PackRowView {
    const known = cfg.integrityTexts[integrityKey(p)]
    const integrity = known === undefined ? { text: p.integrity, tone: 'neutral' as const } : { text: messages.text(known.text), tone: known.tone }
    const name = `${p.pack_id} ${p.version}`
    const languagesText = p.languages.length === 0 ? messages.text(cfg.noLanguageText) : p.languages.map(languageName).join(cfg.separator)
    const directionsText =
      p.directions.length === 0
        ? messages.text(cfg.noLanguageText)
        : p.directions.map((d) => `${languageName(d.source_lang)} ${cfg.arrow} ${languageName(d.target_lang)}`).join(cfg.separator)
    return {
      packId: p.pack_id,
      version: p.version,
      kindText: cfg.kindTexts[p.kind] === undefined ? p.kind : messages.text(cfg.kindTexts[p.kind] as TextKey),
      languagesText,
      directionsText,
      scopeText: p.directions.length === 0 ? languagesText : directionsText,
      sizeText: sizeText(p.size_bytes),
      integrityText: integrity.text,
      integrityTone: integrity.tone,
      licenseName: p.license_name,
      originText: messages.text(p.bundled ? cfg.bundledText : cfg.notBundledText),
      removeConfirmText: messages.text(cfg.removeConfirm, { name }),
    }
  }

  function listView(packs: InstalledPack[]): PackListView {
    const rows = sortedRows(packs)
    return { rows, emptyText: rows.length === 0 ? messages.text(cfg.emptyListText) : null, checkFailed: sweep === 'failed' && rows.length > 0 }
  }

  function emitChecks(): void {
    if (lastPacks === null) return
    const view = listView(lastPacks)
    for (const listener of [...checkListeners]) listener(view)
  }

  // Runs the engine check once and records it. Both the background check and the button go through here.
  async function runSweep() {
    sweep = 'running'
    emitChecks()
    const r = await adapters.verifyPacks()
    if (r.kind !== 'ok') {
      sweep = 'failed'
      for (const [id, status] of [...checks]) if (status !== 'not_verified') checks.delete(id)
      emitChecks()
      return r
    }
    checks.clear()
    for (const x of r.data) checks.set(x.pack_id, x.ok ? 'ok' : 'failed')
    sweep = 'done'
    emitChecks()
    return r
  }

  function sortedRows(packs: InstalledPack[]): PackRowView[] {
    const rank = (kind: string): number => {
      const at = cfg.kindOrder.indexOf(kind)
      return at < 0 ? cfg.kindOrder.length : at
    }
    return [...packs]
      .sort((a, b) => rank(a.kind) - rank(b.kind) || a.pack_id.localeCompare(b.pack_id) || a.version.localeCompare(b.version))
      .map(rowOf)
  }

  // ---- results ----

  function rejected(operation: PackOperation, error: ErrorBody): ViewResult<never> {
    const table = cfg.errorMessages[operation]
    const key = table?.[error.code] ?? cfg.errorMessages.common?.[error.code]
    const sentence = key !== undefined ? messages.text(key) : sentenceForError(error.code, {}, messages)
    return {
      kind: 'rejected',
      origin: 'system',
      code: error.code,
      message: error.details === null || error.details === '' ? sentence : `${sentence} ${error.details}`,
      fieldErrors: {},
    }
  }

  function failureOf(operation: PackOperation, r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(operation, r.error)
      case 'unreachable':
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  function setProgress(next: UploadProgressView): void {
    progress = next
    for (const listener of [...progressListeners]) listener(next)
  }

  function uploadingView(sent: number, total: number): UploadProgressView {
    const percent = total <= 0 ? 0 : Math.min(cfg.percentScale, Math.floor((sent * cfg.percentScale) / total))
    const spoken = Math.floor(percent / cfg.progressTextStep) * cfg.progressTextStep
    return { phase: 'uploading', percent, text: `${messages.text(cfg.uploadTexts.uploading)} ${spoken}%` }
  }

  function verifyRow(r: PackCheckReport) {
    return {
      packId: r.pack_id,
      ok: r.ok,
      text: r.ok ? messages.text(cfg.verifyTexts.packOk, { checked: r.files_checked }) : `${messages.text(cfg.verifyTexts.packFailed, { failed: r.files_failed.length })}${r.reason === null ? '' : ` ${r.reason}`}`,
    }
  }

  return {
    async list(): Promise<ViewResult<PackListView>> {
      const r = await adapters.listPacks()
      if (r.kind !== 'ok') return failureOf('list', r)
      lastPacks = r.data
      return { kind: 'ok', view: listView(r.data) }
    },

    async upload(draft: UploadDraft): Promise<ViewResult<UploadDoneView>> {
      if (uploading) {
        return { kind: 'rejected', origin: 'system', code: cfg.busyCode, message: messages.text(cfg.uploadTexts.busy), fieldErrors: {} }
      }
      uploading = true
      setProgress(uploadingView(0, 0))
      try {
        const r = await adapters.uploadPack(
          { file_name: draft.fileName, content: draft.content },
          {
            onProgress: (sent, total) => setProgress(uploadingView(sent, total)),
            onSent: () => setProgress({ phase: 'installing', percent: null, text: messages.text(cfg.uploadTexts.installing) }),
          },
        )
        if (r.kind !== 'ok') return failureOf('upload', r)
        checks.set(r.data.pack_id, 'not_verified')
        adapters.announcePacksChanged()
        const replaced = r.data.replaced_version === null ? '' : messages.text(cfg.uploadTexts.replaced, { version: r.data.replaced_version })
        return {
          kind: 'ok',
          view: {
            packId: r.data.pack_id,
            version: r.data.version,
            text: `${messages.text(cfg.uploadTexts.installed, { pack: r.data.pack_id, version: r.data.version })}${replaced}`,
          },
        }
      } finally {
        uploading = false
        setProgress(idle)
      }
    },

    // Desktop mode: a Windows dialog picks the archive, the engine imports it by path. Closing the dialog is not an error:
    // the view is null and nothing changed. Same guard and same result text as the upload.
    async importFromDialog(): Promise<ViewResult<UploadDoneView | null>> {
      if (uploading) {
        return { kind: 'rejected', origin: 'system', code: cfg.busyCode, message: messages.text(cfg.uploadTexts.busy), fieldErrors: {} }
      }
      uploading = true
      try {
        const picked = await adapters.pickPackArchive()
        if (picked.kind === 'cancelled') return { kind: 'ok', view: null }
        if (picked.kind === 'failed') {
          return { kind: 'rejected', origin: 'system', code: cfg.nativeFailedCode, message: picked.message, fieldErrors: {} }
        }
        setProgress({ phase: 'installing', percent: null, text: messages.text(cfg.uploadTexts.installing) })
        const r = await adapters.importPack({ archive_path: picked.path })
        if (r.kind !== 'ok') return failureOf('import', r)
        checks.set(r.data.pack_id, 'not_verified')
        adapters.announcePacksChanged()
        const replaced = r.data.replaced_version === null ? '' : messages.text(cfg.uploadTexts.replaced, { version: r.data.replaced_version })
        return {
          kind: 'ok',
          view: {
            packId: r.data.pack_id,
            version: r.data.version,
            text: `${messages.text(cfg.uploadTexts.installed, { pack: r.data.pack_id, version: r.data.version })}${replaced}`,
          },
        }
      } finally {
        uploading = false
        setProgress(idle)
      }
    },

    async remove(draft: RemoveDraft): Promise<ViewResult<RemoveDoneView>> {
      const r = await adapters.removePack({ pack_id: draft.packId })
      if (r.kind === 'ok' || (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_FOUND')) {
        checks.delete(draft.packId)
        if (lastPacks !== null) lastPacks = lastPacks.filter((p) => p.pack_id !== draft.packId)
        emitChecks()
      }
      if (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_FOUND') adapters.announcePacksChanged() // it is gone already
      if (r.kind !== 'ok') return failureOf('remove', r)
      adapters.announcePacksChanged()
      return { kind: 'ok', view: { text: messages.text(cfg.removeTexts.done, { name: draft.packId }) } }
    },

    async verify(): Promise<ViewResult<VerifyView>> {
      const r = await runSweep()
      if (r.kind !== 'ok') return failureOf('verify', r)
      adapters.announcePacksChanged() // the integrity of a pack may have changed, and so the directions
      const failed = r.data.filter((x) => !x.ok).length
      const summary =
        messages.text(r.data.length === 0 ? cfg.verifyTexts.none : failed === 0 ? cfg.verifyTexts.allOk : cfg.verifyTexts.someFailed, { count: failed })
      return { kind: 'ok', view: { rows: r.data.map(verifyRow), summaryText: summary, allOk: r.data.length > 0 && failed === 0 } }
    },

    // Once per page, in the background, after the connection is ok. A second call (a reconnection) does nothing.
    async autoVerify(): Promise<void> {
      if (autoVerifyStarted) return
      autoVerifyStarted = true
      const r = await runSweep()
      if (r.kind === 'ok') adapters.announcePacksChanged()
    },

    // Called with the list rebuilt each time the integrity state changes (only once the list was read). Returns the unsubscribe function.
    subscribeChecks(listener: (view: PackListView) => void): () => void {
      checkListeners.add(listener)
      return () => {
        checkListeners.delete(listener)
      }
    },

    async licenses(): Promise<ViewResult<LicenseListView>> {
      const r = await adapters.listLicenses()
      if (r.kind !== 'ok') return failureOf('licenses', r)
      return {
        kind: 'ok',
        view: {
          entries: r.data.map((e) => ({
            packId: e.pack_id,
            componentName: e.component_name,
            licenseName: e.license_name,
            attributionText: e.attribution_text,
            upstreamUrl: e.upstream_url,
            licenseText: e.license_text,
          })),
        },
      }
    },

    // Called at once with the current progress, then on every change. Returns the unsubscribe function.
    subscribeUpload(listener: (view: UploadProgressView) => void): () => void {
      progressListeners.add(listener)
      listener(progress)
      return () => {
        progressListeners.delete(listener)
      }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput,
  }
}

export type ManagePacksUiServices = ReturnType<typeof createManagePacksUiServices>
