// Entities of `manage_packs_ui`: types only. Contract field names verbatim (data_schema.yaml v2.3.0).

// Realises data_schema `direction`.
export type Direction = {
  source_lang: string
  target_lang: string
}

// Realises data_schema `tier_name`, `pack_kind`, `engine_type`.
export type TierName = 'below_minimum' | 'minimum' | 'recommended'
export type PackKind = 'vad' | 'asr' | 'mt' | 'punct'
export type EngineType = 'silero_vad' | 'sherpa_offline_transducer' | 'sherpa_streaming' | 'ct2_seq2seq' | 'onnx_token_classifier'

// Realises data_schema `installed_pack`.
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

// Realises data_schema `pack_upload`: the file is a Blob here (the contract's `bytes`), sent as the multipart part `content`.
export type PackUpload = {
  file_name: string
  content: Blob
}

// Realises data_schema `pack_import_result`.
export type PackImportResult = {
  pack_id: string
  version: string
  replaced_version: string | null
  files_verified: number
}

// Realises data_schema `removal_order`.
export type RemovalOrder = {
  pack_id: string
}

// Realises data_schema `pack_check_report`.
export type PackCheckReport = {
  pack_id: string
  ok: boolean
  files_checked: number
  files_failed: string[]
  reason: string | null
}

// Realises data_schema `license_entry`.
export type LicenseEntry = {
  pack_id: string
  component_name: string
  license_name: string
  attribution_text: string
  license_text: string
  upstream_url: string
}

// --- View models (the interface tier's own) ---

export type PackRowView = {
  packId: string
  version: string
  kindText: string
  languagesText: string
  directionsText: string
  // what the pack is for, in one cell: its translation directions if it has any, else the languages it hears
  scopeText: string
  sizeText: string
  integrityText: string
  integrityTone: 'ok' | 'neutral' | 'danger'
  licenseName: string
  originText: string
  // the sentence the confirmation box asks before this pack is removed
  removeConfirmText: string
}

export type PackListView = {
  rows: PackRowView[]
  // shown instead of the table when there is no pack; null otherwise
  emptyText: string | null
  // true when the last check failed (connection or engine): the page says so and offers the check again
  checkFailed: boolean
}

export type UploadPhase = 'idle' | 'uploading' | 'installing'

// What the upload shows while it runs.
export type UploadProgressView = {
  phase: UploadPhase
  // 0..100 while uploading; null when there is nothing to measure (idle, installing)
  percent: number | null
  text: string
}

export type UploadDoneView = {
  packId: string
  version: string
  text: string
}

export type RemoveDoneView = {
  text: string
}

export type PackCheckRowView = {
  packId: string
  ok: boolean
  text: string
}

export type VerifyView = {
  rows: PackCheckRowView[]
  summaryText: string
  allOk: boolean
}

export type LicenseView = {
  packId: string
  componentName: string
  licenseName: string
  attributionText: string
  // read-only text of the link; nothing opens it
  upstreamUrl: string
  licenseText: string
}

export type LicenseListView = {
  entries: LicenseView[]
}

// Realises data_schema `import_order` (input of POST /packs/import): the path of a pack archive the engine can read.
export type ImportOrder = {
  archive_path: string
}

// Raw inputs of Routers.
export type UploadDraft = { fileName: string; content: Blob }
export type RemoveDraft = { packId: string }
