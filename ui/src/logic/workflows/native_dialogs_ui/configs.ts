// Configs of `native_dialogs_ui`: static data only. Main imports the values (R14).
const BRIDGE_LABELS = { '200': 'ok', '500': 'ERR_INTERNAL' } as Record<string, string>

export const NATIVE_DIALOGS_UI_CONFIGS = {
  // [CONTRACT] api_contract.yaml v1.2.0 clause_a_common.cross_cutting.native_dialogs.entries (form js_bridge: address = the
  // function's name on window.pywebview.api; labels are those of the entry's `output`)
  entries: {
    pickPackArchive: { address: 'pick_pack_archive', labels: BRIDGE_LABELS },
    pickSavePath: { address: 'pick_save_path', labels: BRIDGE_LABELS },
    openSystemSettings: { address: 'open_system_settings', labels: BRIDGE_LABELS },
  },
  // [CONTRACT] api_contract.yaml v1.2.0 native_dialogs.entries.open_system_settings.input.target
  microphonePrivacyTarget: 'microphone_privacy',

  // [UI-ONLY] one sentence per operation; the bridge's own message is never shown (it may be English text or hold a path)
  dialogFailedText: 'Không mở được hộp chọn của Windows. Hãy thử lại; nếu vẫn không được, khởi động lại ứng dụng.',
  settingsFailedText: 'Không mở được Cài đặt của Windows. Hãy mở thủ công theo các bước ở trên.',
} as const

export type NativeDialogsUiConfigs = typeof NATIVE_DIALOGS_UI_CONFIGS
