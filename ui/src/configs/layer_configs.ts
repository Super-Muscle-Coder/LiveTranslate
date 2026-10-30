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
      ERR_PACK_MISSING: 'Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy thêm gói còn thiếu ở trang Gói ngôn ngữ.',
      ERR_PACK_INVALID: 'Gói ngôn ngữ hoặc tài nguyên đi kèm bị hỏng hay không dùng được. Hãy nhập lại gói.',
      ERR_DEVICE_UNAVAILABLE: 'Không mở được micro hoặc nguồn âm thanh. Hãy chọn thiết bị khác hoặc rút ra cắm lại.',
      ERR_DATASET_INVALID: 'Bộ dữ liệu thử không đạt kiểm tra.',
      ERR_ENGINE_FAILED: 'Tiến trình engine bị lỗi hoặc chạy quá hạn.',
      ERR_INTERNAL: 'Engine báo lỗi nội bộ. Đây là lỗi phần mềm; hãy báo cho người phát triển.',
    },
    guides: {
      // plan U-004 L2: the engine records sound, not this page, so the permission to turn on is the one of Windows for desktop
      // apps. The browser's own microphone permission has nothing to do with it.
      micPermission: {
        title: 'Cho phép ứng dụng máy tính dùng micro',
        steps: [
          'Mở Cài đặt của Windows.',
          'Chọn Quyền riêng tư và bảo mật, rồi chọn Micro.',
          'Bật "Cho phép ứng dụng máy tính truy cập micro".',
          'Quay lại đây và bấm "Thử micro" lần nữa.',
        ],
        linkLabel: 'Mở trang Micro trong Cài đặt Windows',
        linkHref: 'ms-settings:privacy-microphone',
        note: 'Quyền micro của trình duyệt không liên quan: micro do engine thu, không phải trang này.',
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
  // [UI-ONLY] startup failure screen (Main, step 1)
  startupFailure: {
    title: 'Không khởi động được giao diện',
    missingLaunchValue: 'Thiếu hoặc sai giá trị khởi động',
    hint: 'Hãy mở giao diện bằng địa chỉ do engine in ra khi khởi động (có đoạn #api=...&token=...).',
  },
} as const

export type LayerConfigs = typeof LAYER_CONFIGS
