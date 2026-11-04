// Configs of `connect_engine`: static data only (no functions, no environment reads). Main imports the values (R14).
import type { ConnectionPhase, ConnectionSeverity, FailureReason, NoticeCode } from './entities'

export const CONNECT_ENGINE_CONFIGS = {
  // [CONTRACT] data_schema.yaml v2.0.0 shared_values.max_lanes
  maxLanes: 2,
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.translate_live.endpoints.get_session_state
    // Used as the authenticated probe: it is a GET, has no input and mutates nothing.
    getSessionState: {
      method: 'GET',
      path: '/session/current',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      // 401 and 500 are implicit for every HTTP endpoint (data_schema mandatory_rules, last rule of the section).
      labels: { '200': 'ok', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.publish_subtitles.endpoints.probe_clock
    probeClock: {
      method: 'POST',
      path: '/clock/probe',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<
        string,
        string
      >,
    },
    // [CONTRACT] api_contract.yaml v1.3.0 clause_b_engine.publish_subtitles.endpoints.get_transcript
    // The settled sentences of the latest session, read before the stream is opened (on every connect and reconnect).
    getTranscript: {
      method: 'GET',
      path: '/subtitles/transcript',
      timeoutMs: 10000,
      labels: { '200': 'ok', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.publish_subtitles.endpoints.subtitle_stream
    // Message label 200 = a stream_message frame. Label 400 is a handshake answer that browsers do not expose.
    subtitleStream: {
      path: '/ws/subtitles',
      labels: { '200': 'ok', '400': 'ERR_VALIDATION' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.publish_subtitles.endpoints.acknowledge_render
    acknowledgeRender: {
      address: 'WS-MSG render_ack',
      labels: { '200': 'ok' } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v1.2.0 formats.id: 's' + yyyymmddThhmmss + '-' + 4 lowercase hex
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',
  // [CONTRACT] data_schema.yaml v1.2.0 subscribe_request: client_id is 1..64 chars of a-z0-9-
  clientIdPattern: '^[a-z0-9-]{1,64}$',
  // [CONTRACT] data_schema.yaml v1.2.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',
  // [CONTRACT] data_schema.yaml v1.2.0 subscribe_request: last_seq 0 means "only new messages from now"
  initialLastSeq: 0,
  // [UI-ONLY] storage key of this tab's client_id (sessionStorage)
  clientIdStorageKey: 'lt.client_id',

  // [CONTRACT] data_schema.yaml v1.2.0 shared_values.subtitle_stream_close_codes (compared with the YAML by a test).
  subtitleStreamCloseCodes: { replaced: 1000, engine_stopping: 1001, message_too_big: 1009, try_later: 1013 },
  // [UI-ONLY] the code of a close we ask for on purpose (RFC 6455 normal closure). Its close event is ignored as stale.
  ownCloseCode: 1000,
  // [UI-ONLY] plan U-004 W: after `replaced` a new client_id is made and the stream is opened once more; replaced again
  // inside this window means another window really shares the connection, so stop.
  replacedRetryWindowMs: 10000,
  // [UI-ONLY] plan U-004 W: after `engine_stopping`, at most this many reconnects, then show how to open the app again.
  engineStoppingMaxAttempts: 5,
  // [UI-ONLY] reconnect back-off: delay = min(maxDelayMs, initialDelayMs * factor^(attempt-1))
  reconnect: { initialDelayMs: 500, factor: 2, maxDelayMs: 8000, maxAttempts: 10 },
  // [UI-ONLY] period of POST /clock/probe while connected (also one probe right after the first connect)
  clockProbeIntervalMs: 30000,
  // [UI-ONLY] false since U-002: a render_ack means "painted", so only a screen that painted a frame acknowledges it
  // (show_subtitles, after two animation frames). true would acknowledge on receipt, which is not what ui_rendered means.
  acknowledgeOnReceipt: false,
  // [UI-ONLY] what a notice says about whether a session is running (plan U-002 Q7; level 'error' with the last two
  // codes means the session stopped, data_schema session_notice). One entry for each notice_code.
  noticeSessionEffects: {
    lane_ready: 'none',
    lane_switched: 'none',
    session_ready: 'active',
    source_ended: 'inactive',
    session_stopped: 'inactive',
    mic_silent: 'none',
    mic_lost: 'none',
    mic_recovered: 'none',
    audio_dropped: 'none',
    low_quality_microphone: 'none',
    partials_paused_overload: 'none',
    mt_fallback_active: 'none',
    recognition_failed: 'inactive',
    translation_failed: 'inactive',
  } as Record<NoticeCode, 'active' | 'inactive' | 'none'>,

  // [UI-ONLY] presentation
  displayLocale: 'vi-VN',
  notMeasuredText: '—',
  phaseLabels: {
    idle: 'Chưa kết nối',
    connecting: 'Đang kết nối',
    open: 'Đã kết nối',
    reconnecting: 'Đang nối lại',
    failed: 'Kết nối thất bại',
  } as Record<ConnectionPhase, string>,
  severities: {
    idle: 'idle',
    connecting: 'working',
    open: 'ok',
    reconnecting: 'working',
    failed: 'problem',
  } as Record<ConnectionPhase, ConnectionSeverity>,
  failureMessages: {
    unauthorized: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    unreachable: 'Không kết nối được tới engine sau nhiều lần thử.',
    contract_violation: 'Engine trả về dữ liệu không đúng hợp đồng. Đây là lỗi phần mềm.',
    server_error: 'Engine báo lỗi nội bộ khi kiểm tra kết nối.',
    replaced: 'Một cửa sổ khác đang dùng cùng kết nối.',
    engine_stopped:
      'Engine đã tắt. Hãy mở lại ứng dụng Live Translate; engine mở lại sẽ có địa chỉ mới nên trang này không tự tìm được.',
  } as Record<FailureReason, string>,
  engineStoppingText: 'Engine đã tắt.',
  sessionTexts: {
    active: 'Có phiên đang chạy',
    inactive: 'Chưa có phiên',
    unknown: 'Chưa rõ',
  },
  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'Engine không chấp nhận yêu cầu vì sai định dạng.',
    ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    ERR_INTERNAL: 'Engine báo lỗi nội bộ.',
  } as Record<string, string>,
} as const

export type ConnectEngineConfigs = typeof CONNECT_ENGINE_CONFIGS
