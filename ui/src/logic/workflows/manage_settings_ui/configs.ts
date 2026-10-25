// Configs of `manage_settings_ui`: static data only. Main imports the values (R14).
export const MANAGE_SETTINGS_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.manage_settings.endpoints.get_settings
    getSettings: {
      method: 'GET',
      path: '/settings',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.manage_settings.endpoints.save_settings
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
  // [CONTRACT] data_schema.yaml v1.1.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',

  // [UI-ONLY] subtitle_font_scale is a free number in the contract; the screens only accept a sensible range
  fontScale: { min: 0.5, max: 4, fallback: 1 },

  // [UI-ONLY] one sentence for each error code declared by the endpoints above
  errorMessages: {
    ERR_VALIDATION: 'Engine không chấp nhận cài đặt này vì sai định dạng.',
    ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
    ERR_INTERNAL: 'Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.',
  } as Record<string, string>,
} as const

export type ManageSettingsUiConfigs = typeof MANAGE_SETTINGS_UI_CONFIGS
