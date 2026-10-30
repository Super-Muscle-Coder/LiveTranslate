// Entities of `manage_glossary_ui`: types only. Contract field names verbatim (data_schema.yaml v1.2.0).

// Realises data_schema `direction` (also `glossary_query`, the input of GET /glossary).
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `tier_name`, `pack_kind`, `engine_type`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'
export type PackKind = 'vad' | 'asr' | 'mt'
export type EngineType = 'silero_vad' | 'sherpa_offline_transducer' | 'sherpa_streaming' | 'ct2_seq2seq'

// Realises data_schema `installed_pack` (read only to learn which directions exist).
export type InstalledPack = {
  pack_id: string
  version: string
  kind: PackKind
  languages: string[]
  directions: Direction[]
  engine_type: EngineType
  min_tier: TierName
  size_bytes: number
  integrity: 'ok' | 'not_verified' | 'failed'
  license_name: string
  bundled: boolean
}

// Realises data_schema `glossary_entry`.
export type GlossaryEntry = {
  source_term: string
  target_term: string
}

// Realises data_schema `glossary_table`; also the input of PUT /glossary (`glossary_update`).
export type GlossaryTable = {
  direction: Direction
  entries: GlossaryEntry[]
}

// --- View models (the interface tier's own) ---

export type GlossaryDirectionView = {
  // "vi>en"
  id: string
  label: string
}

export type GlossarySetupView = {
  directions: GlossaryDirectionView[]
  selectedDirectionId: string | null
  // shown when no direction can be offered; null otherwise
  noDirectionText: string | null
}

// A row as the user edits it: both cells are plain text, not yet checked.
export type GlossaryRowView = {
  source: string
  target: string
}

export type GlossaryTableView = {
  directionId: string
  rows: GlossaryRowView[]
}

export type GlossarySavedView = GlossaryTableView & {
  text: string
}

// Raw inputs of Routers.
export type GlossarySaveDraft = { directionId: string; rows: GlossaryRowView[] }

// What can be wrong with a row (detected in Routers, worded in Services).
export type RowProblemKind = 'empty_source' | 'empty_target' | 'duplicate_source'
export type RowProblem = { index: number; field: 'source' | 'target'; kind: RowProblemKind }
