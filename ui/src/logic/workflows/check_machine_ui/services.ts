// ===WCA-CHECKPOINT-START===
// workflow: check_machine_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T09:00:00+07:00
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
//       This is the minimal part: tier, source of the tier and the advice sentences. The full machine screen (hardware
//       report, manual tier choice) is U-004.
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
import { assertNever, INPUT_FORMAT_CODE } from '../../shared/results'
import type { ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { CheckMachineUiAdapters } from './adapters'
import type { CheckMachineUiConfigs } from './configs'
import type { MachineProfile, MachineView } from './entities'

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
  let view: MachineView = idleView
  let inflight: Promise<ViewResult<MachineView>> | null = null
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

  function rejected(error: ErrorBody): ViewResult<never> {
    return {
      kind: 'rejected',
      origin: 'system',
      code: error.code,
      message: cfg.errorMessages[error.code] ?? messages.contractViolation,
      fieldErrors: {},
    }
  }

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
        return failed({ kind: 'unreachable', message: messages.unreachable })
      case 'contract_violation':
        return failed({ kind: 'contract_violation', message: messages.contractViolation })
      default:
        return assertNever(existing)
    }
    publish(checking(progress))
    const assessed = await adapters.runAssessment(cfg.assessRequest)
    switch (assessed.kind) {
      case 'ok': {
        publish(readyView(assessed.data))
        return { kind: 'ok', view }
      }
      case 'declared_error':
        return failed(rejected(assessed.error))
      case 'unreachable':
        return failed({ kind: 'unreachable', message: messages.unreachable })
      case 'contract_violation':
        return failed({ kind: 'contract_violation', message: messages.contractViolation })
      default:
        return assertNever(assessed)
    }
  }

  function run(): Promise<ViewResult<MachineView>> {
    if (inflight !== null) return inflight
    const mine = flow().finally(() => {
      inflight = null
    })
    inflight = mine
    return mine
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

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type CheckMachineUiServices = ReturnType<typeof createCheckMachineUiServices>
