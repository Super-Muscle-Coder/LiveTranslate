// Configs of `show_subtitles`: static data only. Main imports the values (R14).
import type { NoticeCodeName } from '../../shared/frames'
import type { NoticeEffect, NoticeSeverity, PhaseName } from './entities'

export const SHOW_SUBTITLES_CONFIGS = {
  // [CONTRACT] data_schema.yaml v1.1.0 formats.id: 's' + yyyymmddThhmmss + '-' + 4 lowercase hex
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',

  // [UI-ONLY] plan U-002 Q2: lines kept in memory and lines shown (older lines scroll away)
  maxLinesInMemory: 50,
  visibleLines: 6,

  // [UI-ONLY] one entry for each notice_code (plan U-002 Q7). `effect` is what the notice says about the session.
  notices: {
    session_ready: { text: 'Đang nghe. Hãy bắt đầu nói.', severity: 'info', effect: 'running' },
    source_ended: { text: 'Nguồn âm thanh đã kết thúc.', severity: 'info', effect: 'ended' },
    mic_silent: {
      text: 'Micro đang im lặng. Hãy kiểm tra micro và quyền truy cập micro của Windows.',
      severity: 'warning',
      effect: 'none',
    },
    mic_lost: { text: 'Mất micro, đang chờ kết nối lại.', severity: 'warning', effect: 'none' },
    mic_recovered: { text: 'Micro đã kết nối lại.', severity: 'info', effect: 'none' },
    audio_dropped: { text: 'Máy xử lý không kịp nên đã bỏ một đoạn âm thanh.', severity: 'warning', effect: 'none' },
    low_quality_microphone: {
      text: 'Micro chất lượng thấp (có thể là tai nghe Bluetooth): nhận dạng có thể kém chính xác.',
      severity: 'warning',
      effect: 'none',
    },
    partials_paused_overload: {
      text: 'Máy đang quá tải: tạm dừng chữ hiện dần, chỉ hiện câu đã chốt.',
      severity: 'warning',
      effect: 'none',
    },
    mt_fallback_active: { text: 'Đang dùng đường dịch dự phòng; bản dịch có thể kém hơn.', severity: 'warning', effect: 'none' },
    recognition_failed: { text: 'Nhận dạng giọng nói bị lỗi nên phiên đã dừng.', severity: 'problem', effect: 'ended' },
    translation_failed: { text: 'Dịch bị lỗi nên phiên đã dừng.', severity: 'problem', effect: 'ended' },
  } as Record<NoticeCodeName, { text: string; severity: NoticeSeverity; effect: NoticeEffect }>,

  phaseTexts: {
    waiting: 'Chưa có phiên',
    running: 'Đang nghe',
    ended: 'Phiên đã dừng',
  } as Record<PhaseName, string>,

  windowBlockedText: 'Trình duyệt đã chặn cửa sổ mới. Hãy cho phép cửa sổ bật lên cho trang này rồi thử lại.',
} as const

export type ShowSubtitlesConfigs = typeof SHOW_SUBTITLES_CONFIGS
