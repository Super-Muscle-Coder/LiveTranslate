// Configs of `choose_session`: static data only. Main imports the values (R14).
import type { NoticeCodeName } from '../../shared/frames'
import type { ProbeSeverity } from './entities'

const IMPLICIT = { '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as const

export const CHOOSE_SESSION_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.inspect_audio_input.endpoints.list_devices
    listDevices: {
      method: 'GET',
      path: '/audio/devices',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.inspect_audio_input.endpoints.probe_device
    probeDevice: {
      method: 'POST',
      path: '/audio/probe',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '424': 'ERR_DEVICE_UNAVAILABLE', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.list_installed_http
    listPacks: {
      method: 'GET',
      path: '/packs',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.translate_live.endpoints.get_session_state
    getSessionState: {
      method: 'GET',
      path: '/session/current',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.translate_live.endpoints.start_session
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
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.translate_live.endpoints.stop_session
    stopSession: {
      method: 'POST',
      path: '/session/stop',
      timeoutMs: 30000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '404': 'ERR_NOT_FOUND', ...IMPLICIT } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v1.2.0 formats.id / language_code / session_started
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',
  languageCodePattern: '^[a-z]{2}$',
  // [UI-ONLY] id of a direction option: source and target language code ("vi>en")
  directionIdPattern: '^[a-z]{2}>[a-z]{2}$',
  // [CONTRACT] data_schema.yaml v1.2.0 audio_source: a microphone source always has realtime_factor 1.0
  microphoneRealtimeFactor: 1.0,
  // [CONTRACT] data_schema.yaml v1.2.0 probe_request: duration_ms is 1000 to 2000
  probeDurationMs: 1500,

  // [UI-ONLY] POST /session/start answers 503 until the machine profile is applied: apply it and try this many more times
  notReadyRetries: 1,
  // [UI-ONLY] id of the "system default micro" option, and the separator inside the other ids
  defaultDeviceId: '',
  deviceIdSeparator: '||',
  // [UI-ONLY] level meter: -60 dBFS is empty, 0 dBFS is full
  meterFloorDbfs: -60,
  // [UI-ONLY] presentation
  displayLocale: 'vi',
  numberFractionDigits: 1,
  defaultDeviceLabel: 'Micro mặc định của hệ thống',
  arrow: '→',
  subtitlesOnlyLabel: 'Chỉ phụ đề',
  noDirectionText:
    'Chưa có gói nhận dạng giọng nói nên chưa chọn được chiều dịch. Hãy thêm gói ở trang Gói ngôn ngữ.',
  runningText: 'Đang chạy',
  stopTexts: {
    user_stop: 'Đã dừng phiên.',
    source_ended: 'Phiên đã dừng vì nguồn âm thanh kết thúc.',
    error: 'Phiên đã dừng vì có lỗi.',
  },
  segmentCountText: 'câu đã chốt',
  // What a notice says about the session (data_schema session_notice). One entry for each notice_code.
  noticeEffects: {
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

  probeTexts: {
    ok: { severity: 'ok', text: 'Micro thu được tiếng bình thường.' },
    digital_silence: {
      severity: 'problem',
      text: 'Micro không thu được chút tiếng nào. Thường là do Windows đang chặn quyền micro, hoặc micro bị tắt tiếng.',
    },
    too_quiet: {
      severity: 'warning',
      text: 'Tiếng thu được quá nhỏ. Hãy nói to hơn, lại gần micro hoặc tăng âm lượng micro trong Windows.',
    },
    open_failed: {
      severity: 'problem',
      text: 'Không mở được micro này. Hãy chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới. Nếu micro nào cũng không mở được, hãy kiểm tra quyền micro của Windows.',
    },
  } as Record<'ok' | 'digital_silence' | 'too_quiet' | 'open_failed', { severity: ProbeSeverity; text: string }>,
  // plan U-004 L1: the probe results that come with the Windows permission guide
  probeGuides: { ok: false, digital_silence: true, too_quiet: false, open_failed: true } as Record<
    'ok' | 'digital_silence' | 'too_quiet' | 'open_failed',
    boolean
  >,
  // plan U-004 L3: said next to the "Thử micro" button, always (a probe made in silence can still read "ok")
  probeReminder: 'Hãy nói bình thường trong lúc thử.',
  bluetoothNote:
    'Micro có vẻ chất lượng thấp (thường gặp ở tai nghe Bluetooth): nhận dạng có thể kém chính xác. Hãy dùng micro có dây hoặc micro của máy.',

  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'Engine không chấp nhận lựa chọn này vì sai định dạng.',
    ERR_PACK_MISSING: 'Chưa có gói ngôn ngữ cho chiều dịch này. Hãy chọn chiều khác hoặc nhập gói còn thiếu.',
    ERR_CONFLICT: 'Đang có một phiên chạy rồi. Hãy dừng phiên đó trước.',
    ERR_PACK_INVALID: 'Gói ngôn ngữ bị hỏng hoặc không nạp được. Hãy nhập lại gói.',
    ERR_DEVICE_UNAVAILABLE: 'Không mở được micro đã chọn. Hãy chọn micro khác hoặc rút ra cắm lại.',
    ERR_NOT_READY: 'Máy chưa được kiểm tra xong nên chưa bắt đầu phiên được. Hãy thử lại sau ít giây.',
    ERR_NOT_FOUND: 'Không còn phiên nào đang chạy với mã này.',
    ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    ERR_INTERNAL: 'Engine báo lỗi nội bộ.',
  } as Record<string, string>,
} as const

export type ChooseSessionConfigs = typeof CHOOSE_SESSION_CONFIGS
