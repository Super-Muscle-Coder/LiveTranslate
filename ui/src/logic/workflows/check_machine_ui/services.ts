// ===WCA-CHECKPOINT-START===
// workflow: check_machine_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-01#U006b
// last_updated_at: 2026-10-27T09:00:00+07:00
//
// EXPERIENCES:
//   - id: check_machine_ui-EXP-001
//     content: >
//       ensureProfile() is the U-002 start-up path (plan Q4): GET /machine/profile only decides which waiting text to
//       show (404 = first measurement, 20-60 s); POST /machine/assess {force_recalibration:false} is called either way,
//       because the engine applies a saved profile on that call and a session start is 503 until it has. The result is
//       cached for the page load; reassess() calls the engine again (used after a 503 on session start).
//   - id: check_machine_ui-EXP-002
//     content: >
//       Two calls at once share one in-flight promise, so a double mount never sends two assessments (the engine would
//       answer the second with 409).
//   - id: check_machine_ui-EXP-003
//     content: >
//       U-004 adds the machine page: loadDetails (hardware + profile, never measures), remeasure (the only caller that sends
//       force_recalibration true; a failure puts the previous view back so the set-up page is not left on "failed"), chooseTier
//       ('auto' = tier null). Every number is the engine's; no threshold or verdict colour (điều cấm 3). M8 needs no signal:
//       both pages read this same workflow, so subscribeState tells the set-up page at once.
//   - id: check_machine_ui-EXP-U006b
//     content: >
//       U-006b A1: for ERR_PACK_MISSING the sentence names the missing measurement clip when the engine's `details` (api_contract common errors: details name the missing resource) is, or ends in, a plain file name; the folder is never shown, and any other details keep the general sentence.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: check_machine_ui-EV-001
//     content: >
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: machine.test 24 (adapters for both
//       endpoints incl. every declared label, 9 malformed bodies; every branch of Q4), contract conformance 9. Bite: a
//       second assess not sharing the in-flight promise is caught.
//   - id: check_machine_ui-EV-002
//     content: >
//       Real engine, page session_setup, step S1 (variant without calibration clips): GET /machine/profile 404 ->
//       "Đang đo máy (khoảng 20-60 giây)…" -> POST /machine/assess 404 ERR_PACK_MISSING -> the page showed "Chưa có gói
//       ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy." with "Kiểm tra máy lại". Engine log: hardware_inspected 3
//       times (two page opens and one reassess after a refused start). NOT observed: a successful assessment and its
//       real duration (needs engine\calibration clips, recorded after E-009).
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForError, systemRejection, unreachableMessage } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { CheckMachineUiAdapters } from './adapters'
import type { CheckMachineUiConfigs } from './configs'
import type {
  HardwareReport,
  HardwareRowView,
  MachineDetailView,
  MachineProfile,
  MachineView,
  MeasurementRowView,
  ProfileDetailView,
  TierChoiceId,
} from './entities'

export function createCheckMachineUiServices(
  adapters: CheckMachineUiAdapters,
  cfg: CheckMachineUiConfigs,
  messages: ResultMessages,
) {
  const idleView: MachineView = {
    status: 'idle',
    severity: 'idle',
    tierText: null,
    sourceText: null,
    adviceTexts: [],
    progressText: null,
    failureText: null,
  }
  const numbers = new Intl.NumberFormat(cfg.displayLocale)
  const gigabytes = new Intl.NumberFormat(cfg.displayLocale, {
    minimumFractionDigits: cfg.gigabyteFractionDigits,
    maximumFractionDigits: cfg.gigabyteFractionDigits,
  })
  const ratios = new Intl.NumberFormat(cfg.displayLocale, {
    minimumFractionDigits: cfg.rtfFractionDigits,
    maximumFractionDigits: cfg.rtfFractionDigits,
  })
  const moments = new Intl.DateTimeFormat(cfg.displayLocale, { dateStyle: 'medium', timeStyle: 'short' })
  let view: MachineView = idleView
  let inflight: Promise<ViewResult<MachineView>> | null = null
  let remeasuring = false
  let hardwareRows: HardwareRowView[] = []
  const listeners = new Set<(view: MachineView) => void>()

  function publish(next: MachineView): void {
    view = next
    for (const listener of listeners) listener(view)
  }

  function checking(progressText: string): MachineView {
    return { ...idleView, status: 'checking', progressText }
  }

  function readyView(profile: MachineProfile): MachineView {
    return {
      status: 'ready',
      severity: cfg.tierSeverities[profile.tier],
      tierText: cfg.tierTexts[profile.tier],
      sourceText: cfg.tierSourceTexts[profile.tier_source],
      adviceTexts: profile.advice.map((code) => cfg.adviceTexts[code]),
      progressText: null,
      failureText: null,
    }
  }

  function failed(result: ViewResult<never>): ViewResult<never> {
    const text = result.kind === 'ok' ? '' : result.message
    publish({ ...idleView, status: 'failed', severity: 'problem', failureText: text })
    return result
  }

  // The name of the resource the engine says is missing, when `details` is (or ends in) a plain file name.
  function missingClipName(details: string | null): string | null {
    if (details === null) return null
    const last = details.trim().split(cfg.missingClip.pathSeparators).pop() ?? ''
    return cfg.missingClip.plainName.test(last) ? last : null
  }

  function rejected(error: ErrorBody): ViewResult<never> {
    const name = error.code === 'ERR_PACK_MISSING' ? missingClipName(error.details) : null
    return systemRejection(error, name === null ? sentenceForError(error.code, cfg.errorMessages, messages) : cfg.missingClip.text(name))
  }

  // Every failed call as the result the screen shows (never 'ok').
  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(r.error)
      case 'unreachable':
        return { kind: 'unreachable', message: unreachableMessage(r.reason, messages) }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  // The start-up path (U-002): publishes its progress and its failure for the set-up page.
  async function flow(): Promise<ViewResult<MachineView>> {
    publish(checking(cfg.checkingText))
    const existing = await adapters.getProfile()
    let progress: string = cfg.checkingText
    switch (existing.kind) {
      case 'ok':
        break // a saved profile: the assessment below only applies it
      case 'declared_error':
        if (existing.error.code !== 'ERR_NOT_FOUND') return failed(rejected(existing.error))
        progress = cfg.measuringText // no profile yet: the first measurement runs for 20-60 s
        break
      case 'unreachable':
        return failed(failureOf(existing))
      case 'contract_violation':
        return failed(failureOf(existing))
      default:
        return assertNever(existing)
    }
    publish(checking(progress))
    const assessed = await adapters.runAssessment(cfg.assessRequest)
    if (assessed.kind !== 'ok') return failed(failureOf(assessed))
    publish(readyView(assessed.data))
    return { kind: 'ok', view }
  }

  function run(): Promise<ViewResult<MachineView>> {
    if (inflight !== null) return inflight
    const mine = flow().finally(() => {
      inflight = null
    })
    inflight = mine
    return mine
  }

  // ---- the machine page (plan U-004 M) ----

  function gigabytesOf(megabytes: number): string {
    return `${gigabytes.format(megabytes / cfg.megabytesPerGigabyte)} ${cfg.hardwareValueTexts.gigabyte}`
  }

  function hardwareRowsOf(h: HardwareReport): HardwareRowView[] {
    const t = cfg.hardwareValueTexts
    const l = cfg.hardwareLabels
    return [
      { label: l.os, value: `${h.os_name} (${t.build} ${h.os_build})` },
      { label: l.cpu, value: h.cpu_name },
      { label: l.cores, value: numbers.format(h.cpu_physical_cores) },
      { label: l.threads, value: numbers.format(h.cpu_logical_threads) },
      { label: l.avx2, value: h.cpu_has_avx2 ? t.yes : t.no },
      { label: l.ram, value: gigabytesOf(h.ram_total_mb) },
      { label: l.sticks, value: h.ram_stick_count === null ? t.unreadable : numbers.format(h.ram_stick_count) },
      { label: l.channel, value: t.channel[h.ram_channel_mode] },
      { label: l.disk, value: gigabytesOf(h.disk_free_mb) },
      { label: l.webview2, value: h.webview2_version ?? t.noWebview2 },
      { label: l.power, value: t.power[h.power_source] },
    ]
  }

  function measurementRowsOf(m: NonNullable<MachineProfile['measurements']>): MeasurementRowView[] {
    const t = cfg.measurementTexts
    const ms = cfg.millisecondsUnit
    return [
      { label: t.finalize.label, value: `${numbers.format(m.finalize_ms)} ${ms}`, explanation: t.finalize.explanation },
      { label: t.translate.label, value: `${numbers.format(m.translate_ms)} ${ms}`, explanation: t.translate.explanation },
      { label: t.rtf.label, value: ratios.format(m.asr_rtf), explanation: t.rtf.explanation },
    ]
  }

  function profileDetailOf(profile: MachineProfile): ProfileDetailView {
    const manual = profile.tier_source === 'manual'
    return {
      tierText: cfg.tierDetailTexts[profile.tier],
      sourceText: manual ? cfg.manualSourceText : `${cfg.measuredSourcePrefix} ${moments.format(profile.calibrated_wall_ms)}`,
      tierChoiceId: manual ? profile.tier : 'auto',
      measurements: profile.measurements === null ? null : measurementRowsOf(profile.measurements),
      noMeasurementsText: profile.measurements === null ? cfg.noMeasurementsText : null,
      adviceTexts: profile.advice.map((code) => cfg.adviceTexts[code]),
    }
  }

  function detailView(profile: MachineProfile | null): MachineDetailView {
    return {
      hardware: hardwareRows,
      profile: profile === null ? null : profileDetailOf(profile),
      noProfileText: profile === null ? cfg.noProfileText : null,
      tierChoices: cfg.tierChoiceIds.map((id) => ({ id, label: cfg.tierChoiceLabels[id] })),
      appliesLaterText: cfg.appliesLaterText,
      remeasureWarningText: cfg.remeasureWarningText,
    }
  }

  return {
    // The profile is in place for this page load (cached once it succeeded).
    ensureProfile(): Promise<ViewResult<MachineView>> {
      if (view.status === 'ready') return Promise.resolve({ kind: 'ok', view })
      return run()
    },

    // Ask the engine again (a session start answered 503: the profile was not applied yet).
    reassess(): Promise<ViewResult<MachineView>> {
      return run()
    },

    subscribeState(listener: (view: MachineView) => void): () => void {
      listeners.add(listener)
      listener(view)
      return () => {
        listeners.delete(listener)
      }
    },

    // M1: hardware and profile, read when the machine page opens. It never measures.
    async loadDetails(): Promise<ViewResult<MachineDetailView>> {
      const [hardware, profile] = await Promise.all([adapters.getHardware(), adapters.getProfile()])
      if (hardware.kind !== 'ok') return failureOf(hardware)
      hardwareRows = hardwareRowsOf(hardware.data)
      if (profile.kind === 'ok') {
        return { kind: 'ok', view: detailView(profile.data) }
      }
      if (profile.kind === 'declared_error' && profile.error.code === 'ERR_NOT_FOUND') {
        return { kind: 'ok', view: detailView(null) }
      }
      return failureOf(profile)
    },

    // M6: the only caller that asks for a fresh measurement. A failure leaves the previous profile as it was.
    async remeasure(): Promise<ViewResult<MachineDetailView>> {
      if (remeasuring || inflight !== null) {
        return rejected({ code: 'ERR_CONFLICT', message: '', details: null })
      }
      remeasuring = true
      const before = view
      publish(checking(cfg.measuringText))
      try {
        const assessed = await adapters.runAssessment(cfg.forcedAssessRequest)
        if (assessed.kind !== 'ok') {
          publish(before)
          return failureOf(assessed)
        }
        publish(readyView(assessed.data)) // M8: the set-up page shows the new tier at once
        return { kind: 'ok', view: detailView(assessed.data) }
      } finally {
        remeasuring = false
      }
    },

    // M7: choose a tier by hand ('auto' = back to the measured tier).
    async chooseTier(choice: TierChoiceId): Promise<ViewResult<MachineDetailView>> {
      const set = await adapters.setTier({ tier: choice === 'auto' ? null : choice })
      if (set.kind !== 'ok') return failureOf(set)
      publish(readyView(set.data)) // M8
      return { kind: 'ok', view: detailView(set.data) }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type CheckMachineUiServices = ReturnType<typeof createCheckMachineUiServices>
