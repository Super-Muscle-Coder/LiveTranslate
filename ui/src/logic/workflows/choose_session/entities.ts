import type { GuideContent } from '../../shared/results'

// Entities of `choose_session`: types only. Contract field names verbatim (data_schema.yaml v1.2.0).

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `tier_name`, `pack_kind`, `engine_type`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'
export type PackKind = 'vad' | 'asr' | 'mt'
export type EngineType = 'silero_vad' | 'sherpa_offline_transducer' | 'sherpa_streaming' | 'ct2_seq2seq'

// Realises data_schema `audio_device`.
export type AudioDevice = {
  name: string
  host_api: string
  max_input_channels: number
  default_sample_rate: number
  is_default: boolean
}

// Realises data_schema `probe_request` (input of POST /audio/probe).
export type ProbeRequest = {
  device_name: string | null
  host_api: string | null
  duration_ms: number
}

// Realises data_schema `mic_probe_result`.
export type MicProbeResult = {
  status: 'ok' | 'digital_silence' | 'too_quiet' | 'open_failed'
  rms_dbfs: number | null
  native_sample_rate: number | null
  low_quality_bluetooth_suspected: boolean
}

// Realises data_schema `installed_pack`.
export type InstalledPack = {
  pack_id: string
  version: string
  kind: PackKind
  languages: string[]
  directions: Direction[]
  engine_type: EngineType
  min_tier: TierName
  size_bytes: number
  integrity: 'ok' | 'not_verified' | 'failed'
  license_name: string
  bundled: boolean
}

// Realises data_schema `audio_source` (input part of `session_request`).
export type AudioSource = {
  kind: 'microphone' | 'file'
  device_name: string | null
  host_api: string | null
  file_path: string | null
  realtime_factor: number
}

// Realises data_schema `session_request` (input of POST /session/start).
export type SessionRequest = {
  source: AudioSource
  direction: Direction
  log_text: boolean
}

// Realises data_schema `session_started`.
export type SessionStarted = {
  session_id: string
  direction: Direction
  pivot_used: boolean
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

// Realises data_schema `session_ref` (input of POST /session/stop).
export type SessionRef = {
  session_id: string
}

// Realises data_schema `session_summary`.
export type SessionSummary = {
  session_id: string
  ended_reason: 'user_stop' | 'source_ended' | 'error'
  error_code: string | null
  audio_duration_ms: number
  final_segment_count: number
  translated_segment_count: number
  chunks_dropped: number
  log_path: string
}

// --- View models (the interface tier's own) ---

export type DeviceOptionView = {
  // '' = the system's default micro; otherwise host_api + name, unique among the listed devices
  id: string
  label: string
}

export type DirectionOptionView = {
  // "vi>en"
  id: string
  label: string
  sourceLang: string
  targetLang: string
  // same language on both sides: no translation, subtitles only
  subtitlesOnly: boolean
}

export type SessionView = {
  running: boolean
  // the running session writes recognised and translated text to the log (measurement mode); false when none runs
  recordsText: boolean
  // "Đang chạy: tiếng Việt → tiếng Anh" or null
  runningText: string | null
  canStart: boolean
  canStop: boolean
}

export type SetupView = {
  devices: DeviceOptionView[]
  selectedDeviceId: string
  directions: DirectionOptionView[]
  selectedDirectionId: string | null
  // shown when no direction can be offered (no recognition pack installed); null otherwise
  noDirectionText: string | null
  // always shown beside the "Thử micro" button (plan U-004 L3)
  probeReminder: string
  // the one card for "the microphone cannot be opened", whichever of "Thử micro" and "Bắt đầu" found it (plan U-006d T2).
  // The engine cannot tell a blocked permission from a busy or unplugged device, so the sentence names both (T3).
  micBlocked: { text: string; guide: GuideContent }
  session: SessionView
}

// The directions after the set of installed packs changed (a pack was added, removed or found damaged).
export type DirectionListView = {
  directions: DirectionOptionView[]
  noDirectionText: string | null
}

export type DeviceListView = {
  devices: DeviceOptionView[]
  selectedDeviceId: string
}

export type ProbeSeverity = 'ok' | 'warning' | 'problem'

export type ProbeView = {
  // the probe's own verdict, for the icon beside the meter
  status: MicProbeResult['status']
  severity: ProbeSeverity
  // what happened and what to do, one or two sentences
  statusText: string
  // 0..1 for a level meter, or null when there is no measurement
  levelFraction: number | null
  levelText: string | null
  // set when the microphone looks like a low-quality (Bluetooth) one
  qualityNote: string | null
  // how to turn the Windows microphone permission on; set when the probe shows silence or a device that did not open (plan U-004 L1)
  guide: GuideContent | null
}

export type StopView = {
  text: string
}

// Raw inputs of Routers.
export type DeviceDraft = { deviceId: string }
export type StartDraft = { deviceId: string; directionId: string }
