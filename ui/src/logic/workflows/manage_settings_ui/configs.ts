// Configs of `manage_settings_ui`: static data only. Main imports the values (R14).
export const MANAGE_SETTINGS_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_settings.endpoints.get_settings
    getSettings: {
      method: 'GET',
      path: '/settings',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_settings.endpoints.save_settings
    saveSettings: {
      method: 'PUT',
      path: '/settings',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<
        string,
        string
      >,
    },
  },
  // [CONTRACT] data_schema.yaml v1.2.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',

  // [CONTRACT] data_schema.yaml v1.2.0 shared_values.subtitle_font_scale_range (compared with the YAML by a test). Since
  // contract 1.2.0 the range is part of the contract, so this is the ONLY place in the interface that holds it (plan U-004
  // H3, D2). The engine remains the final judge: it still answers 400 to a value outside it.
  fontScaleRange: { min: 0.5, max: 3.0 },
  // [UI-ONLY] A value that cannot be a scale at all (zero, negative, not a number) is shown as the fallback. The buttons
  // change the scale by one step and stop at the range.
  fontScale: { fallback: 1, step: 1.1, decimals: 2, percentScale: 100, percentStep: 10 },
  // [UI-ONLY] U-006b R3: a slider moved with the keyboard is saved once the keys were still for this long; the "saved" sentence
  // stays this long
  timing: { sliderCommitMs: 600, savedNoticeMs: 3000 },

  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'Engine không chấp nhận cài đặt này vì sai định dạng.',
    ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    ERR_INTERNAL: 'Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.',
  } as Record<string, string>,
  // [UI-ONLY] sentences that replace the general one for ERR_VALIDATION of a particular setting
  operationValidationMessages: {
    fontScale: 'Engine không nhận cỡ chữ này. Cỡ chữ giữ nguyên như cũ.',
  } as Record<string, string>,
} as const

export type ManageSettingsUiConfigs = typeof MANAGE_SETTINGS_UI_CONFIGS
