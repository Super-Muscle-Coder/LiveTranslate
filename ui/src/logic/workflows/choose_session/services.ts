// ===WCA-CHECKPOINT-START===
// workflow: choose_session
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-22#U018
// last_updated_at: 2026-11-22T08:27:40+07:00
//
// EXPERIENCES:
//   - id: choose_session-EXP-001
//     content: >
//       U-007a (replaces the v1 rule): the languages come from GET /packs/languages (language_support), never from code (CLAUDE.md
//       quy ước 5). One way: the language heard (speech_languages) and a target from `reachable` for it, or the language itself
//       (subtitles only). Conversation: a set of 2..maxLanes languages whose every ordered pair is in `reachable`; the lanes are made
//       here (one per language, targets = the other languages in the order chosen), so the person never sees a "lane".
//       Language names come from Intl.DisplayNames in the interface language, falling back to the code.
//   - id: choose_session-EXP-002
//     content: >
//       POST /session/start answers 503 ERR_NOT_READY until the machine profile is applied. start() asks the machine
//       workflow (through a port Main fills) to apply it and tries once more (notReadyRetries in Configs); if that
//       does not help the user sees the ERR_NOT_READY sentence.
//   - id: choose_session-EXP-003
//     content: >
//       The user's choice is saved (PUT /settings, via the settings port) before the start request, so a start that
//       fails does not lose the choice. The result of saving is ignored: a failed save never blocks a session.
//   - id: choose_session-EXP-005
//     content: >
//       U-003: manage_packs_ui announces "packs changed" through a signal resource (R2). While a screen listens to
//       subscribeDirections, this workflow reads GET /packs again and rebuilds the directions (same rule as prepare()). It
//       does not measure the machine again: a changed pack set may no longer match the machine profile, and the next start
//       answers 503, which the existing retry (ensureProfile, then start again) handles.
//   - id: choose_session-EXP-006
//     content: >
//       SessionView.recordsText says whether the running session writes text to the log (measurement mode). It is known for
//       a session this tab started (log_text of the request); for a session found by GET /session/current the engine does not
//       say, so the measurement_mode setting stands in (it can be wrong if it was changed during the session).
//   - id: choose_session-EXP-004
//     content: >
//       Whether a session is running is read from GET /session/current at prepare(), from POST /session/start and /stop,
//       and from the frame stream (session_ready, source_ended, recognition_failed, translation_failed); a session ended
//       by the engine therefore turns the set-up page back to "can start" without a reload.
//   - id: choose_session-EXP-U018
//     content: >
//       U-018 (22/11/2026, contract 2.6.0): PackKind gained 'punct' and EngineType 'onnx_token_classifier' in entities.ts (conformance test
//       against the YAML). Services and adapters did not change: languages still come only from GET /packs/languages, never computed
//       from the pack list here. Keeping punct packs out of speech_languages / reachable is the engine's job (E-026); this workflow
//       would show whatever the engine answers. Proof: results/ui/u018_report.md.
//
//   - id: choose_session-EXP-U006b
//     content: >
//       U-006b A3: the subtitles-only direction label keeps the capital of the language name ("Chỉ phụ đề: Tiếng Anh"), as every other sentence does. The ERR_PACK_MISSING sentence no longer sends the person to import a pack (that page is hidden).
//
//   - id: choose_session-EXP-U006c
//     content: >
//       U-006c S8 (condition C-1 of the U-006b audit): stop() no longer builds "<sentence> N câu đã chốt."; its view text is the
//       plain sentence of the end reason (segmentCountText is gone from configs). The page draws nothing for a stop that worked; the
//       text is only for assistive technology. ProbeView carries `status` (the probe's own verdict) so the page can pick the icon;
//       levelFraction is still clamped to 0..1 here (meterFloorDbfs..0), the bars never get a number outside the range.
//   - id: choose_session-EXP-U008
//     content: >
//       U-008: readLanguageView (and ReadLanguageView) is removed with the choice of the reading language; nothing called it any more. The
//       session view keeps sessionLanguages: the screen hands it to the board (setConversation) as the order of the colours.
//
//   - id: choose_session-EXP-007
//     content: >
//       U-006d: prepare() also gives `micBlocked` (the sentence of open_failed and the permission guide) so the screen can draw ONE
//       card for "the microphone cannot be opened" whether Thử micro or Bắt đầu found it. The engine tells only ERR_DEVICE_UNAVAILABLE,
//       so the sentence says "có thể" for both causes (blocked permission, busy or unplugged); no field was added to the contract.
//
//   - id: choose_session-EXP-U007a
//     content: >
//       Texts are dictionary keys in Configs; the views are built with messages.text(), so they follow the interface language. The
//       running text is rebuilt from the lanes of the session each time it is asked for (not cached as a sentence).
//
//   - id: choose_session-EXP-U007b
//     content: >
//       U-007b: the session view carries listenOptions (language name, ready, listening), listeningText and sessionLanguages; the person
//       never sees the word "lane". setActiveLane refuses a language that is not ready, or not in the session, before any call (D2); the
//       engine's 409 only guards against a wrong call. lane_ready may arrive before the answer of the start: it is remembered per session
//       (readyEarly) and applied when the session is set. lane_switched takes its detail ('lane=2' / 'lane=none') at once; a detail that
//       cannot be read, or names a language the session lacks, makes it read GET /session/current instead.
//
//   - id: choose_session-EXP-008
//     content: >
//       U-013 (17/11/2026): the most languages of a conversation is 3 (cfg.maxLanes = data_schema 2.3.0 shared_values.max_lanes, compared with the YAML by
//       contract_conformance.test.ts). Services did not change: a full set locks the other languages, a fourth is refused as IN_violates, and every ordered
//       pair of the chosen languages must be reachable (a path through English counts) before startable is true. Language names (e.g. ru) come from
//       Intl.DisplayNames, not from strings. Proof: results/ui/u013_report.md.
//
//   - id: choose_session-EXP-009
//     content: >
//       U-015 (18/11/2026): SessionView gained sessionId (the code of the session that runs, null when none; entities.ts, services.ts). The page builds the
//       clock of the session from it (screens/pages/session/session_clock.ts), so no call to the engine is needed and a page loaded in the middle of a session
//       shows the right time.
//
//   - id: choose_session-EXP-U025
//     content: >
//       U-025 (N7): the pure rules that lived in screens/pages/session (mic_access.ts, session_clock.ts) are here now (micFactsReducer, micIssueOf,
//       probeNoticeOf, startNoticeOf, sessionStartMs, formatElapsed), reached by the screens through the Routers. Behaviour and texts unchanged.
//       record_state.ts stays in screens: it maps to the kit type RecordState, which logic may not import (R1).
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [choose_session-EV-001]
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: adapters 57 (every label of the six
//       endpoints, implicit 401/500, bodies, what is sent), services 51, contract conformance 23. Bite: 503 retry removed.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [choose_session-EV-002]
//       Real engine, page session_setup: S1 prepare (GET /audio/devices -> 16 real devices, GET /packs -> four directions
//       Tiếng Anh→Tiếng Việt, Tiếng Việt→Tiếng Anh, two "Chỉ phụ đề", GET /session/current, saved direction vi>en
//       selected); S2 POST /audio/probe on the default micro -> -54,7 dBFS, "Micro thu được tiếng bình thường." with a
//       meter; S6 "Bắt đầu" -> POST /session/start 503 ERR_NOT_READY -> machine reassess (404) -> no second start ->
//       "Máy chưa được kiểm tra xong ..." with the choices kept; S9 engine stopped -> "Thử micro" -> unreachable sentence
//       and "Thử micro lại". Screenshots: ui/docs/evidence/session_setup-*.jpg. NOT observed: a started session, stop,
//       the 424 / 422 / 404 answers of start.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [choose_session-EV-003]
//       U-003, 2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. packs_changed 11 tests: directions rebuilt after an add / remove, a start accepts a rebuilt direction, no
//       call when nobody listens, a failed re-read keeps the old directions, the machine is not measured again, recordsText for
//       a started / found / stopped session. Real engine: after adding mt-envit5 through the packs page the set-up page offered four
//       directions, after removing it two.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [choose_session-EV-U018]
//       U-018: the enum extension keeps contract_conformance green against the 2.6.0 YAML (pack_kind, engine_type); no change of behaviour.
//     how: >
//       `npm test` in ui/ (whole suite, once), then a bite: 'punct' removed from PACK_KINDS in manage_packs_ui/adapters.ts, restored after.
//     result: >
//       98 files, 1623 tests passed (1620 before U-018 + 3 new), exit 0. With the bite the 2 new punct tests (adapter, services) failed.
//     recorded_at: 2026-11-22T08:27:40+07:00
// NOTES:
//   - content: >
//       GET /session/current is also called by connect_engine (U-001); the I1 table listed it only there.
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, isTimeoutReason, systemRejection } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { TextKey } from '../../shared/i18n/translator'
import type { StreamFrame } from '../../shared/frames'
import type { ChooseSessionAdapters } from './adapters'
import type { ChooseSessionConfigs } from './configs'
import type {
  AudioDevice,
  ConversationView,
  DeviceDraft,
  DeviceListView,
  DeviceOptionView,
  Direction,
  LanguageListView,
  LanguageOptionView,
  LanguageSupport,
  LaneInfo,
  LaneRequest,
  ListenOptionView,
  MicBlocked,
  MicEvent,
  MicFacts,
  MicIssue,
  ProbeFact,
  StartFact,
  ListenView,
  OneWayView,
  ProbeView,
  SessionMode,
  SessionRequest,
  SessionView,
  SetupView,
  StartDraft,
  StopView,
  TargetOptionView,
} from './entities'

// The lanes of a conversation: one for each language, in the order chosen; its targets are the other languages, in that order.
export function buildConversationLanes(languages: readonly string[]): LaneRequest[] {
  return languages.map((source) => ({ source_lang: source, target_langs: languages.filter((other) => other !== source) }))
}

// ---- mic facts (from mic_access.ts) ----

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

// ---- session clock (from session_clock.ts) ----
// The clock of a running session, built from its code (no call to the engine, so a page loaded in the middle of a session is right too).
// The code is 's' + yyyymmddThhmmss (UTC) + '-' + four hex characters (formats.id of the contract).

const SESSION_CODE = /^s(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})-[0-9a-f]{4}$/
const MS_PER_SECOND = 1000
const SECONDS_PER_MINUTE = 60
const MINUTES_PER_HOUR = 60

// When the session began, in ms since the epoch; null for a code that is not a session code (nothing is drawn then).
export function sessionStartMs(sessionId: string): number | null {
  const m = SESSION_CODE.exec(sessionId)
  if (m === null) return null
  const [year, month, day, hour, minute, second] = m.slice(1).map(Number) as [number, number, number, number, number, number]
  const at = Date.UTC(year, month - 1, day, hour, minute, second)
  const back = new Date(at)
  // a date that does not exist (month 13, 31 February...) is not a session code
  return back.getUTCFullYear() === year && back.getUTCMonth() === month - 1 && back.getUTCDate() === day && back.getUTCHours() === hour ? at : null
}

// "hh:mm:ss" of the time that has gone (hours grow past two digits instead of wrapping); a clock that is behind the start shows zero.
export function formatElapsed(elapsedMs: number): string {
  const total = Math.max(0, Math.floor(elapsedMs / MS_PER_SECOND))
  const seconds = total % SECONDS_PER_MINUTE
  const minutes = Math.floor(total / SECONDS_PER_MINUTE) % MINUTES_PER_HOUR
  const hours = Math.floor(total / (SECONDS_PER_MINUTE * MINUTES_PER_HOUR))
  return [hours, minutes, seconds].map((n) => String(n).padStart(2, '0')).join(':')
}

export function createChooseSessionServices(adapters: ChooseSessionAdapters, cfg: ChooseSessionConfigs, messages: ResultMessages) {
  const text = (key: TextKey): string => messages.text(key)

  let devices: AudioDevice[] = []
  let support: LanguageSupport = { speech_languages: [], reachable: [] }
  let measurementMode = false
  let currentSessionId: string | null = null
  // the lanes of the running session, kept as data: the sentence is built when it is asked for (the language may change)
  let currentLanes: LaneInfo[] | null = null
  let currentActiveLane: number | null = null
  let currentRecordsText = false
  // a stop was asked and the engine has not finished it yet
  let currentStopping = false
  // Lanes the engine said are ready before the answer of the start reached us (the notice can win the race): applied when the session is set.
  const readyEarly = new Map<string, Set<number>>()
  const detailPattern = new RegExp(cfg.laneDetailPattern)
  const languageListeners = new Set<(view: LanguageListView) => void>()
  const sessionListeners = new Set<(view: SessionView) => void>()

  // ---- presentation helpers ----

  const deviceId = (d: AudioDevice): string => `${d.host_api}${cfg.deviceIdSeparator}${d.name}`

  function deviceOptions(): DeviceOptionView[] {
    return [
      { id: cfg.defaultDeviceId, label: text(cfg.defaultDeviceLabel) },
      ...devices.map((d) => ({ id: deviceId(d), label: `${d.name} (${d.host_api})` })),
    ]
  }

  // ---- the languages (language_support) ----

  const canTranslate = (from: string, to: string): boolean => support.reachable.some((d) => d.source_lang === from && d.target_lang === to)
  const languageOption = (code: string): LanguageOptionView => ({ code, label: messages.languageName(code) })

  function oneWayView(): OneWayView {
    const targets: Record<string, TargetOptionView[]> = {}
    for (const source of support.speech_languages) {
      const reachable = support.reachable.filter((d) => d.source_lang === source && d.source_lang !== d.target_lang)
      targets[source] = [
        ...reachable.map((d) => ({ ...languageOption(d.target_lang), subtitlesOnly: false })),
        // the language itself is always possible: subtitles only
        { code: source, label: text(cfg.subtitlesOnlyLabel), subtitlesOnly: true },
      ]
    }
    return { sources: support.speech_languages.map(languageOption), targets }
  }

  // Every ordered pair of the set can be translated.
  function pairsReachable(set: readonly string[]): boolean {
    return set.every((a) => set.every((b) => a === b || canTranslate(a, b)))
  }

  function conversationView(selected: readonly string[]): ConversationView {
    const chosen = selected.filter((code, i) => support.speech_languages.includes(code) && selected.indexOf(code) === i)
    return {
      options: support.speech_languages.map((code) => {
        const isSelected = chosen.includes(code)
        const full = !isSelected && chosen.length >= cfg.maxLanes
        const unreachable = !isSelected && !full && !pairsReachable([...chosen, code])
        return {
          ...languageOption(code),
          selected: isSelected,
          locked: full || unreachable,
          lockedReason: unreachable ? text(cfg.conversationLockedText) : null,
        }
      }),
      startable: chosen.length === selected.length && chosen.length >= cfg.minConversationLanguages && chosen.length <= cfg.maxLanes && pairsReachable(chosen),
    }
  }

  // A set to begin with: the saved one when it can still be used, else the first pair of languages that translate both ways.
  function initialConversation(saved: readonly string[]): string[] {
    if (conversationView(saved).startable) return [...saved]
    for (const a of support.speech_languages) {
      for (const b of support.speech_languages) {
        if (a !== b && pairsReachable([a, b])) return [a, b]
      }
    }
    return []
  }

  function conversationAvailable(): boolean {
    return initialConversation([]).length >= cfg.minConversationLanguages
  }

  function languageListView(): LanguageListView {
    return {
      oneWay: oneWayView(),
      conversation: conversationView([]),
      noLanguageText: support.speech_languages.length === 0 ? text(cfg.noLanguageText) : null,
      conversationAvailable: conversationAvailable(),
    }
  }

  // ---- the running session ----

  function languagesText(lanes: readonly LaneInfo[]): string {
    const first = lanes[0]
    if (first === undefined) return ''
    if (lanes.length === 1) {
      const target = first.target_langs[0]
      return target === undefined || target === first.source_lang
        ? `${text(cfg.subtitlesOnlyLabel)}: ${messages.languageName(first.source_lang)}`
        : `${messages.languageName(first.source_lang)} ${cfg.arrow} ${first.target_langs.map((t) => messages.languageName(t)).join(cfg.languageSeparator)}`
    }
    return lanes.map((l) => messages.languageName(l.source_lang)).join(` ${cfg.conversationArrow} `)
  }

  function activeLanguage(): string | null {
    return currentLanes?.find((l) => l.lane_id === currentActiveLane)?.source_lang ?? null
  }

  // "Đang nghe: Tiếng Việt" / "Không nghe": only for a session with more than one language.
  function listeningSentence(): string | null {
    if (currentLanes === null || currentLanes.length < 2) return null
    const active = activeLanguage()
    return active === null ? text(cfg.notListeningText) : messages.text(cfg.listeningText, { language: messages.languageName(active) })
  }

  function runningSentence(): string {
    if (currentLanes === null || currentLanes.length === 0) return text(cfg.runningText)
    const base = messages.text(cfg.runningWithText, { languages: languagesText(currentLanes) })
    const listening = listeningSentence()
    return listening === null ? base : `${base} ${listening}`
  }

  function listenOptions(): ListenOptionView[] {
    if (currentLanes === null || currentLanes.length < 2) return []
    return currentLanes.map((l) => ({
      laneId: l.lane_id,
      language: l.source_lang,
      label: messages.languageName(l.source_lang),
      ready: l.ready,
      listening: l.lane_id === currentActiveLane,
    }))
  }

  // The languages of the session in the order of its lanes: what is heard first, then what it is translated into (no repeats).
  function sessionLanguages(): string[] {
    if (currentLanes === null) return []
    const all: string[] = []
    for (const lane of currentLanes) for (const code of [lane.source_lang, ...lane.target_langs]) if (!all.includes(code)) all.push(code)
    return all
  }

  function sessionView(): SessionView {
    const running = currentSessionId !== null
    return {
      running,
      sessionId: currentSessionId,
      stopping: running && currentStopping,
      recordsText: running && currentRecordsText,
      runningText: running ? runningSentence() : null,
      listenOptions: running ? listenOptions() : [],
      listeningText: running ? listeningSentence() : null,
      sessionLanguages: running ? sessionLanguages() : [],
      canStart: !running,
      canStop: running,
    }
  }

  function emitSession(): void {
    const view = sessionView()
    for (const listener of sessionListeners) listener(view)
  }

  function withEarlyReady(sessionId: string, lanes: LaneInfo[] | null): LaneInfo[] | null {
    const early = readyEarly.get(sessionId)
    return lanes === null || early === undefined ? lanes : lanes.map((l) => (early.has(l.lane_id) && !l.ready ? { ...l, ready: true } : l))
  }

  function setRunning(sessionId: string, lanes: LaneInfo[] | null, activeLane: number | null, recordsText: boolean): void {
    if (sessionId !== currentSessionId) currentStopping = false
    currentSessionId = sessionId
    currentLanes = withEarlyReady(sessionId, lanes)
    currentActiveLane = activeLane
    currentRecordsText = recordsText
    emitSession()
  }

  function setStopped(): void {
    readyEarly.clear()
    currentStopping = false
    currentSessionId = null
    currentLanes = null
    currentActiveLane = null
    currentRecordsText = false
    emitSession()
  }

  function resolveDevice(id: string): { name: string | null; hostApi: string | null } | null {
    if (id === cfg.defaultDeviceId) return { name: null, hostApi: null }
    const hit = devices.find((d) => deviceId(d) === id)
    return hit === undefined ? null : { name: hit.name, hostApi: hit.host_api }
  }

  // ---- results ----

  function rejected(error: ErrorBody): ViewResult<never> {
    const own = cfg.errorMessages[error.code]
    const common = (messages.errors as Record<string, string>)[error.code]
    return systemRejection(error, own !== undefined ? text(own) : (common ?? messages.contractViolation))
  }

  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(r.error)
      case 'unreachable':
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  function laneFailureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    if (r.kind !== 'declared_error') return failureOf(r)
    const own = cfg.laneErrorMessages[r.error.code]
    return own === undefined ? failureOf(r) : systemRejection(r.error, text(own))
  }

  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  // ---- the frame stream tells when the engine ended (or started) a session by itself ----

  // The set of installed packs changed (a pack was added, removed or checked): read the languages again and rebuild the choices.
  // Only worth a call while a screen listens; prepare() rebuilds them anyway when the set-up screen opens.
  adapters.subscribePacksChanged(() => {
    if (languageListeners.size === 0) return
    void adapters.getLanguageSupport().then((read) => {
      if (read.kind !== 'ok') return // the old choices stay; the next prepare() shows the failure
      support = read.data
      const view = languageListView()
      for (const listener of [...languageListeners]) listener(view)
    })
  })

  adapters.subscribeFrames((frame: StreamFrame) => {
    if (frame.notice === null) return
    const effect = cfg.noticeEffects[frame.notice.code]
    if (effect === 'ended') setStopped()
    else if (effect === 'running' && currentSessionId !== frame.notice.session_id) {
      // A session another card started: its lanes and log_text are only in GET /session/current.
      const sessionId = frame.notice.session_id
      setRunning(sessionId, currentLanes, currentActiveLane, currentRecordsText)
      void adapters.getSessionState().then((state) => {
        if (state.kind !== 'ok' || state.data.current === null || state.data.current.session_id !== sessionId) return
        if (currentSessionId !== sessionId) return
        setRunning(sessionId, state.data.current.lanes, state.data.current.active_lane_id, state.data.current.log_text)
      })
    } else if (frame.notice.code === 'lane_ready') {
      const lane = laneOfDetail(frame.notice.detail)
      if (lane === undefined || lane === 'none') return
      const sessionId = frame.notice.session_id
      const early = readyEarly.get(sessionId) ?? new Set<number>()
      early.add(lane)
      readyEarly.set(sessionId, early)
      if (currentSessionId !== sessionId || currentLanes === null) return // set when the answer of the start arrives
      currentLanes = withEarlyReady(sessionId, currentLanes)
      emitSession()
    } else if (frame.notice.code === 'lane_switched' && currentSessionId === frame.notice.session_id) {
      const lane = laneOfDetail(frame.notice.detail)
      if (lane !== undefined && (lane === 'none' || currentLanes?.some((l) => l.lane_id === lane) === true)) {
        // the detail says which language is heard now
        currentActiveLane = lane === 'none' ? null : lane
        emitSession()
        return
      }
      // a detail that cannot be read: ask the engine
      void adapters.getSessionState().then((state) => {
        if (state.kind !== 'ok' || state.data.current === null || state.data.current.session_id !== currentSessionId) return
        setRunning(state.data.current.session_id, state.data.current.lanes, state.data.current.active_lane_id, state.data.current.log_text)
      })
    }
  })

  // 'lane=2' -> 2, 'lane=none' -> 'none', anything else -> undefined.
  function laneOfDetail(detail: string | null): number | 'none' | undefined {
    const match = detail === null ? null : detailPattern.exec(detail)
    if (match === null || match[1] === undefined) return undefined
    return match[1] === 'none' ? 'none' : Number(match[1])
  }

  // One POST /session/lane for the language to hear (null = none). Refuses what the engine would answer 409/404 to, with no call (D2).
  async function switchTo(laneId: number | null): Promise<ViewResult<ListenView>> {
    if (currentSessionId === null || currentLanes === null) return laneFailureOf({ kind: 'declared_error', label: 404, error: { code: 'ERR_NOT_FOUND', message: '', details: null } })
    if (laneId !== null) {
      const lane = currentLanes.find((l) => l.lane_id === laneId)
      if (lane === undefined) return rejectInput({ laneId: 'not_in_list' })
      if (!lane.ready) return rejectInput({ laneId: 'not_in_list' })
    }
    const sessionId = currentSessionId
    const r = await adapters.setActiveLane({ session_id: sessionId, lane_id: laneId })
    if (r.kind !== 'ok') return laneFailureOf(r)
    if (currentSessionId === sessionId) {
      currentActiveLane = r.data.active_lane_id
      emitSession()
    }
    return { kind: 'ok', view: { activeLaneId: r.data.active_lane_id, listeningText: listeningSentence() } }
  }

  async function concludeStopAfterTimeout(sessionId: string): Promise<ViewResult<StopView>> {
    const state = await adapters.getSessionState()
    if (state.kind === 'ok' && !(state.data.active && state.data.current !== null && state.data.current.session_id === sessionId)) {
      setStopped()
      return { kind: 'ok', view: { text: text(cfg.stopTexts.user_stop) } }
    }
    // still running (or not known): "stopping" until a notice says it ended, or the person presses stop again
    if (currentSessionId === sessionId) {
      currentStopping = true
      emitSession()
    }
    return { kind: 'ok', view: { text: text(cfg.stoppingText) } }
  }

  // Switches are done one at a time.
  let queue: Promise<unknown> = Promise.resolve()
  function queued<T>(run: () => Promise<T>): Promise<T> {
    const next = queue.then(run, run)
    queue = next.catch(() => undefined)
    return next
  }

  function unchanged(): ViewResult<ListenView> {
    return { kind: 'ok', view: { activeLaneId: currentActiveLane, listeningText: listeningSentence() } }
  }

  // The one-way choice that can still be used: the saved one, else the first language heard with its first target.
  function initialOneWay(savedSource: string | null, savedTarget: string | null): { source: string; target: string } {
    const view = oneWayView()
    const source = view.sources.find((o) => o.code === savedSource)?.code ?? view.sources[0]?.code ?? ''
    const targets = view.targets[source] ?? []
    const target = targets.find((o) => o.code === savedTarget)?.code ?? targets[0]?.code ?? ''
    return { source, target }
  }

  return {
    // Only the running session, from GET /session/current: what a page that does not list micros needs to know (it never lists
    // micros or packs). The label "Đang ghi chữ để đo" comes from the log_text of that session (plan U-004 H6).
    async readSession(): Promise<ViewResult<SessionView>> {
      const state = await adapters.getSessionState()
      if (state.kind !== 'ok') return failureOf(state)
      if (state.data.active && state.data.current !== null) {
        setRunning(state.data.current.session_id, state.data.current.lanes, state.data.current.active_lane_id, state.data.current.log_text)
      } else setStopped()
      return { kind: 'ok', view: sessionView() }
    },

    async prepare(): Promise<ViewResult<SetupView>> {
      const listed = await adapters.listDevices()
      if (listed.kind !== 'ok') return failureOf(listed)
      const languages = await adapters.getLanguageSupport()
      if (languages.kind !== 'ok') return failureOf(languages)
      const state = await adapters.getSessionState()
      if (state.kind !== 'ok') return failureOf(state)
      const saved = await adapters.loadSavedSelection() // null: not readable, the defaults are used

      devices = listed.data
      support = languages.data
      measurementMode = saved?.measurementMode ?? false
      if (state.data.active && state.data.current !== null) {
        currentSessionId = state.data.current.session_id
        currentLanes = withEarlyReady(state.data.current.session_id, state.data.current.lanes)
        currentActiveLane = state.data.current.active_lane_id
        currentRecordsText = state.data.current.log_text
      } else {
        currentSessionId = null
        currentLanes = null
        currentActiveLane = null
        currentRecordsText = false
        currentStopping = false
      }
      emitSession()

      const options = deviceOptions()
      const savedDevice = saved === null || saved.deviceName === null ? undefined : devices.find((d) => d.name === saved.deviceName && (saved.hostApi === null || d.host_api === saved.hostApi))
      const selectedDeviceId = savedDevice === undefined ? cfg.defaultDeviceId : deviceId(savedDevice)
      const oneWay = initialOneWay(saved?.sourceLang ?? null, saved?.targetLang ?? null)
      const conversationSet = initialConversation(saved?.conversationLanguages ?? [])
      const available = conversationAvailable()
      return {
        kind: 'ok',
        view: {
          devices: options,
          selectedDeviceId,
          oneWay: oneWayView(),
          conversation: conversationView(conversationSet),
          selectedMode: saved?.sessionMode === 'conversation' && available ? 'conversation' : 'one_way',
          selectedSourceLang: oneWay.source,
          selectedTargetLang: oneWay.target,
          selectedConversationLanguages: conversationSet,
          noLanguageText: support.speech_languages.length === 0 ? text(cfg.noLanguageText) : null,
          conversationAvailable: available,
          probeReminder: text(cfg.probeReminder),
          micBlocked: { text: text(cfg.probeTexts.open_failed.text), guide: messages.guides.micPermission },
          session: sessionView(),
        },
      }
    },

    // The conversation mode as a set of languages being built allows it (a pure question, no call).
    evaluateConversation(selected: readonly string[]): ConversationView {
      return conversationView(selected)
    },

    async refreshDevices(selectedId: string): Promise<ViewResult<DeviceListView>> {
      const listed = await adapters.listDevices()
      if (listed.kind !== 'ok') return failureOf(listed)
      devices = listed.data
      const options = deviceOptions()
      return {
        kind: 'ok',
        view: { devices: options, selectedDeviceId: options.some((o) => o.id === selectedId) ? selectedId : cfg.defaultDeviceId },
      }
    },

    async probe(draft: DeviceDraft): Promise<ViewResult<ProbeView>> {
      const device = resolveDevice(draft.deviceId)
      if (device === null) return rejectInput({ deviceId: 'not_in_list' })
      const r = await adapters.probeDevice({ device_name: device.name, host_api: device.hostApi, duration_ms: cfg.probeDurationMs })
      if (r.kind !== 'ok') return failureOf(r)
      const entry = cfg.probeTexts[r.data.status]
      const rms = r.data.rms_dbfs
      const fraction = rms === null ? null : Math.min(1, Math.max(0, (rms - cfg.meterFloorDbfs) / (0 - cfg.meterFloorDbfs)))
      return {
        kind: 'ok',
        view: {
          status: r.data.status,
          severity: entry.severity,
          statusText: text(entry.text),
          levelFraction: fraction,
          qualityNote: r.data.low_quality_bluetooth_suspected ? text(cfg.bluetoothNote) : null,
          guide: cfg.probeGuides[r.data.status] ? messages.guides.micPermission : null,
        },
      }
    },

    async start(draft: StartDraft): Promise<ViewResult<SessionView>> {
      const device = resolveDevice(draft.deviceId)
      const errors: Record<string, InputFormatCode> = {}
      if (device === null) errors.deviceId = 'not_in_list'
      let lanes: LaneRequest[] = []
      if (draft.mode === 'one_way') {
        const target = oneWayView().targets[draft.sourceLang]?.find((o) => o.code === draft.targetLang)
        if (!support.speech_languages.includes(draft.sourceLang)) errors.sourceLang = 'not_in_list'
        else if (target === undefined) errors.targetLang = 'not_in_list'
        else lanes = [{ source_lang: draft.sourceLang, target_langs: [draft.targetLang] }]
      } else if (!conversationView(draft.conversationLanguages).startable) errors.conversationLanguages = 'not_in_list'
      else lanes = buildConversationLanes(draft.conversationLanguages)
      if (device === null || Object.keys(errors).length > 0) return rejectInput(errors)

      await adapters.saveSelection({
        sourceLang: draft.sourceLang,
        targetLang: draft.targetLang,
        sessionMode: draft.mode,
        conversationLanguages: [...draft.conversationLanguages],
        deviceName: device.name,
        hostApi: device.hostApi,
      })
      const request: SessionRequest = {
        source: {
          kind: 'microphone',
          device_name: device.name,
          host_api: device.hostApi,
          file_path: null,
          realtime_factor: cfg.microphoneRealtimeFactor,
        },
        lanes,
        log_text: measurementMode,
      }
      let r = await adapters.startSession(request)
      let retries = 0
      while (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_READY' && retries < cfg.notReadyRetries) {
        retries += 1
        if (!(await adapters.ensureMachineProfile())) break
        r = await adapters.startSession(request)
      }
      if (r.kind !== 'ok') return failureOf(r)
      setRunning(r.data.session_id, r.data.lanes, r.data.active_lane_id, r.data.log_text)
      return { kind: 'ok', view: sessionView() }
    },

    async stop(): Promise<ViewResult<StopView>> {
      if (currentSessionId === null) return { kind: 'ok', view: { text: text(cfg.stopTexts.user_stop) } }
      const sessionId = currentSessionId
      const r = await adapters.stopSession({ session_id: sessionId })
      if (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_FOUND') setStopped() // it is gone already
      // The answer did not come within the wait (plan U-007b D8): the engine may still be finishing, so the connection is not called lost.
      // Ask what the engine says now; only then is it known whether the session ended.
      if (r.kind === 'unreachable' && isTimeoutReason(r.reason)) return concludeStopAfterTimeout(sessionId)
      if (r.kind !== 'ok') return failureOf(r)
      setStopped()
      return { kind: 'ok', view: { text: text(cfg.stopTexts[r.data.ended_reason]) } }
    },

    // The person chooses the language to hear (laneId) or none (null). A language that is not ready, or not in the session, is
    // refused here with no call: the engine's 409 only guards against a wrong call.
    setActiveLane(laneId: number | null): Promise<ViewResult<ListenView>> {
      return queued(() => switchTo(laneId))
    },

    // The person pressed the button of a language (or its number): the language not heard yet becomes the one heard; the one heard
    // is switched off (nobody listens). Presses are done one after another, each one judged by the state the previous one left.
    // A language that is not ready, or not in the session, is left alone: no call, no complaint (D2).
    pressLane(laneId: number): Promise<ViewResult<ListenView>> {
      return queued(() => {
        const lane = currentLanes === null || currentLanes.length < 2 ? undefined : currentLanes.find((l) => l.lane_id === laneId)
        if (lane === undefined || !lane.ready) return Promise.resolve(unchanged())
        return switchTo(lane.lane_id === currentActiveLane ? null : lane.lane_id)
      })
    },

    // The N-th language of the session (1 = the first), by the number key.
    pressPosition(position: number): Promise<ViewResult<ListenView>> {
      return queued(() => {
        const lane = currentLanes === null || currentLanes.length < 2 ? undefined : currentLanes[position - 1]
        if (lane === undefined || !lane.ready) return Promise.resolve(unchanged())
        return switchTo(lane.lane_id === currentActiveLane ? null : lane.lane_id)
      })
    },

    // The next language that is ready after the one heard, round and back to the first; from "nobody listens" the first one that is ready.
    // When no other language is ready nothing changes.
    pressNext(): Promise<ViewResult<ListenView>> {
      return queued(() => {
        const all = currentLanes
        if (all === null || all.length < 2) return Promise.resolve(unchanged())
        const heard = all.findIndex((l) => l.lane_id === currentActiveLane)
        for (let step = 1; step <= all.length; step += 1) {
          const candidate = all[(heard + step + all.length) % all.length]
          if (candidate === undefined || !candidate.ready) continue
          if (candidate.lane_id === currentActiveLane) break
          return switchTo(candidate.lane_id)
        }
        return Promise.resolve(unchanged())
      })
    },

    subscribeLanguages(listener: (view: LanguageListView) => void): () => void {
      languageListeners.add(listener)
      return () => {
        languageListeners.delete(listener)
      }
    },

    subscribeSession(listener: (view: SessionView) => void): () => void {
      sessionListeners.add(listener)
      listener(sessionView())
      return () => {
        sessionListeners.delete(listener)
      }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput,

    // Pure rules of the set-up page (U-025: moved from screens): what the page says about the microphone, and the session clock.
    initialMicFacts: (): MicFacts => NO_MIC_FACTS,
    micFactsReducer,
    micIssueOf,
    probeNoticeOf,
    startNoticeOf,
    sessionStartMs,
    formatElapsed,
  }
}

export type ChooseSessionServices = ReturnType<typeof createChooseSessionServices>
export type { Direction, SessionMode }
