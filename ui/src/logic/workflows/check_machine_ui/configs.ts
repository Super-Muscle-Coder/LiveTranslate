// Configs of `check_machine_ui`: static data only. Main imports the values (R14).
import type { AdviceCode, HardwareReport, MachineSeverity, TierChoiceId, TierName } from './entities'

export const CHECK_MACHINE_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.inspect_hardware.endpoints.get_report_http
    getHardware: {
      method: 'GET',
      path: '/machine/hardware',
      timeoutMs: 20000,
      labels: { '200': 'ok', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.assess_machine.endpoints.set_tier
    setTier: {
      method: 'PUT',
      path: '/machine/tier',
      timeoutMs: 10000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '409': 'ERR_CONFLICT',
        '401': 'ERR_UNAUTHORIZED',
        '500': 'ERR_INTERNAL',
      } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.assess_machine.endpoints.get_profile
    getProfile: {
      method: 'GET',
      path: '/machine/profile',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', '404': 'ERR_NOT_FOUND', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.assess_machine.endpoints.run_assessment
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
        '422': 'ERR_PACK_INVALID',
        '401': 'ERR_UNAUTHORIZED',
        '500': 'ERR_INTERNAL',
      } as Record<string, string>,
    },
  },
  // [UI-ONLY] engine/README_dev.md "assess_machine": the normal start-up call applies a saved profile without measuring
  assessRequest: { force_recalibration: false },
  // [UI-ONLY] plan U-004 M6: only the "Đo lại máy" button asks for a fresh measurement
  forcedAssessRequest: { force_recalibration: true },
  // [UI-ONLY] plan U-004 M7: the list of the tier picker. 'auto' sends tier null.
  tierChoiceIds: ['auto', 'below_minimum', 'minimum', 'recommended'] as readonly TierChoiceId[],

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
  // plan U-004 M2: the machine page says what each tier means for the user
  tierDetailTexts: {
    below_minimum: 'Dưới mức tối thiểu: máy có thể không theo kịp lời nói',
    minimum: 'Mức tối thiểu',
    recommended: 'Mức khuyến nghị',
  } as Record<TierName, string>,
  tierChoiceLabels: {
    auto: 'Tự động (theo lần đo)',
    below_minimum: 'Dưới mức tối thiểu',
    minimum: 'Mức tối thiểu',
    recommended: 'Mức khuyến nghị',
  } as Record<TierChoiceId, string>,
  manualSourceText: 'Chọn bằng tay',
  measuredSourcePrefix: 'Theo lần đo lúc',
  noProfileText: 'Chưa đo máy',
  noMeasurementsText: 'Chưa có số đo',
  appliesLaterText: 'Áp dụng từ phiên dịch sau',
  remeasureWarningText: 'Mất khoảng 20-60 giây, máy sẽ bận trong lúc đo.',
  // plan U-004 M3: the three numbers of `measurements`, each with one sentence. No threshold, no pass/fail colour.
  measurementTexts: {
    finalize: {
      label: 'Thời gian chốt câu',
      explanation: 'Từ lúc người nói dứt câu đến khi chữ của câu được chốt. Càng nhỏ càng nhanh.',
    },
    translate: { label: 'Thời gian dịch một câu', explanation: 'Thời gian máy dịch một câu đã chốt. Càng nhỏ càng nhanh.' },
    rtf: {
      label: 'Hệ số nhận dạng',
      explanation: 'Thời gian nhận dạng chia cho độ dài lời nói. Dưới 1 nghĩa là máy theo kịp lời nói.',
    },
  },
  millisecondsUnit: 'ms',
  rtfFractionDigits: 2,
  // plan U-004 M4: one row for each field of hardware_report
  hardwareLabels: {
    os: 'Hệ điều hành',
    cpu: 'Bộ xử lý (CPU)',
    cores: 'Số nhân vật lý',
    threads: 'Số luồng',
    avx2: 'Hỗ trợ AVX2',
    ram: 'RAM',
    sticks: 'Số thanh RAM',
    channel: 'Chế độ kênh RAM',
    disk: 'Ổ đĩa còn trống',
    webview2: 'WebView2',
    power: 'Nguồn điện',
  },
  hardwareValueTexts: {
    yes: 'Có',
    no: 'Không',
    unreadable: 'không đọc được',
    noWebview2: 'không có (chế độ web không cần)',
    build: 'bản dựng',
    gigabyte: 'GB',
    channel: { single: 'Kênh đơn', dual_or_more: 'Kênh đôi hoặc hơn', unknown: 'không rõ' } as Record<
      HardwareReport['ram_channel_mode'],
      string
    >,
    power: { ac: 'Đang cắm điện', battery: 'Đang dùng pin', unknown: 'không rõ' } as Record<HardwareReport['power_source'], string>,
  },
  megabytesPerGigabyte: 1024,
  displayLocale: 'vi-VN',
  gigabyteFractionDigits: 1,
  // One short sentence for each advice_code (engine/README_dev.md "Mã advice cho giao diện").
  adviceTexts: {
    add_second_ram_stick:
      'Máy đang dùng một thanh RAM. Lắp thêm một thanh cùng loại để RAM chạy kênh đôi sẽ dịch nhanh hơn.',
    use_light_mode: 'Máy chạy sát giới hạn. Nếu phụ đề bị trễ, hãy đóng bớt ứng dụng khác hoặc chọn một mức máy thấp hơn.',
    machine_unsupported:
      'Máy dưới yêu cầu tối thiểu nên phụ đề có thể trễ hoặc sai nhiều. Hãy đóng bớt ứng dụng khác, hoặc dùng máy mạnh hơn.',
    plug_in_power: 'Máy đang chạy bằng pin. Hãy cắm sạc để máy không giảm tốc độ khi dịch.',
  } as Record<AdviceCode, string>,
  // [UI-ONLY] U-006b A1: when the engine says WHICH measurement clip is missing (ERR_PACK_MISSING, `details` names the resource,
  // api_contract common errors), the sentence names it. Only the last part of the path is used, and only when it is a plain file
  // name; anything else keeps the general sentence.
  missingClip: {
    pathSeparators: /[\\/]/,
    plainName: /^[\w.-]{1,64}$/,
    text: (name: string): string => `Thiếu đoạn mẫu đo máy (${name}).`,
  },
  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  // Only what is more specific than the common table (plan U-004 E1, H2, M6, M7).
  errorMessages: {
    ERR_NOT_FOUND: 'Chưa có hồ sơ máy.',
    ERR_PACK_MISSING: 'Thiếu gói ngôn ngữ hoặc đoạn mẫu dùng để đo máy.',
    ERR_PACK_INVALID: 'Đoạn mẫu dùng để đo máy không dùng được.',
    ERR_CONFLICT: 'Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại.',
  } as Record<string, string>,
} as const

export type CheckMachineUiConfigs = typeof CHECK_MACHINE_UI_CONFIGS
