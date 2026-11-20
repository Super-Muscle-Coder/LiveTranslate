// Entities of `native_dialogs_ui`: types only. Contract field names verbatim (api_contract.yaml v2.3.0 native_dialogs).

// Realises the `200` type of pick_pack_archive and pick_save_path: "object { path: string|null }". null = the person closed
// the dialog without choosing; that is an answer, not a failure.
export type PathReply = {
  path: string | null
}

// Realises the input of pick_save_path: { suggested_name: string }.
export type PickSavePathInput = {
  suggested_name: string
}

// Realises the input of open_system_settings: { target: 'microphone_privacy' }.
export type OpenSystemSettingsInput = {
  target: 'microphone_privacy'
}

// --- View models (the interface tier's own) ---

// path null = cancelled.
export type PickedPathView = {
  path: string | null
}

export type SettingsOpenedView = {
  opened: true
}
