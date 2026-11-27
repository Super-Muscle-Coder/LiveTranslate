// ===WCA-CHECKPOINT-START===
// workflow: connect_engine
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: connect_engine-EXP-001
//     content: >
//       Authentication is probed over HTTP (GET /session/current, a read-only declared endpoint) before the WebSocket
//       opens, and again after a handshake that never opened: browsers hide the HTTP status of a refused upgrade, so a
//       403 (bad token) and a dead engine both look like close code 1006. The probe tells them apart.
//   - id: connect_engine-EXP-002
//     content: >
//       U-004: the close codes are now in the contract (shared_values.subtitle_stream_close_codes). `replaced` (1000) means
//       another connection with the same client_id took ours over: make a new client_id (stored for this tab), open once more,
//       and if it is replaced again within 10 s stop (a second window really shares the connection). Our own deliberate close
//       also uses 1000 but resets the socket id first, so its close event is ignored as stale (checked by generation).
//   - id: connect_engine-EXP-004
//     content: >
//       U-004: engine_stopping (1001) reconnects at most 5 times (the attempt counter is shared with the 10 of an unreachable
//       engine; the smaller limit applies while `stopping` is set) and says "Engine đã tắt."; after that the failure text tells the
//       person to open the app again, because a new engine has a new port and token and this page cannot find it. message_too_big
//       (1009) is our own fault: counted as a contract violation, then reconnect. try_later (1013) and 1006 reconnect as before.
//       The engine refuses a connection beyond the maximum BEFORE the handshake (HTTP 403, like a bad token), so a browser cannot
//       tell it from 1006 and no branch exists for it.
//   - id: connect_engine-EXP-003
//     content: >
//       Every event from a socket or timer is checked against the current socket id / generation, so a late callback of
//       a superseded connection cannot change the state of the new one.
//   - id: connect_engine-EXP-U006e
//     content: >
//       U-006e Q3 (contract 1.3.0): GET /subtitles/transcript is read before EVERY opening of the stream (connect, reconnect, new client_id
//       after `replaced`); the listeners (show_subtitles through Main) get the transcript, and the stream is opened with last_seq = the
//       transcript's last_seq. A failed read opens the stream as before (last seq seen). Choice: reconnects always reload (not only long
//       outages): one path, and the text on the board can never differ from the engine's after a reconnect.
//   - id: connect_engine-EXP-U006b
//     content: >
//       U-006b R5: retryNow() is the action of the lost-connection dialog's "Thử lại ngay": a pending back-off wait is cancelled and the socket opens at once; idle / failed connect again from the start (same as connect()); an attempt already running or an open connection is left alone.
//   - id: connect_engine-EXP-U007b
//     content: >
//       U-007b: every sentence of this workflow (phase labels, failure sentences, session text, error sentences) is a dictionary key in Configs and is read through
//       messages.text() when the view is built, so the connection page follows the interface language; numbers follow it too.
//
//   - id: connect_engine-EXP-008
//     content: >
//       U-013 (17/11/2026): its copy of shared_values.max_lanes is 3 (CONNECT_ENGINE_CONFIGS.maxLanes; the lane count of a session_started frame is checked
//       against it). contract_conformance.test.ts compares it with data_schema.yaml, which is pinned at 2.8.0 (the value is still 3 there). choose_session keeps a second copy of the same
//       value; both are compared with the YAML by their own tests. Nothing else in this workflow changed after U-007b.
//
// UNSOLVED_PROBLEMS:
//   - id: connect_engine-PROB-001
//     content: >
//       RESOLVED by contract 1.2.0 (U-004): the close codes are in shared_values and Configs compares them with the YAML.
//     attempts: []
//   - id: connect_engine-PROB-002
//     content: >
//       Frame validation (stream_message) was tested against shapes derived from the contract only; no real frame was
//       observed because POST /session/start returns 503 until E-008.
//     attempts: []
//
// EVIDENCE:
//   - claim: >
//       [connect_engine-EV-002]
//       2026-10-27 (U-004): tests for replaced (new client_id, one reconnect; second within 10 s stops; after 10 s reconnects again),
//       1001 (message, at most 5 reconnects, then the failure text), 1009 (violation counted, reconnect), 1013, session_stopped
//       (immediate), close codes equal to the YAML. Bite: same client_id after replaced, endless 1001, session_stopped without
//       effect - all caught (npm run check: see main-EV-011).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-27
//   - claim: >
//       [connect_engine-EV-001]
//       2026-10-25 (U-002): `npm run check` x3 exit 0. New tests: fresh client_id for a tab opened with a fragment (adapters),
//       notice effects on the session state and the periodic re-read of GET /session/current (services). Real run: the
//       engine log had three different client_ids for three tabs and the page showed no "replaced" (see main-EV-008).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//
// NOTES:
//   - content: >
//       U-006b evidence, 2026-11-01: `npm run check` x3 exit 0 (Node of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 67 files, 1177 tests each run (baseline at the start of U-006b: 61 files, 1098). retry_now.test.ts 5 (wait skipped, no double attempt, failed connects again, still failing says so, open/connecting untouched).
//     written_at: 2026-11-01
//   - content: >
//       U-002: acknowledgeOnReceipt is now false. Session state comes from the frame stream (notice effects in Configs)
//       and from GET /session/current at connect and on every clock probe (F3 of U-001). The connection itself is kept by
//       the app root (screens), not by the status page.
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForErrorKey, systemRejection } from '../../shared/results'
import type { ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { TimerHandle } from '../../shared/resources'
import type { ConnectEngineAdapters } from './adapters'
import type { ConnectEngineConfigs } from './configs'
import type {
  AckView,
  ConnectionPhase,
  ConnectionView,
  FailureReason,
  SessionState,
  SessionTranscript,
  StreamMessage,
  Subscription,
} from './entities'

export function createConnectEngineServices(
  adapters: ConnectEngineAdapters,
  cfg: ConnectEngineConfigs,
  messages: ResultMessages,
) {
  // the number format follows the interface language of the moment
  const numbers = { format: (value: number): string => new Intl.NumberFormat(cfg.displayLocales[messages.language()] ?? cfg.displayLocales.vi).format(value) }

  let phase: ConnectionPhase = 'idle'
  let failure: FailureReason | null = null
  let clientId: string | null = null
  let sessionActive: boolean | null = null
  let framesReceived = 0
  let lastSeq: number = cfg.initialLastSeq
  let violations = 0
  let clockOffsetMs: number | null = null
  let roundTripMs: number | null = null
  let attempt = 0
  let stopping = false // the engine said it is shutting down (1001): fewer reconnects, own wording
  let lastReplacedAt: number | null = null
  let subscription: Subscription | null = null
  let socketId = 0 // id of the socket whose events count; 0 = none
  let socketCounter = 0
  let generation = 0 // bumped by every connect/disconnect/failure so late async results are dropped
  let retryTimer: TimerHandle | null = null
  let probeTimer: TimerHandle | null = null
  const stateListeners = new Set<(view: ConnectionView) => void>()
  const frameListeners = new Set<(frame: StreamMessage) => void>()
  const transcriptListeners = new Set<(transcript: SessionTranscript) => void>()

  function messageFor(code: string): string {
    return sentenceForErrorKey(code, cfg.errorMessages, messages)
  }

  function buildView(): ConnectionView {
    const sessionText =
      messages.text(sessionActive === null ? cfg.sessionTexts.unknown : sessionActive ? cfg.sessionTexts.active : cfg.sessionTexts.inactive)
    return {
      phase,
      severity: cfg.severities[phase],
      phaseLabel: messages.text(cfg.phaseLabels[phase]),
      statusMessage:
        failure !== null ? messages.text(cfg.failureMessages[failure]) : stopping && phase === 'reconnecting' ? messages.text(cfg.engineStoppingText) : null,
      clientIdText: clientId ?? cfg.notMeasuredText,
      framesReceivedText: numbers.format(framesReceived),
      lastSeqText: framesReceived === 0 ? cfg.notMeasuredText : numbers.format(lastSeq),
      clockOffsetText: clockOffsetMs === null ? cfg.notMeasuredText : `${numbers.format(clockOffsetMs)} ms`,
      roundTripText: roundTripMs === null ? cfg.notMeasuredText : `${numbers.format(roundTripMs)} ms`,
      sessionText,
      violationsText: numbers.format(violations),
      canConnect: phase === 'idle' || phase === 'failed',
      canDisconnect: phase !== 'idle',
    }
  }

  function emit(): void {
    const view = buildView()
    for (const listener of stateListeners) listener(view)
  }

  function stopTimers(): void {
    if (retryTimer !== null) adapters.cancel(retryTimer)
    if (probeTimer !== null) adapters.cancel(probeTimer)
    retryTimer = null
    probeTimer = null
  }

  function dropSocket(code: number, reason: string): void {
    const current = subscription
    subscription = null
    socketId = 0 // its close event is now stale
    if (current !== null) current.close(code, reason)
  }

  function enterFailed(reason: FailureReason): void {
    generation += 1
    stopTimers()
    dropSocket(cfg.ownCloseCode, 'failed')
    phase = 'failed'
    failure = reason
    emit()
  }

  function scheduleReconnect(): void {
    attempt += 1
    if (stopping && attempt > cfg.engineStoppingMaxAttempts) {
      enterFailed('engine_stopped')
      return
    }
    if (attempt > cfg.reconnect.maxAttempts) {
      enterFailed('unreachable')
      return
    }
    phase = 'reconnecting'
    const delay = Math.min(cfg.reconnect.maxDelayMs, cfg.reconnect.initialDelayMs * cfg.reconnect.factor ** (attempt - 1))
    const myGeneration = generation
    retryTimer = adapters.after(delay, () => {
      retryTimer = null
      if (myGeneration !== generation) return
      void openSocket()
    })
    emit()
  }

  // After a handshake that never opened: ask over HTTP why.
  async function diagnoseFailedHandshake(): Promise<void> {
    const myGeneration = generation
    const probe = await adapters.getSessionState()
    if (myGeneration !== generation) return
    switch (probe.kind) {
      case 'ok':
        sessionActive = probe.data.active
        scheduleReconnect()
        return
      case 'declared_error':
        if (probe.error.code === 'ERR_UNAUTHORIZED') enterFailed('unauthorized')
        else scheduleReconnect()
        return
      case 'unreachable':
        scheduleReconnect()
        return
      case 'contract_violation':
        enterFailed('contract_violation')
        return
      default:
        assertNever(probe)
    }
  }

  function handleFrame(frame: StreamMessage): void {
    framesReceived += 1
    if (frame.seq > lastSeq) lastSeq = frame.seq
    if (frame.notice !== null) {
      const effect = cfg.noticeSessionEffects[frame.notice.code]
      if (effect === 'active') sessionActive = true
      else if (effect === 'inactive') sessionActive = false
    }
    for (const listener of frameListeners) listener(frame)
    if (cfg.acknowledgeOnReceipt) {
      const sessionId = frame.subtitle?.session_id ?? frame.notice?.session_id ?? null
      if (sessionId !== null) sendAck(frame.seq, sessionId)
    }
    emit()
  }

  function sendAck(seq: number, sessionId: string): boolean {
    if (subscription === null || clientId === null) return false
    return subscription.sendRenderAck({
      client_id: clientId,
      session_id: sessionId,
      seq,
      rendered_wall_ms: adapters.nowWallMs(),
    })
  }

  // Another connection with the same client_id replaced ours (a duplicated tab copies sessionStorage). Take a new id and
  // open once more; replaced again within the window means a second window really shares the connection.
  function handleReplaced(): void {
    const now = adapters.nowWallMs()
    if (lastReplacedAt !== null && now - lastReplacedAt <= cfg.replacedRetryWindowMs) {
      enterFailed('replaced')
      return
    }
    lastReplacedAt = now
    clientId = adapters.renewClientId()
    attempt = 0
    void openSocket()
    emit()
  }

  // U-006e (contract 1.3.0): the text of the session from its start is read BEFORE the stream opens, every time it opens (first
  // connect, reconnect, a new client_id after `replaced`), and the stream is asked to continue from the transcript's own last_seq: no
  // sentence is missed and none comes twice. When the transcript cannot be read the stream opens as before, from the last seq seen.
  async function openSocket(): Promise<void> {
    if (clientId === null) return
    socketCounter += 1
    const mine = socketCounter
    socketId = mine
    phase = attempt === 0 ? 'connecting' : 'reconnecting'
    const transcript = await adapters.getTranscript()
    if (mine !== socketId || clientId === null) return // the connection was dropped or superseded while we waited
    switch (transcript.kind) {
      case 'ok':
        lastSeq = transcript.data.last_seq
        for (const listener of transcriptListeners) listener(transcript.data)
        break
      case 'contract_violation':
        violations += 1
        break
      case 'declared_error':
      case 'unreachable':
        break // the stream below reports what is wrong with the connection
      default:
        assertNever(transcript)
    }
    subscription = adapters.openSubscription(
      { client_id: clientId, last_seq: lastSeq },
      {
        onOpen: () => {
          if (mine !== socketId) return
          attempt = 0
          stopping = false
          phase = 'open'
          failure = null
          emit()
        },
        onFrame: (result) => {
          if (mine !== socketId) return
          switch (result.kind) {
            case 'ok':
              handleFrame(result.data)
              return
            case 'contract_violation':
            case 'declared_error':
            case 'unreachable':
              violations += 1
              emit()
              return
            default:
              assertNever(result)
          }
        },
        onClose: (closure) => {
          if (mine !== socketId) return
          subscription = null
          socketId = 0
          if (!closure.wasOpen) {
            void diagnoseFailedHandshake()
            return
          }
          const codes = cfg.subtitleStreamCloseCodes
          if (closure.code === codes.replaced) handleReplaced()
          else if (closure.code === codes.engine_stopping) {
            stopping = true
            scheduleReconnect()
          } else if (closure.code === codes.message_too_big) {
            violations += 1 // a message this page sent was too big: our own fault, not the engine's; the adapter logged it
            scheduleReconnect()
          } else scheduleReconnect() // try_later (1013), 1006 and anything else
        },
      },
    )
  }

  async function refreshSessionState(myGeneration: number): Promise<void> {
    const state = await adapters.getSessionState()
    if (myGeneration !== generation) return
    if (state.kind === 'ok') {
      sessionActive = state.data.active
      emit()
    }
  }

  async function runClockProbe(rereadSession: boolean): Promise<void> {
    if (clientId === null) return
    const myGeneration = generation
    const sentAt = adapters.nowWallMs()
    const reply = await adapters.probeClock({ client_id: clientId, client_wall_ms: sentAt })
    if (myGeneration !== generation) return
    switch (reply.kind) {
      case 'ok':
        roundTripMs = adapters.nowWallMs() - sentAt
        if (rereadSession) void refreshSessionState(myGeneration) // a user stop sends no notice, so the periodic probe also re-reads the session
        // Same definition as the engine's clock_offset_estimated: client clock minus engine clock (one way).
        clockOffsetMs = reply.data.client_wall_ms - reply.data.engine_wall_ms
        emit()
        return
      case 'declared_error':
        if (reply.error.code === 'ERR_UNAUTHORIZED') enterFailed('unauthorized')
        return
      case 'unreachable':
      case 'contract_violation':
        return // the socket's own close event reports connection loss; the adapter already logged the violation
      default:
        assertNever(reply)
    }
  }

  function startClockProbing(): void {
    void runClockProbe(false) // right after connect: the connect probe has just read the session
    probeTimer = adapters.every(cfg.clockProbeIntervalMs, () => void runClockProbe(true))
  }

  function rejectedFrom(error: ErrorBody): ViewResult<ConnectionView> {
    return systemRejection(error, messageFor(error.code))
  }

  async function connect(): Promise<ViewResult<ConnectionView>> {
    if (phase === 'connecting' || phase === 'open' || phase === 'reconnecting') return { kind: 'ok', view: buildView() }
    generation += 1
    const myGeneration = generation
    stopTimers()
    dropSocket(cfg.ownCloseCode, 'reconnect')
    failure = null
    attempt = 0
    stopping = false
    lastReplacedAt = null
    phase = 'connecting'
    clientId = adapters.ensureClientId()
    emit()

    const probe = await adapters.getSessionState()
    if (myGeneration !== generation) return { kind: 'ok', view: buildView() } // superseded by disconnect

    switch (probe.kind) {
      case 'ok': {
        const state: SessionState = probe.data
        sessionActive = state.active
        await openSocket()
        if (myGeneration !== generation) return { kind: 'ok', view: buildView() } // superseded by disconnect
        emit()
        startClockProbing()
        return { kind: 'ok', view: buildView() }
      }
      case 'declared_error':
        enterFailed(probe.error.code === 'ERR_UNAUTHORIZED' ? 'unauthorized' : 'server_error')
        return rejectedFrom(probe.error)
      case 'unreachable':
        enterFailed('unreachable')
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        enterFailed('contract_violation')
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(probe)
    }
  }

  // U-006b R5: the "Thử lại ngay" of the lost-connection dialog. While waiting for the next automatic attempt it skips the wait;
  // when the connection is down for good (idle / failed) it connects again; otherwise (an attempt is already running, or the
  // connection is open) there is nothing to do.
  async function retryNow(): Promise<ViewResult<ConnectionView>> {
    if (phase === 'reconnecting' && retryTimer !== null) {
      adapters.cancel(retryTimer)
      retryTimer = null
      void openSocket()
      emit()
      return { kind: 'ok', view: buildView() }
    }
    if (phase === 'idle' || phase === 'failed') return connect()
    return { kind: 'ok', view: buildView() }
  }

  return {
    connect,
    retryNow,

    disconnect(): ViewResult<ConnectionView> {
      generation += 1
      stopTimers()
      dropSocket(cfg.ownCloseCode, 'client closed')
      phase = 'idle'
      failure = null
      attempt = 0
      stopping = false
      lastReplacedAt = null
      emit()
      return { kind: 'ok', view: buildView() }
    },

    subscribeState(listener: (view: ConnectionView) => void): () => void {
      stateListeners.add(listener)
      listener(buildView())
      return () => {
        stateListeners.delete(listener)
      }
    },

    onFrame(listener: (frame: StreamMessage) => void): () => void {
      frameListeners.add(listener)
      return () => {
        frameListeners.delete(listener)
      }
    },

    onTranscript(listener: (transcript: SessionTranscript) => void): () => void {
      transcriptListeners.add(listener)
      return () => {
        transcriptListeners.delete(listener)
      }
    },

    // A screen calls this after it has painted frame `seq`.
    acknowledgeRender(seq: number, sessionId: string): ViewResult<AckView> {
      return { kind: 'ok', view: { sent: sendAck(seq, sessionId) } }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type ConnectEngineServices = ReturnType<typeof createConnectEngineServices>
