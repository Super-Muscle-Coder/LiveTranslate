// Configs of `manage_packs_ui`: static data only. Main imports the values (R14).
const IMPLICIT = { '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as const

export const MANAGE_PACKS_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.list_installed_http
    listPacks: {
      method: 'GET',
      path: '/packs',
      // [UI-ONLY] plan U-003: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.import_pack_upload
    uploadPack: {
      method: 'POST',
      path: '/packs/upload',
      // [UI-ONLY] plan U-003 P1: the engine checks SHA-256 and unpacks after it received the file
      timeoutMs: 600000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '409': 'ERR_CONFLICT', '422': 'ERR_PACK_INVALID', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.import_pack_http: the application window
    // (desktop mode) hands the engine the path the Windows dialog returned, instead of uploading the file
    importPack: {
      method: 'POST',
      path: '/packs/import',
      // [UI-ONLY] same work as the upload after the file has arrived: SHA-256 check and unpacking
      timeoutMs: 600000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_NOT_FOUND',
        '409': 'ERR_CONFLICT',
        '422': 'ERR_PACK_INVALID',
        ...IMPLICIT,
      } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.remove_pack
    removePack: {
      method: 'POST',
      path: '/packs/remove',
      timeoutMs: 30000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '404': 'ERR_NOT_FOUND', '409': 'ERR_CONFLICT', ...IMPLICIT } as Record<
        string,
        string
      >,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.verify_installed
    verifyPacks: {
      method: 'POST',
      path: '/packs/verify',
      // [UI-ONLY] plan U-003 P3: the engine reads every file of every pack again
      timeoutMs: 300000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.manage_packs.endpoints.list_licenses
    listLicenses: {
      method: 'GET',
      path: '/packs/licenses',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v1.2.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',
  // [CONTRACT] api_contract.yaml v1.2.0 endpoint_forms.http_upload + data_schema pack_upload: the file is the part
  // `content`, its original name travels in the part `file_name`
  uploadParts: { file: 'content', fileName: 'file_name' },

  // [UI-ONLY] presentation
  displayLocale: 'vi',
  percentScale: 100,
  // the spoken/written percentage changes in steps of this many points, so a screen reader is not flooded
  progressTextStep: 10,
  bytesPerUnit: 1000,
  sizeUnits: ['B', 'KB', 'MB', 'GB'] as readonly string[],
  sizeFractionDigits: 1,
  arrow: '→',
  separator: ', ',
  kindOrder: ['vad', 'asr', 'mt'] as readonly string[],
  kindTexts: { vad: 'Phát hiện giọng nói', asr: 'Nhận dạng giọng nói', mt: 'Dịch' } as Record<string, string>,
  integrityTexts: {
    ok: { text: 'Toàn vẹn', tone: 'ok' },
    not_verified: { text: 'Chưa kiểm', tone: 'neutral' },
    failed: { text: 'Hỏng', tone: 'danger' },
  } as Record<string, { text: string; tone: 'ok' | 'neutral' | 'danger' }>,
  bundledText: 'Có sẵn trong bộ cài',
  notBundledText: 'Đã nhập thêm',
  noLanguageText: 'Không có',
  emptyListText: 'Chưa có gói ngôn ngữ nào. Hãy thêm gói bằng nút “Thêm gói”.',
  removeConfirm: (name: string): string =>
    `Gỡ gói ${name}? Các chiều dịch dùng gói này sẽ không còn cho tới khi bạn thêm lại.`,

  uploadTexts: {
    uploading: 'Đang tải lên',
    installing: 'Đang kiểm và cài gói…',
    installed: (packId: string, version: string): string => `Đã cài gói ${packId} bản ${version}.`,
    replaced: (version: string): string => ` Thay cho bản ${version}.`,
    busy: 'Đang tải một gói lên. Hãy đợi tới khi xong.',
  },
  removeTexts: { done: (name: string): string => `Đã gỡ gói ${name}.` },
  verifyTexts: {
    packOk: (checked: number): string => `Toàn vẹn (${checked} tệp đã kiểm).`,
    packFailed: (failed: number): string => `Hỏng: ${failed} tệp không khớp.`,
    allOk: 'Mọi gói đều toàn vẹn.',
    someFailed: (count: number): string => `${count} gói bị hỏng. Hãy gỡ rồi thêm lại gói đó.`,
    none: 'Chưa có gói nào để kiểm.',
  },
  // Local code of a result the engine did not produce (not a contract code).
  busyCode: 'BUSY',
  // the Windows dialog could not be opened (its sentence comes from native_dialogs_ui)
  nativeFailedCode: 'NATIVE_DIALOG_FAILED',

  // [UI-ONLY] one sentence for each error code each operation can answer
  errorMessages: {
    common: {
      ERR_UNAUTHORIZED: 'Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra.',
      ERR_INTERNAL: 'Engine báo lỗi nội bộ.',
    },
    upload: {
      ERR_VALIDATION: 'Engine không nhận tệp này (sai khuôn tải lên hoặc tệp quá lớn).',
      ERR_PACK_INVALID: 'Tệp này không phải gói ngôn ngữ hợp lệ hoặc gói bị hỏng. Hãy lấy lại tệp gói.',
      // plan U-004 H7 (contract 1.2.0): a pack of the running session cannot be replaced
      ERR_CONFLICT: 'Gói này đang được dùng trong phiên dịch. Dừng phiên rồi thử lại.',
    },
    import: {
      ERR_VALIDATION: 'Engine không nhận đường dẫn tệp này.',
      ERR_NOT_FOUND: 'Không tìm thấy tệp đã chọn. Hãy chọn lại tệp gói.',
      ERR_PACK_INVALID: 'Tệp này không phải gói ngôn ngữ hợp lệ hoặc gói bị hỏng. Hãy lấy lại tệp gói.',
      ERR_CONFLICT: 'Gói này đang được dùng trong phiên dịch. Dừng phiên rồi thử lại.',
    },
    remove: {
      ERR_VALIDATION: 'Engine không chấp nhận tên gói này.',
      ERR_NOT_FOUND: 'Gói này không còn trên máy. Danh sách đã được đọc lại.',
      ERR_CONFLICT: 'Gói đang được dùng trong phiên. Hãy dừng phiên trước khi gỡ gói.',
    },
    list: {},
    verify: {},
    licenses: {},
  } as Record<string, Record<string, string>>,
} as const

export type ManagePacksUiConfigs = typeof MANAGE_PACKS_UI_CONFIGS
