// ===WCA-CHECKPOINT-START===
// workflow: check_machine_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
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
//       U-006e Q2: the machine page, the hardware report, the manual tier and the "Do lai may" button are gone from this layer (the contract keeps
//       GET /machine/hardware, PUT /machine/tier and `advice`; the engine and the bench use them). What is left: the check at start-up and its
//       states. The view carries the state only; the failure's sentence is in the rejected result. ERR_PACK_MISSING and ERR_PACK_INVALID say the
//       same thing: "Thiếu tệp của ứng dụng. Hãy cài lại Live Translate." (the engine's own words are in `details`).
//
//   - id: logic-workflows-check_machine_ui-services-EXP-U007a
//     content: >
//       U-007a: error overrides are dictionary keys (sentenceForErrorKey); the sentence is read in the interface language of the moment.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [check_machine_ui-EV-001]
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: machine.test 24 (adapters for both
//       endpoints incl. every declared label, 9 malformed bodies; every branch of Q4), contract conformance 9. Bite: a
//       second assess not sharing the in-flight promise is caught.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [check_machine_ui-EV-002]
//       Real engine, page session_setup, step S1 (variant without calibration clips): GET /machine/profile 404 ->
//       "Đang đo máy (khoảng 20-60 giây)…" -> POST /machine/assess 404 ERR_PACK_MISSING -> the page showed "Chưa có gói
//       ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy." with "Kiểm tra máy lại". Engine log: hardware_inspected 3
//       times (two page opens and one reassess after a refused start). NOT observed: a successful assessment and its
//       real duration (needs engine\calibration clips, recorded after E-009).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, sentenceForErrorKey, systemRejection, unreachableMessage } from '../../shared/results'
import type { CallResult, ErrorBody, ResultMessages, ViewResult } from '../../shared/results'
import type { CheckMachineUiAdapters } from './adapters'
import type { CheckMachineUiConfigs } from './configs'
import type { MachineView } from './entities'

export function createCheckMachineUiServices(
  adapters: CheckMachineUiAdapters,
  cfg: CheckMachineUiConfigs,
  messages: ResultMessages,
) {
  let view: MachineView = { status: 'idle' }
  let inflight: Promise<ViewResult<MachineView>> | null = null
  const listeners = new Set<(view: MachineView) => void>()

  function publish(next: MachineView): void {
    view = next
    for (const listener of listeners) listener(view)
  }

  function failed(result: ViewResult<never>): ViewResult<never> {
    publish({ status: 'failed' })
    return result
  }

  function rejected(error: ErrorBody): ViewResult<never> {
    return systemRejection(error, sentenceForErrorKey(error.code, cfg.errorMessages, messages))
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

  // The start-up path: GET /machine/profile only tells whether a profile exists (404 = the first measurement is coming); POST
  // /machine/assess is called either way, because the engine applies a saved profile on that call.
  async function flow(): Promise<ViewResult<MachineView>> {
    publish({ status: 'checking' })
    const existing = await adapters.getProfile()
    switch (existing.kind) {
      case 'ok':
        break // a saved profile: the assessment below only applies it
      case 'declared_error':
        if (existing.error.code !== 'ERR_NOT_FOUND') return failed(rejected(existing.error))
        break // no profile yet: the first measurement runs
      case 'unreachable':
      case 'contract_violation':
        return failed(failureOf(existing))
      default:
        return assertNever(existing)
    }
    const assessed = await adapters.runAssessment(cfg.assessRequest)
    if (assessed.kind !== 'ok') return failed(failureOf(assessed))
    publish({ status: 'ready' })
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

  return {
    // The profile is in place for this page load (cached once it succeeded).
    ensureProfile(): Promise<ViewResult<MachineView>> {
      if (view.status === 'ready') return Promise.resolve({ kind: 'ok', view })
      return run()
    },

    // Ask the engine again (a session start answered 503, or the first check failed).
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
  }
}

export type CheckMachineUiServices = ReturnType<typeof createCheckMachineUiServices>
