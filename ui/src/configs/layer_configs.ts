// Layer-level configuration (iWCA I2). Only Main imports values from here (R14).
import type { ResultMessages } from '../logic/shared/results'

export const LAYER_CONFIGS = {
  // [UI-ONLY] messages shared by every Services
  resultMessages: {
    unreachable: 'Không kết nối được tới engine. Hãy kiểm tra engine còn đang chạy rồi thử lại.',
    timedOut: 'Engine không trả lời kịp. Hãy thử lại; nếu máy đang bận, chờ một lát rồi thử lại.',
    errors: {
      ERR_VALIDATION: 'Engine không chấp nhận yêu cầu vì sai định dạng. Đây là lỗi phần mềm.',
      ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
      ERR_NOT_FOUND: 'Không tìm thấy thứ cần tìm (phiên, gói hoặc tệp).',
      ERR_CONFLICT: 'Việc này chưa làm được lúc này (ví dụ đang có phiên dịch). Hãy dừng phiên rồi thử lại.',
      ERR_NOT_READY: 'Máy chưa được kiểm tra xong nên chưa làm được. Hãy thử lại sau ít giây.',
      ERR_PACK_MISSING: 'Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng.',
      ERR_PACK_INVALID: 'Gói ngôn ngữ hoặc tài nguyên đi kèm bị hỏng hay không dùng được. Hãy cài lại ứng dụng.',
      ERR_DEVICE_UNAVAILABLE: 'Không mở được micro hoặc nguồn âm thanh. Có thể quyền micro đang bị chặn, hoặc thiết bị đang bận hay đã rút ra.',
      ERR_DATASET_INVALID: 'Bộ dữ liệu thử không đạt kiểm tra.',
      ERR_ENGINE_FAILED: 'Tiến trình engine bị lỗi hoặc chạy quá hạn.',
      ERR_INTERNAL: 'Engine báo lỗi nội bộ. Đây là lỗi phần mềm; hãy báo cho người phát triển.',
    },
    guides: {
      // plan U-004 L2: the engine records sound, not this page, so the permission to turn on is the one of Windows for desktop
      // apps. The browser's own microphone permission has nothing to do with it.
      micPermission: {
        title: 'Không mở được micro',
        steps: [
          'Cài đặt Windows → Quyền riêng tư và bảo mật → Micro.',
          'Bật “Cho phép ứng dụng máy tính truy cập micro”.',
          'Quay lại đây, bấm Thử micro.',
          'Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới.',
        ],
        linkLabel: 'Mở cài đặt quyền micro',
        linkHref: 'ms-settings:privacy-microphone',
      },
    },
    contractViolation:
      'Engine trả về dữ liệu không đúng hợp đồng. Đây là lỗi phần mềm; hãy báo cho người phát triển.',
    inputSummary: 'Dữ liệu nhập chưa hợp lệ.',
    input: {
      required: 'Cần nhập giá trị.',
      not_integer: 'Cần một số nguyên.',
      not_number: 'Cần một số.',
      not_date: 'Cần một ngày hợp lệ.',
      not_timestamp: 'Cần một thời điểm hợp lệ.',
      not_in_list: 'Giá trị không nằm trong danh sách cho phép.',
      violates_type_constraint: 'Giá trị vượt giới hạn cho phép.',
    },
  } satisfies ResultMessages,
  // [UI-ONLY] U-006a Q2-Q3: the pages that are on. The menu shows 'session' and 'settings'. packs, glossary, diagnostics and
  // connection_status are hidden (kept, not removed): add their keys here to bring one back (the page, its logic and its tests are all
  // still there). (U-006e: the subtitles-only window and the machine page are gone.)
  enabledPages: ['session', 'settings'] as readonly string[],
  // [UI-ONLY] the subtitle panel: scrolled up and still for this long (ms), it goes back to the newest line by itself
  subtitleFollowResumeMs: 10_000,
  // [UI-ONLY] U-006c S4: the bar of the session page dances for this long (ms) after the newest source text arrived, then rests.
  // The contract has no live sound level, so this is an indicator that speech is being recognised, not a loudness.
  speechActivityHoldMs: 1200,
  // [UI-ONLY] U-006e Việc 3.5: after "Sao chép toàn bộ" the glyph is a check mark for 2 s; "Không sao chép được." stays 4 s.
  copyDoneMs: 2000,
  copyFailedMs: 4000,
  // [UI-ONLY] U-006b R5: the dialog over the page when the connection to the engine is lost. graceMs: before the connection has
  // opened once, the dialog waits this long (a normal start takes a few hundred ms); after it had opened, or when the connection
  // gave up for good, it shows at once.
  connectionLost: {
    title: 'Ứng dụng đang gặp sự cố',
    message: 'Đang thử kết nối lại.',
    // when the connection gave up for good (the session code was refused...): saying "trying" would be false
    giveUpMessage: 'Không kết nối lại được. Hãy đóng rồi mở lại ứng dụng.',
    retryLabel: 'Thử lại ngay',
    graceMs: 3000,
  },
  // [UI-ONLY] startup failure screen (Main, step 1)
  startupFailure: {
    title: 'Không khởi động được giao diện',
    missingLaunchValue: 'Thiếu hoặc sai giá trị khởi động',
    hint: 'Hãy mở giao diện bằng địa chỉ do engine in ra khi khởi động (có đoạn #api=...&token=...).',
  },
} as const

export type LayerConfigs = typeof LAYER_CONFIGS
