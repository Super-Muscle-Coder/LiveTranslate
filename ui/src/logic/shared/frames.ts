// Types only. Realises data_schema.yaml v2.3.0 `stream_message`, `display_item`, `session_notice`, `notice_code` for
// the interface workflows that receive frames from the workflow that holds the socket (R2: they never import it).
// shared/tests/frames_conformance.test.ts compares these with the YAML.

export type NoticeCodeName =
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

export type FrameItem = {
  session_id: string
  lane_id: number
  kind: 'source_partial' | 'source_final' | 'translation'
  segment_id: number
  language: string
  text: string
  stable_prefix_chars: number | null
  stream_ms: number
}

export type FrameNotice = {
  session_id: string
  level: 'info' | 'warn' | 'error'
  code: NoticeCodeName
  detail: string | null
  stream_ms: number | null
}

export type StreamFrame = {
  seq: number
  channel: 'subtitle' | 'notice'
  engine_wall_ms: number
  subtitle: FrameItem | null
  notice: FrameNotice | null
}

export interface FrameSource {
  // Returns the unsubscribe function.
  subscribe(listener: (frame: StreamFrame) => void): () => void
}

// Realises data_schema.yaml v2.3.0 `session_transcript`: the final sentences and translations of the latest session from its
// start (no tentative text, no notices), and the highest seq the engine had issued when it was taken. The workflow that holds the
// socket reads it before it opens the stream and subscribes with last_seq = this last_seq.
export type FrameTranscript = {
  session_id: string | null
  last_seq: number
  truncated: boolean
  messages: StreamFrame[]
}

export interface TranscriptSource {
  // Returns the unsubscribe function.
  subscribe(listener: (transcript: FrameTranscript) => void): () => void
}
