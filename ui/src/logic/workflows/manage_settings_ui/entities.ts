// Entities of `manage_settings_ui`: types only. Contract field names verbatim (data_schema.yaml v2.8.0).

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `user_settings`; also the input of PUT /settings (`new_settings`): all thirteen fields, no more.
export type UserSettings = {
  ui_language: string
  direction: Direction
  session_mode: 'one_way' | 'conversation'
  conversation_languages: string[]
  read_language: string | null
  input_device_name: string | null
  input_host_api: string | null
  subtitle_font_scale: number
  // U-019 B (contract 2.7.0): no longer shown or used; read and sent back unchanged so the engine keeps what it stored
  subtitle_theme: 'light' | 'dark' | 'system'
  // the colour mode of the whole application (the subtitle frame follows it)
  ui_theme: 'light' | 'dark' | 'system'
  show_source_line: boolean
  measurement_mode: boolean
  glossary_enabled: boolean
}

// --- View models (the interface tier's own) ---

export type SelectionView = {
  sourceLang: string
  targetLang: string
  sessionMode: 'one_way' | 'conversation'
  conversationLanguages: string[]
  deviceName: string | null
  hostApi: string | null
  measurementMode: boolean
}

export type SettingsView = {
  // the saved interface language as the engine gave it (a code; the interface uses it only when it supports it)
  uiLanguage: string
  // the language the person reads a conversation in (user_settings.read_language); null = not chosen yet
  readLanguage: string | null
  fontScale: number
  // the scale as a percentage, for people ("110%")
  fontScaleText: string
  theme: 'light' | 'dark' | 'system'
  showSourceLine: boolean
  measurementMode: boolean
  // the font-size buttons stop at the contract range (plan U-004 H3)
  canSmaller: boolean
  canLarger: boolean
  // what the font-size slider needs, all in percent: the range is the contract's, turned into percent here and nowhere else
  fontControl: FontControlView
  // how long the screens wait before they act (milliseconds)
  timing: SettingsTimingView
  selection: SelectionView
}

export type FontControlView = {
  percent: number
  min: number
  max: number
  step: number
  // scale = percent / percentScale
  percentScale: number
}

export type SettingsTimingView = {
  // a slider moved with the keyboard is saved once the keys have been still for this long
  sliderCommitMs: number
  // "saved" stays on screen this long
  savedNoticeMs: number
}

// What the font-size buttons ask for.
export type FontScaleAction = 'smaller' | 'larger' | 'default'

// Raw input of Routers.saveSelection: what the choose-session screen holds.
export type SelectionDraft = {
  sourceLang: string
  targetLang: string
  sessionMode: 'one_way' | 'conversation'
  conversationLanguages: string[]
  deviceName: string | null
  hostApi: string | null
}
