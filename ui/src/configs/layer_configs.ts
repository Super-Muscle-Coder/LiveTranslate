// Layer-level configuration (iWCA I2). Only Main imports values from here (R14).
import type { ResultMessages } from '../logic/shared/results'

export const LAYER_CONFIGS = {
  // [UI-ONLY] messages shared by every Services
  resultMessages: {
    unreachable: 'Không kết nối được tới engine. Hãy kiểm tra engine còn đang chạy rồi thử lại.',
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
