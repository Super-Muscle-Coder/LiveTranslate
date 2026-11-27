// Configs of `choose_session`: static data only. Main imports the values (R14).
import type { NoticeCodeName } from '../../shared/frames'
import type { TextKey } from '../../shared/i18n/translator'
import type { ProbeSeverity } from './entities'

// [UI-ONLY] plan U-007b D8 (audit R1-02): stopping flushes the sentence being spoken, in every language, in order; the engine gives that up to
// this long (its own limit, not in the contract). The interface waits longer than the engine, never less.
const ENGINE_STOP_FLUSH_MS = 60000
const STOP_WAIT_MARGIN_MS = 15000

const IMPLICIT = { '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as const

export const CHOOSE_SESSION_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.inspect_audio_input.endpoints.list_devices
    listDevices: {
      method: 'GET',
      path: '/audio/devices',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.inspect_audio_input.endpoints.probe_device
    probeDevice: {
      method: 'POST',
      path: '/audio/probe',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '424': 'ERR_DEVICE_UNAVAILABLE', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.manage_packs.endpoints.get_language_support
    getLanguageSupport: {
      method: 'GET',
      path: '/packs/languages',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.translate_live.endpoints.get_session_state
    getSessionState: {
      method: 'GET',
      path: '/session/current',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.translate_live.endpoints.start_session
    startSession: {
      method: 'POST',
      path: '/session/start',
      // [UI-ONLY] loading the models takes a while (plan U-002 Q5)
      timeoutMs: 60000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_PACK_MISSING',
        '409': 'ERR_CONFLICT',
        '422': 'ERR_PACK_INVALID',
        '424': 'ERR_DEVICE_UNAVAILABLE',
        '503': 'ERR_NOT_READY',
        ...IMPLICIT,
      } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.translate_live.endpoints.stop_session
    stopSession: {
      method: 'POST',
      path: '/session/stop',
      timeoutMs: ENGINE_STOP_FLUSH_MS + STOP_WAIT_MARGIN_MS,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '404': 'ERR_NOT_FOUND', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.8.0 clause_b_engine.translate_live.endpoints.set_active_lane
    setActiveLane: {
      method: 'POST',
      path: '/session/lane',
      // [UI-ONLY] the lane is already loaded when it can be chosen: a switch is quick
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '404': 'ERR_NOT_FOUND', '409': 'ERR_CONFLICT', ...IMPLICIT } as Record<string, string>,
    },
  },
  // [UI-ONLY] plan U-007b D8: the longest the engine takes to flush a stop, and how much longer than that the interface waits
  engineStopFlushMs: ENGINE_STOP_FLUSH_MS,
  stopWaitMarginMs: STOP_WAIT_MARGIN_MS,
  // [CONTRACT] data_schema.yaml v2.8.0 formats.id / language_code / session_started
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',
  languageCodePattern: '^[a-z]{2}$',
  // [CONTRACT] data_schema.yaml v2.8.0 shared_values.max_lanes (compared with the YAML by a test): the most languages of a conversation
  maxLanes: 3,
  // [UI-ONLY] a conversation needs at least two languages
  minConversationLanguages: 2,
  // [CONTRACT] data_schema.yaml v2.8.0 notice_code: the detail of 'lane_ready' is 'lane=<lane_id>', of 'lane_switched' 'lane=<lane_id>' or 'lane=none'
  laneDetailPattern: '^lane=([0-9]+|none)$',
  // [CONTRACT] data_schema.yaml v2.8.0 audio_source: a microphone source always has realtime_factor 1.0
  microphoneRealtimeFactor: 1.0,
  // [CONTRACT] data_schema.yaml v2.8.0 probe_request: duration_ms is 1000 to 2000
  probeDurationMs: 1500,

  // [UI-ONLY] POST /session/start answers 503 until the machine profile is applied: apply it and try this many more times
  notReadyRetries: 1,
  // [UI-ONLY] id of the "system default micro" option, and the separator inside the other ids
  defaultDeviceId: '',
  deviceIdSeparator: '||',
  // [UI-ONLY] level meter: -60 dBFS is empty, 0 dBFS is full
  meterFloorDbfs: -60,
  // [UI-ONLY] presentation
  arrow: '→',
  conversationArrow: '⇄',
  languageSeparator: ', ',
  // What a notice says about the session (data_schema session_notice). One entry for each notice_code.
  noticeEffects: {
    lane_ready: 'none',
    lane_switched: 'none',
    session_ready: 'running',
    source_ended: 'ended',
    session_stopped: 'ended',
    mic_silent: 'none',
    mic_lost: 'none',
    mic_recovered: 'none',
    audio_dropped: 'none',
    low_quality_microphone: 'none',
    partials_paused_overload: 'none',
    mt_fallback_active: 'none',
    recognition_failed: 'ended',
    translation_failed: 'ended',
  } as Record<NoticeCodeName, 'running' | 'ended' | 'none'>,

  // Sentences are keys of the dictionary (logic/shared/i18n); Services read them when they build a view.
  stopTexts: {
    user_stop: 'session.stop.user_stop',
    source_ended: 'session.stop.source_ended',
    error: 'session.stop.error',
  } as Record<'user_stop' | 'source_ended' | 'error', TextKey>,
  probeTexts: {
    ok: { severity: 'ok', text: 'session.probe.ok' },
    digital_silence: { severity: 'problem', text: 'session.probe.digital_silence' },
    too_quiet: { severity: 'warning', text: 'session.probe.too_quiet' },
    open_failed: { severity: 'problem', text: 'session.probe.open_failed' },
  } as Record<'ok' | 'digital_silence' | 'too_quiet' | 'open_failed', { severity: ProbeSeverity; text: TextKey }>,
  // plan U-004 L1: the probe results that come with the Windows permission guide
  probeGuides: { ok: false, digital_silence: true, too_quiet: false, open_failed: true } as Record<
    'ok' | 'digital_silence' | 'too_quiet' | 'open_failed',
    boolean
  >,
  defaultDeviceLabel: 'session.device.default' as TextKey,
  subtitlesOnlyLabel: 'session.subtitles_only' as TextKey,
  noLanguageText: 'session.no_language' as TextKey,
  runningText: 'session.running' as TextKey,
  runningWithText: 'session.running_with' as TextKey,
  listeningText: 'session.listening' as TextKey,
  // said while a stop is still being finished by the engine (the answer did not come in time)
  stoppingText: 'session.stopping' as TextKey,
  // said (and shown) when no language is being heard
  notListeningText: 'session.lane.none' as TextKey,
  laneNotReadyText: 'session.lane.not_ready' as TextKey,
  conversationLockedText: 'session.conversation.locked' as TextKey,
  // plan U-004 L3: said next to the "Thử micro" button, always (a probe made in silence can still read "ok")
  probeReminder: 'session.probe.reminder' as TextKey,
  bluetoothNote: 'session.probe.bluetooth' as TextKey,

  // [UI-ONLY] one sentence for each error code POST /session/lane declares (the engine answers it, not the start of a session)
  laneErrorMessages: {
    ERR_VALIDATION: 'session.lane.error.validation',
    ERR_NOT_FOUND: 'session.lane.error.not_found',
    ERR_CONFLICT: 'session.lane.error.conflict',
    ERR_UNAUTHORIZED: 'error.ERR_UNAUTHORIZED',
    ERR_INTERNAL: 'session.lane.error.internal',
  } as Record<string, TextKey>,

  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'session.error.validation',
    ERR_PACK_MISSING: 'session.error.pack_missing',
    ERR_CONFLICT: 'session.error.conflict',
    ERR_PACK_INVALID: 'session.error.pack_invalid',
    ERR_DEVICE_UNAVAILABLE: 'session.error.device_unavailable',
    ERR_NOT_READY: 'session.error.not_ready',
    ERR_NOT_FOUND: 'session.error.not_found',
    ERR_UNAUTHORIZED: 'error.ERR_UNAUTHORIZED',
    ERR_INTERNAL: 'session.error.internal',
  } as Record<string, TextKey>,
} as const

export type ChooseSessionConfigs = typeof CHOOSE_SESSION_CONFIGS
