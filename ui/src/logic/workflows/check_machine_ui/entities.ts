// Entities of `check_machine_ui`: types only. Contract field names verbatim (data_schema.yaml v1.2.0).

// Realises data_schema `tier_name`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'

// Realises data_schema `advice_code`.
export type AdviceCode = 'add_second_ram_stick' | 'use_light_mode' | 'machine_unsupported' | 'plug_in_power'

// Realises data_schema `session_tuning`.
export type SessionTuning = {
  asr_threads: number
  mt_threads: number
  partials_enabled: boolean
  partial_interval_min_ms: number
  partial_interval_max_ms: number
}

// Realises data_schema `machine_profile`.
export type MachineProfile = {
  tier: TierName
  tier_source: 'calibration' | 'manual'
  tuning: SessionTuning
  measurements: { asr_rtf: number; finalize_ms: number; translate_ms: number } | null
  advice: AdviceCode[]
  calibrated_wall_ms: number
  pack_fingerprint: string
}

// Realises data_schema `assessment_request` (input of POST /machine/assess).
export type AssessmentRequest = {
  force_recalibration: boolean
}

// Realises data_schema `hardware_report` (GET /machine/hardware).
export type HardwareReport = {
  os_name: string
  os_build: string
  cpu_name: string
  cpu_physical_cores: number
  cpu_logical_threads: number
  cpu_has_avx2: boolean
  ram_total_mb: number
  ram_stick_count: number | null
  ram_channel_mode: 'single' | 'dual_or_more' | 'unknown'
  disk_free_mb: number
  webview2_version: string | null
  power_source: 'ac' | 'battery' | 'unknown'
}

// Realises data_schema `tier_choice` (input of PUT /machine/tier). tier null = back to automatic (the measured tier).
export type TierChoice = {
  tier: TierName | null
}

// --- View models (the interface tier's own) ---

export type MachineStatus = 'idle' | 'checking' | 'ready' | 'failed'
export type MachineSeverity = 'idle' | 'ok' | 'caution' | 'problem'

export type MachineView = {
  status: MachineStatus
  severity: MachineSeverity
  // "Mức khuyến nghị" ... or null before there is a profile
  tierText: string | null
  sourceText: string | null
  adviceTexts: string[]
  // shown while checking; null otherwise
  progressText: string | null
  // shown when status is 'failed'; null otherwise
  failureText: string | null
}

// "auto" = the tier the measurement gave (tier_choice.tier null); the others are the three tier_name values.
export type TierChoiceId = 'auto' | TierName

export type HardwareRowView = { label: string; value: string }
export type MeasurementRowView = { label: string; value: string; explanation: string }

export type ProfileDetailView = {
  tierText: string
  // "Theo lần đo lúc <giờ>" or "Chọn bằng tay"
  sourceText: string
  tierChoiceId: TierChoiceId
  // null: the profile has no measurements (a tier chosen by hand before any measurement)
  measurements: MeasurementRowView[] | null
  noMeasurementsText: string | null
  adviceTexts: string[]
}

// What the machine page shows. The numbers are the engine's; the page ranks nothing (CLAUDE.md dieu cam 3).
export type MachineDetailView = {
  hardware: HardwareRowView[]
  // null: there is no profile yet
  profile: ProfileDetailView | null
  noProfileText: string | null
  tierChoices: Array<{ id: TierChoiceId; label: string }>
  // said when the tier was changed while a session runs
  appliesLaterText: string
  remeasureWarningText: string
}
