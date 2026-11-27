// Entities of `export_diagnostics_ui`: types only. Contract field names verbatim (data_schema.yaml v2.8.0).

// Realises data_schema `export_request` (input of POST /diagnostics/export). target_path null: the engine keeps the
// bundle in its own exports folder (web mode), to be fetched with `bundle_ref`.
export type ExportRequest = {
  target_path: string | null
}

// Realises data_schema `diagnostic_bundle` (output of POST /diagnostics/export).
export type DiagnosticBundle = {
  zip_path: string
  size_bytes: number
  files_included: number
}

// Realises data_schema `bundle_ref` (query of GET /diagnostics/download).
export type BundleRef = {
  file_name: string
}

// --- View models (the interface tier's own) ---

export type BundleView = {
  // the last part of zip_path, never the whole path
  fileName: string
  sizeText: string
  filesText: string
}

// The sentences shown before anything is made: what the bundle holds, what it never holds, where it stays (plan U-004 G1).
export type ExplanationView = {
  lines: string[]
}

export type DownloadView = {
  text: string
}
