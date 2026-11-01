// Configs of `export_diagnostics_ui`: static data only. Main imports the values (R14).

export const EXPORT_DIAGNOSTICS_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.export_diagnostics.endpoints.export_bundle
    exportBundle: {
      method: 'POST',
      path: '/diagnostics/export',
      // [UI-ONLY] zipping the logs and the settings is quick, but the disk can be slow
      timeoutMs: 60000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v1.2.0 clause_b_engine.export_diagnostics.endpoints.download_bundle
    downloadBundle: {
      method: 'GET',
      path: '/diagnostics/download',
      timeoutMs: 120000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_NOT_FOUND',
        '401': 'ERR_UNAUTHORIZED',
        '500': 'ERR_INTERNAL',
      } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v1.2.0 export_request: null = keep the bundle in the engine's exports folder (web mode)
  exportRequest: { target_path: null },

  // [UI-ONLY] presentation
  displayLocale: 'vi-VN',
  pathSeparators: /[\\/]/,
  bytesPerKilobyte: 1024,
  kilobytesPerMegabyte: 1024,
  sizeFractionDigits: 1,
  units: { kilobyte: 'KB', megabyte: 'MB' },
  filesText: (count: number): string => `${count} tệp`,
  downloadedText: (fileName: string): string => `Đã tải ${fileName} về máy.`,
  savedText: (fileName: string): string => `Đã lưu ${fileName}.`,
  // [UI-ONLY] U-006b R4: the name offered in the Windows save dialog (one click saves, so no bundle exists yet to take a name from)
  suggestedFileName: 'livetranslate-diagnostics.zip',
  // [UI-ONLY] U-006b R4: what the "Gửi báo lỗi" card says about the contents. Only what data_schema export_diagnostics says: no audio;
  // no recognised text or translation unless the session was in measurement mode.
  supportTexts: {
    normal: 'Lưu một tệp thông tin kỹ thuật để gửi kèm khi báo lỗi. Không có âm thanh; lời nói và bản dịch chỉ có nếu phiên đã bật chế độ ghi chữ.',
    recordingText:
      'Lưu một tệp thông tin kỹ thuật để gửi kèm khi báo lỗi. Không có âm thanh, nhưng chế độ ghi chữ đang bật nên tệp có thể chứa lời nói và bản dịch.',
  },
  // Local code of a result the engine did not produce (not a contract code).
  nativeFailedCode: 'NATIVE_DIALOG_FAILED',
  // [UI-ONLY] plan U-004 G1: what the bundle holds, and what it never holds
  explanation: {
    contents: 'Gói gồm nhật ký hoạt động của engine và các cài đặt của bạn.',
    noAudio: 'Gói không có âm thanh.',
    noText:
      'Nhật ký trong gói không có chữ nhận dạng hay bản dịch: engine đã xóa chúng khi đóng gói.',
    local: 'Gói nằm trên máy này cho tới khi bạn tự gửi nó đi.',
  },
  // [UI-ONLY] one sentence for each error code the two endpoints declare, where it is more specific than the common table
  errorMessages: {
    ERR_VALIDATION: 'Engine không tạo được gói chẩn đoán vì yêu cầu sai định dạng.',
    // plan U-004 G3: engine keeps only the newest bundles
    ERR_NOT_FOUND: 'Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới.',
  } as Record<string, string>,
} as const

export type ExportDiagnosticsUiConfigs = typeof EXPORT_DIAGNOSTICS_UI_CONFIGS
