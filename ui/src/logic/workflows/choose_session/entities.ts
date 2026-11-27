import type { GuideContent, ViewResult } from '../../shared/results'

// Entities of `choose_session`: types only. Contract field names verbatim (data_schema.yaml v2.8.0).

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `tier_name`, `pack_kind`, `engine_type`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'
export type PackKind = 'vad' | 'asr' | 'mt' | 'punct'
export type EngineType = 'silero_vad' | 'sherpa_offline_transducer' | 'sherpa_streaming' | 'ct2_seq2seq' | 'onnx_token_classifier'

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

// Realises data_schema `language_support` (v2.0.0, GET /packs/languages).
export type LanguageSupport = {
  speech_languages: string[]
  reachable: Direction[]
}

// Realises data_schema `lane_id` (v2.0.0).
export type LaneId = number

// Realises data_schema `lane_request` (v2.0.0).
export type LaneRequest = {
  source_lang: string
  target_langs: string[]
}

// Realises data_schema `lane_info` (v2.0.0).
export type LaneInfo = {
  lane_id: LaneId
  source_lang: string
  target_langs: string[]
  pivot_used: boolean
  ready: boolean
}

// Realises data_schema `lane_switch_request` and `lane_switch_result` (v2.0.0, POST /session/lane). Declared here, used by U-007b.
export type LaneSwitchRequest = {
  session_id: string
  // null = pause (no lane listens)
  lane_id: LaneId | null
}
export type LaneSwitchResult = {
  active_lane_id: LaneId | null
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
  lanes: LaneRequest[]
  log_text: boolean
}

// Realises data_schema `session_started`.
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

export type SessionMode = 'one_way' | 'conversation'

export type LanguageOptionView = {
  // ISO 639-1 code
  code: string
  // its name in the interface language
  label: string
}

// A language the listener may be asked to show: the translation target, or the language itself (subtitles only).
export type TargetOptionView = LanguageOptionView & {
  // same language as the one heard: no translation
  subtitlesOnly: boolean
}

// What the one-way mode offers: the languages that can be heard, and for each the targets reachable from it.
export type OneWayView = {
  sources: LanguageOptionView[]
  targets: Record<string, TargetOptionView[]>
}

// One language of the conversation mode, as the set being built allows it.
export type ConversationOptionView = LanguageOptionView & {
  selected: boolean
  // cannot be added to the set as it stands
  locked: boolean
  // why, in a few words; null when it is locked only because the set is full (and always null when not locked)
  lockedReason: string | null
}

export type ConversationView = {
  options: ConversationOptionView[]
  // 2..max_lanes languages, every ordered pair translatable: the session can start
  startable: boolean
}

// One language of a running session that can listen, as the person meets it. The person never sees the word "lane": the language is its name.
export type ListenOptionView = {
  // the id the engine gave (the key of the choice; the person does not see it)
  laneId: LaneId
  // ISO 639-1 code of the language heard, and its name in the interface language
  language: string
  label: string
  // false while the engine still loads it: it cannot be chosen yet
  ready: boolean
  // it is the one being heard now
  listening: boolean
}

export type SessionView = {
  running: boolean
  // the code of the session that runs (the clock of the session is built from it); null when none runs
  sessionId: string | null
  // the engine is still finishing a stop (it flushes the sentence being spoken): the answer did not come in time but the session may still end
  stopping: boolean
  // the languages that can be heard in this session, in the order of the session; empty when none runs, or when it has one language (one way)
  listenOptions: ListenOptionView[]
  // "Đang nghe: Tiếng Việt" / "Không nghe"; null when the session has one language or none runs
  listeningText: string | null
  // the languages of the session (heard or translated into), in the order of the session; empty when none runs
  sessionLanguages: string[]
  // the running session writes recognised and translated text to the log (measurement mode); false when none runs
  recordsText: boolean
  // "Đang chạy: Tiếng Việt → Tiếng Anh" (and the language being heard, in a conversation) or null
  runningText: string | null
  canStart: boolean
  canStop: boolean
}

export type SetupView = {
  devices: DeviceOptionView[]
  selectedDeviceId: string
  oneWay: OneWayView
  conversation: ConversationView
  // what the page shows first: the last choice when it can still be used
  selectedMode: SessionMode
  selectedSourceLang: string
  selectedTargetLang: string
  selectedConversationLanguages: string[]
  // shown when no language can be offered (no recognition pack installed); null otherwise
  noLanguageText: string | null
  // true when the conversation mode has at least one set of languages that can be chosen
  conversationAvailable: boolean
  // always shown beside the "Thử micro" button (plan U-004 L3)
  probeReminder: string
  // the one card for "the microphone cannot be opened", whichever of "Thử micro" and "Bắt đầu" found it (plan U-006d T2).
  // The engine cannot tell a blocked permission from a busy or unplugged device, so the sentence names both (T3).
  micBlocked: { text: string; guide: GuideContent }
  session: SessionView
}

// The languages after the set of installed packs changed (a pack was added, removed or found damaged).
export type LanguageListView = {
  oneWay: OneWayView
  conversation: ConversationView
  noLanguageText: string | null
  conversationAvailable: boolean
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
  // set when the microphone looks like a low-quality (Bluetooth) one
  qualityNote: string | null
  // how to turn the Windows microphone permission on; set when the probe shows silence or a device that did not open (plan U-004 L1)
  guide: GuideContent | null
}

export type StopView = {
  text: string
}

// What a switch of the language heard gives back.
export type ListenView = {
  // the choice the engine confirmed: the lane id heard now, null = no language
  activeLaneId: LaneId | null
  listeningText: string | null
}

// Raw inputs of Routers.
export type DeviceDraft = { deviceId: string }
// What the person chose. One way: sourceLang and targetLang (the same = subtitles only). Conversation: the set of languages.
// Both pairs are always given: the choice that is not in use is remembered with the other (user_settings).
export type StartDraft = {
  deviceId: string
  mode: SessionMode
  sourceLang: string
  targetLang: string
  conversationLanguages: string[]
}

// Mic facts of the set-up page (U-025: moved here from screens/pages/session/mic_access.ts).
export type ProbeFact = ViewResult<ProbeView> | null
export type StartFact = ViewResult<SessionView> | null
export type MicFacts = { probe: ProbeFact; start: StartFact }
export type MicEvent =
  | { type: 'probe_done'; result: ViewResult<ProbeView> }
  | { type: 'start_done'; result: ViewResult<SessionView> }
  | { type: 'stop_begun' }
  | { type: 'device_changed' }
  | { type: 'direction_changed' }
  | { type: 'devices_refreshed' }
export type MicBlocked = { text: string; guide: GuideContent }
// The one microphone card, or nothing. 'cannot_open' (from either operation) outranks 'silent'.
export type MicIssue = { kind: 'cannot_open' | 'silent'; text: string; guide: GuideContent | null }
