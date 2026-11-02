// ===WCA-CHECKPOINT-START===
// layer: ui
// zone: screens
// component: mic_access (pure, no React)
// last_updated_by: coding-agent@2026-11-02#U006d
//
// EXPERIENCES:
//   - id: mic_access-EXP-001
//     content: >
//       U-006d T1. What the page says about the microphone is DERIVED from two facts, not stored as notices: the last result of
//       "Thử micro" (probe) and the last result of "Bắt đầu" (start). A fact is replaced or cleared only by an event that makes
//       it untrue (table in plan session009 Việc 1), never by the other operation just running. Before U-006d each operation
//       cleared the other's notice by itself, so the same two facts showed one card, two cards or none by order of clicking (H1-H2).
//       Placed in the screens zone: it is a rule of what this page shows, not of what the engine does.
//   - id: mic_access-EXP-002
//     content: >
//       The engine tells only ERR_DEVICE_UNAVAILABLE (and the probe status open_failed): a blocked permission, a busy device and
//       an unplugged one look the same. So the card is the same for "Thử micro" and "Bắt đầu" and names both possibilities (T2, T3).
// ===WCA-CHECKPOINT-END===
import type { GuideContent, ProbeView, SessionView, ViewResult } from '../../../logic/workflows/choose_session/routers'

export type ProbeFact = ViewResult<ProbeView> | null
export type StartFact = ViewResult<SessionView> | null

export type MicFacts = { probe: ProbeFact; start: StartFact }

export const NO_MIC_FACTS: MicFacts = { probe: null, start: null }

// Why the microphone was not usable, as the facts say. 'cannot_open': the device did not open (the probe said open_failed, or
// the engine refused the start / the probe with ERR_DEVICE_UNAVAILABLE). 'silent': it opened but gave no sound at all.
const DEVICE_UNAVAILABLE = 'ERR_DEVICE_UNAVAILABLE'

function isRefusedByDevice(result: StartFact | ProbeFact): boolean {
  return result !== null && result.kind === 'rejected' && result.origin === 'system' && result.code === DEVICE_UNAVAILABLE
}

export function startFailedOnMic(start: StartFact): boolean {
  return isRefusedByDevice(start)
}

export function probeCannotOpen(probe: ProbeFact): boolean {
  if (probe === null) return false
  if (probe.kind === 'ok') return probe.view.status === 'open_failed'
  return isRefusedByDevice(probe)
}

function probeSilent(probe: ProbeFact): boolean {
  return probe !== null && probe.kind === 'ok' && probe.view.status === 'digital_silence'
}

// A probe that found the device opening (ok or too_quiet): proof that the earlier "cannot open" is no longer true.
function probeOpened(probe: ProbeFact): boolean {
  return probe !== null && probe.kind === 'ok' && (probe.view.status === 'ok' || probe.view.status === 'too_quiet')
}

function startFailed(start: StartFact): boolean {
  return start !== null && start.kind !== 'ok'
}

export type MicEvent =
  | { type: 'probe_done'; result: ViewResult<ProbeView> }
  | { type: 'start_done'; result: ViewResult<SessionView> }
  | { type: 'stop_begun' }
  | { type: 'device_changed' }
  | { type: 'direction_changed' }
  | { type: 'devices_refreshed' }

// Table "fact -> what clears it" (plan U-006d, Việc 1). Anything not named here leaves the other fact alone.
export function micFactsReducer(facts: MicFacts, event: MicEvent): MicFacts {
  switch (event.type) {
    case 'probe_done': {
      // the new probe replaces the old one; a probe that opened the device ends a "start refused by the device"
      const start = probeOpened(event.result) && startFailedOnMic(facts.start) ? null : facts.start
      return { probe: event.result, start }
    }
    case 'start_done': {
      // a start that worked ends every failure of the probe (and the level it measured belongs to before the session);
      // a refused start leaves the probe alone
      return { probe: event.result.kind === 'ok' ? null : facts.probe, start: event.result }
    }
    case 'stop_begun':
      return { probe: facts.probe, start: null }
    case 'device_changed':
      // both facts were about the microphone that was selected before
      return NO_MIC_FACTS
    case 'direction_changed':
      // only a refusal that was not about the device can depend on the direction
      return startFailed(facts.start) && !startFailedOnMic(facts.start) ? { probe: facts.probe, start: null } : facts
    case 'devices_refreshed': {
      const probe = probeCannotOpen(facts.probe) || probeSilent(facts.probe) ? null : facts.probe
      const start = startFailedOnMic(facts.start) ? null : facts.start
      return probe === facts.probe && start === facts.start ? facts : { probe, start }
    }
    default:
      return assertNeverEvent(event)
  }
}

function assertNeverEvent(event: never): never {
  throw new Error(`Unhandled mic event: ${JSON.stringify(event)}`)
}

export type MicBlocked = { text: string; guide: GuideContent }

// The one microphone card, or nothing. 'cannot_open' (from either operation) outranks 'silent'.
export type MicIssue = { kind: 'cannot_open' | 'silent'; text: string; guide: GuideContent | null }

export function micIssueOf(facts: MicFacts, blocked: MicBlocked | null): MicIssue | null {
  if ((probeCannotOpen(facts.probe) || startFailedOnMic(facts.start)) && blocked !== null) {
    return { kind: 'cannot_open', text: blocked.text, guide: blocked.guide }
  }
  if (facts.probe !== null && facts.probe.kind === 'ok' && facts.probe.view.status === 'digital_silence') {
    return { kind: 'silent', text: facts.probe.view.statusText, guide: facts.probe.view.guide }
  }
  return null
}

// What the "Bắt đầu" refusal still shows as an ordinary notice: every refusal except the one the microphone card already tells.
export function startNoticeOf(facts: MicFacts): StartFact {
  return startFailedOnMic(facts.start) ? null : facts.start
}

// What the probe still shows as an ordinary result: not the findings the microphone card tells (cannot open, silence).
export function probeNoticeOf(facts: MicFacts): ProbeFact {
  if (facts.probe === null) return null
  if (probeCannotOpen(facts.probe) || probeSilent(facts.probe)) return null
  return facts.probe
}
