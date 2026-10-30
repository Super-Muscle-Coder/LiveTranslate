// Entities of `manage_settings_ui`: types only. Contract field names verbatim (data_schema.yaml v1.2.0).

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `user_settings`; also the input of PUT /settings (`new_settings`): all nine fields, no more.
export type UserSettings = {
  ui_language: string
  direction: Direction
  input_device_name: string | null
  input_host_api: string | null
  subtitle_font_scale: number
  subtitle_theme: 'light' | 'dark' | 'system'
  show_source_line: boolean
  measurement_mode: boolean
  glossary_enabled: boolean
}

// --- View models (the interface tier's own) ---

export type SelectionView = {
  sourceLang: string
  targetLang: string
  deviceName: string | null
  hostApi: string | null
  measurementMode: boolean
}

export type SettingsView = {
  uiLanguage: string
  fontScale: number
  // the scale as a percentage, for people ("110%")
  fontScaleText: string
  theme: 'light' | 'dark' | 'system'
  showSourceLine: boolean
  measurementMode: boolean
  glossaryEnabled: boolean
  // the font-size buttons stop at the contract range (plan U-004 H3)
  canSmaller: boolean
  canLarger: boolean
  selection: SelectionView
}

// What the font-size buttons ask for.
export type FontScaleAction = 'smaller' | 'larger' | 'default'

// Raw input of Routers.saveSelection: what the choose-session screen holds.
export type SelectionDraft = {
  sourceLang: string
  targetLang: string
  deviceName: string | null
  hostApi: string | null
}
