// Entities of `check_machine_ui`: types only. Contract field names verbatim (data_schema.yaml v1.1.0).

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
