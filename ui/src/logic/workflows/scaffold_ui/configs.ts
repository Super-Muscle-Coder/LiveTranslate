// Platform workflow `scaffold_ui` - Configs (static data only).
export const SCAFFOLD_UI_CONFIGS = {
  // [CONTRACT] api_contract.yaml v1.2.0 clause_a_common.endpoint_forms.http: token in header X-LT-Token
  tokenHeader: 'X-LT-Token',
  // [CONTRACT] api_contract.yaml v1.2.0 clause_a_common.endpoint_forms.websocket: token in query string
  tokenQueryKey: 'token',
  // [CONTRACT] data_schema.yaml v1.2.0 mandatory_rules: Main passes the API address and token through URL parameters;
  // engine/README_dev.md "Chế độ web": they travel in the fragment as #api=...&token=...
  fragmentKeys: { api: 'api', token: 'token', view: 'view' },
  // [UI-ONLY] value of the `view` fragment key that opens the subtitles-only window (not an engine value)
  subtitlesOnlyView: 'subtitles_only',
  // [CONTRACT] data_schema.yaml v1.2.0 mandatory_rules: engine binds 127.0.0.1 only (Host check: 127.0.0.1 or localhost)
  apiPattern: '^http://(127\\.0\\.0\\.1|localhost):[0-9]{1,5}$',
  // [UI-ONLY] token alphabet and length accepted from the fragment (engine generates a random URL-safe token)
  tokenPattern: '^[A-Za-z0-9_-]{8,256}$',
  // [UI-ONLY] per-tab storage keys (sessionStorage; never localStorage)
  storageKeys: { api: 'lt.api', token: 'lt.token', view: 'lt.view' },
  // [CONTRACT] data_schema.yaml v1.2.0 subscribe_request: client_id is 1..64 chars of a-z0-9-
  clientIdByteLength: 16,
  // [CONTRACT] api_contract.yaml v1.2.0 native_dialogs (form js_bridge): the bridge is there when this entry's function is
  // callable on window.pywebview.api; its answers are read like labels 200 (result) and 500 (a returned error object)
  nativeBridgeProbe: 'pick_pack_archive',
  nativeBridgeOkLabel: 200,
  nativeBridgeErrorLabel: 500,
} as const

export type ScaffoldUiConfigs = typeof SCAFFOLD_UI_CONFIGS
