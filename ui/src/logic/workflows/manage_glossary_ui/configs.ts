// Configs of `manage_glossary_ui`: static data only. Main imports the values (R14).
const IMPLICIT = { '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as const

export const MANAGE_GLOSSARY_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.manage_packs.endpoints.list_installed_http
    listPacks: {
      method: 'GET',
      path: '/packs',
      // [UI-ONLY] plan U-003: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.manage_glossary.endpoints.get_glossary_http
    getGlossary: {
      method: 'GET',
      path: '/glossary',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.1.0 clause_b_engine.manage_glossary.endpoints.save_glossary
    saveGlossary: {
      method: 'PUT',
      path: '/glossary',
      timeoutMs: 10000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', ...IMPLICIT } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v1.1.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',
  // [UI-ONLY] id of a direction option: source and target language code ("vi>en")
  directionIdPattern: '^[a-z]{2}>[a-z]{2}$',
  // [CONTRACT] api_contract.yaml v1.1.0 glossary_query: the direction travels as these two query fields
  queryKeys: { source: 'source_lang', target: 'target_lang' },

  // [UI-ONLY] presentation
  displayLocale: 'vi',
  arrow: '→',
  noDirectionText:
    'Chưa có chiều dịch nào để sửa thuật ngữ. Cần một gói dịch và một gói nhận dạng giọng nói của ngôn ngữ nguồn (trang Gói ngôn ngữ).',
  savedText: 'Đã lưu bảng thuật ngữ.',
  // Sentences for the cells that failed the check here. The engine decides every other limit.
  rowTexts: {
    empty_source: 'Cần nhập thuật ngữ gốc.',
    empty_target: 'Cần nhập cách dịch.',
    duplicate_source: 'Thuật ngữ gốc này đã có ở dòng khác.',
  },
  rowSummary: 'Bảng thuật ngữ có dòng chưa hợp lệ. Hãy sửa các ô được đánh dấu.',

  // [UI-ONLY] one sentence for each error code each operation can answer
  errorMessages: {
    common: {
      ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
      ERR_INTERNAL: 'Engine báo lỗi nội bộ.',
    },
    list: {},
    load: { ERR_VALIDATION: 'Engine không chấp nhận chiều dịch này.' },
    save: { ERR_VALIDATION: 'Engine không nhận bảng thuật ngữ này (quá lớn hoặc có dòng không hợp lệ). Bảng chưa được lưu.' },
  } as Record<string, Record<string, string>>,
} as const

export type ManageGlossaryUiConfigs = typeof MANAGE_GLOSSARY_UI_CONFIGS
