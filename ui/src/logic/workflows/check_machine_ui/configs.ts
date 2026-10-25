// Configs of `check_machine_ui`: static data only. Main imports the values (R14).
import type { AdviceCode, MachineSeverity, TierName } from './entities'

export const CHECK_MACHINE_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.assess_machine.endpoints.get_profile
    getProfile: {
      method: 'GET',
      path: '/machine/profile',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', '404': 'ERR_NOT_FOUND', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.assess_machine.endpoints.run_assessment
    runAssessment: {
      method: 'POST',
      path: '/machine/assess',
      // [UI-ONLY] a first calibration runs two 10 s clips in real time: 20-60 s (plan U-002 Q4)
      timeoutMs: 180000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_PACK_MISSING',
        '409': 'ERR_CONFLICT',
        '401': 'ERR_UNAUTHORIZED',
        '500': 'ERR_INTERNAL',
      } as Record<string, string>,
    },
  },
  // [UI-ONLY] engine/README_dev.md "assess_machine": the normal start-up call applies a saved profile without measuring
  assessRequest: { force_recalibration: false },

  // [UI-ONLY] presentation
  checkingText: 'Đang kiểm tra máy…',
  measuringText: 'Đang đo máy (khoảng 20-60 giây)…',
  tierTexts: {
    below_minimum: 'Dưới mức tối thiểu',
    minimum: 'Mức tối thiểu',
    recommended: 'Mức khuyến nghị',
  } as Record<TierName, string>,
  tierSeverities: {
    below_minimum: 'problem',
    minimum: 'caution',
    recommended: 'ok',
  } as Record<TierName, MachineSeverity>,
  tierSourceTexts: {
    calibration: 'Đã đo trên máy này',
    manual: 'Do bạn chọn tay',
  },
  // One short sentence for each advice_code (engine/README_dev.md "Mã advice cho giao diện").
  adviceTexts: {
    add_second_ram_stick: 'Lắp thêm thanh RAM thứ hai (kênh đôi) sẽ giúp máy chạy nhanh hơn.',
    use_light_mode: 'Máy sát ngưỡng: hãy tắt chữ tạm hoặc chọn mức thấp hơn nếu phụ đề bị trễ.',
    machine_unsupported: 'Máy dưới yêu cầu tối thiểu; chất lượng và độ trễ không được đảm bảo.',
    plug_in_power: 'Đang chạy bằng pin: hãy cắm sạc để máy không giảm tốc độ.',
  } as Record<AdviceCode, string>,
  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'Engine không chấp nhận yêu cầu đo máy vì sai định dạng.',
    ERR_NOT_FOUND: 'Chưa có hồ sơ máy.',
    ERR_PACK_MISSING: 'Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy.',
    ERR_CONFLICT: 'Đang có phiên dịch hoặc một lần đo khác; hãy thử lại sau khi phiên dừng.',
    ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    ERR_INTERNAL: 'Engine báo lỗi nội bộ khi kiểm tra máy.',
  } as Record<string, string>,
} as const

export type CheckMachineUiConfigs = typeof CHECK_MACHINE_UI_CONFIGS
