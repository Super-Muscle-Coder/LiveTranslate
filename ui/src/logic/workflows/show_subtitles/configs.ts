// Configs of `show_subtitles`: static data only. Main imports the values (R14).
import type { NoticeCodeName } from '../../shared/frames'
import type { NoticeEffect, NoticeSeverity, PhaseName } from './entities'

type NoticeGuideKey = 'mic_permission' | null

export const SHOW_SUBTITLES_CONFIGS = {
  // [CONTRACT] data_schema.yaml v1.2.0 formats.id: 's' + yyyymmddThhmmss + '-' + 4 lowercase hex
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',

  // [UI-ONLY] plan U-002 Q2: lines kept in memory and lines shown (older lines scroll away)
  maxLinesInMemory: 50,
  visibleLines: 6,

  // [UI-ONLY] one entry for each notice_code (plan U-002 Q7). `effect` is what the notice says about the session.
  notices: {
    session_ready: { text: 'Đang nghe. Hãy bắt đầu nói.', severity: 'info', effect: 'running', guide: null },
    source_ended: { text: 'Nguồn âm thanh đã kết thúc.', severity: 'info', effect: 'ended', guide: null },
    session_stopped: { text: 'Phiên dịch đã dừng.', severity: 'info', effect: 'ended', guide: null },
    mic_silent: {
      text: 'Micro đang im lặng. Hãy kiểm tra micro, và quyền micro của Windows dành cho ứng dụng máy tính.',
      severity: 'warning',
      effect: 'none',
      guide: 'mic_permission',
    },
    mic_lost: { text: 'Mất micro, đang chờ kết nối lại.', severity: 'warning', effect: 'none', guide: null },
    mic_recovered: { text: 'Micro đã hoạt động trở lại.', severity: 'info', effect: 'none', guide: null },
    audio_dropped: { text: 'Máy xử lý không kịp nên đã bỏ một đoạn âm thanh.', severity: 'warning', effect: 'none', guide: null },
    low_quality_microphone: {
      text: 'Micro chất lượng thấp (có thể là tai nghe Bluetooth): nhận dạng có thể kém chính xác.',
      severity: 'warning',
      effect: 'none',
      guide: null,
    },
    partials_paused_overload: {
      text: 'Máy đang quá tải: tạm dừng chữ hiện dần, chỉ hiện câu đã chốt.',
      severity: 'warning',
      effect: 'none',
      guide: null,
    },
    mt_fallback_active: { text: 'Đang dùng đường dịch dự phòng; bản dịch có thể kém hơn.', severity: 'warning', effect: 'none', guide: null },
    recognition_failed: { text: 'Nhận dạng giọng nói bị lỗi nên phiên đã dừng.', severity: 'problem', effect: 'ended', guide: null },
    translation_failed: { text: 'Dịch bị lỗi nên phiên đã dừng.', severity: 'problem', effect: 'ended', guide: null },
  } as Record<NoticeCodeName, { text: string; severity: NoticeSeverity; effect: NoticeEffect; guide: NoticeGuideKey }>,

  phaseTexts: {
    waiting: 'Chưa có phiên',
    running: 'Đang nghe',
    ended: 'Phiên đã dừng',
  } as Record<PhaseName, string>,

  windowBlockedText: 'Trình duyệt đã chặn cửa sổ mới. Hãy cho phép cửa sổ bật lên cho trang này rồi thử lại.',
} as const

export type ShowSubtitlesConfigs = typeof SHOW_SUBTITLES_CONFIGS
