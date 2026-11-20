// Entities of `connect_engine`: types only. Field names are the contract's, verbatim
// (data_schema.yaml v2.3.0). tests/contract_conformance.test.ts compares them with the YAML.
import type { CallResult } from '../../shared/results'

// --- Data received from the engine (output: extra fields are dropped by Adapters) ---

// Realises data_schema `tier_name`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `lane_id` (v2.0.0): the number of a lane in a session, from 1.
export type LaneId = number

// Realises data_schema `lane_info` (v2.0.0).
export type LaneInfo = {
  lane_id: LaneId
  source_lang: string
  target_langs: string[]
  pivot_used: boolean
  ready: boolean
}

// Realises data_schema `session_started` (v2.0.0: lanes and active_lane_id replace direction and pivot_used).
export type SessionStarted = {
  session_id: string
  lanes: LaneInfo[]
  active_lane_id: LaneId | null
  partials_enabled: boolean
  tier: TierName
  log_path: string
  log_text: boolean
}

// Realises data_schema `session_state` (GET /session/current).
export type SessionState = {
  active: boolean
  current: SessionStarted | null
}

// Realises data_schema `display_item`.
export type DisplayItem = {
  session_id: string
  lane_id: LaneId
  kind: 'source_partial' | 'source_final' | 'translation'
  segment_id: number
  language: string
  text: string
  stable_prefix_chars: number | null
  stream_ms: number
}

// Realises data_schema `notice_code`.
export type NoticeCode =
  | 'lane_ready'
  | 'lane_switched'
  | 'session_ready'
  | 'source_ended'
  | 'session_stopped'
  | 'mic_silent'
  | 'mic_lost'
  | 'mic_recovered'
  | 'audio_dropped'
  | 'low_quality_microphone'
  | 'partials_paused_overload'
  | 'mt_fallback_active'
  | 'recognition_failed'
  | 'translation_failed'

// Realises data_schema `session_notice`.
export type SessionNotice = {
  session_id: string
  level: 'info' | 'warn' | 'error'
  code: NoticeCode
  detail: string | null
  stream_ms: number | null
}

// Realises data_schema `stream_message` (one JSON text frame on WS /ws/subtitles).
export type StreamMessage = {
  seq: number
  channel: 'subtitle' | 'notice'
  engine_wall_ms: number
  subtitle: DisplayItem | null
  notice: SessionNotice | null
}

// Realises data_schema `session_transcript` (GET /subtitles/transcript).
export type SessionTranscript = {
  session_id: string | null
  last_seq: number
  truncated: boolean
  messages: StreamMessage[]
}

// Realises data_schema `clock_probe_reply`.
export type ClockProbeReply = {
  client_wall_ms: number
  engine_wall_ms: number
}

// --- Data sent to the engine (input: exactly the contract's fields) ---

// Realises data_schema `subscribe_request` (query string of WS /ws/subtitles, token added by the platform resource).
export type SubscribeRequest = {
  client_id: string
  last_seq: number
}

// Realises data_schema `render_ack` (WS-MSG render_ack).
export type RenderAck = {
  client_id: string
  session_id: string
  seq: number
  rendered_wall_ms: number
}

// Realises data_schema `clock_probe` (POST /clock/probe).
export type ClockProbe = {
  client_id: string
  client_wall_ms: number
}

// --- Adapter-level helpers (not contract types) ---

export type Subscription = {
  // true when the frame was written to an open socket
  sendRenderAck(ack: RenderAck): boolean
  close(code: number, reason: string): void
}

export type SubscriptionHandlers = {
  onOpen(): void
  onFrame(result: CallResult<StreamMessage>): void
  onClose(closure: { code: number; wasOpen: boolean }): void
}

// --- View models (the interface tier's own, named freely) ---

export type ConnectionPhase = 'idle' | 'connecting' | 'open' | 'reconnecting' | 'failed'

export type FailureReason =
  | 'unauthorized'
  | 'unreachable'
  | 'contract_violation'
  | 'server_error'
  | 'replaced'
  | 'engine_stopped'

export type ConnectionSeverity = 'idle' | 'working' | 'ok' | 'problem'

export type ConnectionView = {
  phase: ConnectionPhase
  severity: ConnectionSeverity
  phaseLabel: string
  statusMessage: string | null
  clientIdText: string
  framesReceivedText: string
  lastSeqText: string
  clockOffsetText: string
  roundTripText: string
  sessionText: string
  violationsText: string
  canConnect: boolean
  canDisconnect: boolean
}

// Raw input of Routers.acknowledgeRender.
export type RenderAckDraft = {
  seq: number
  sessionId: string
}

export type AckView = { sent: boolean }
