// Configs of `manage_packs_ui`: static data only. Main imports the values (R14).
import type { TextKey } from '../../shared/i18n/translator'

const IMPLICIT = { '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as const

export const MANAGE_PACKS_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.list_installed_http
    listPacks: {
      method: 'GET',
      path: '/packs',
      // [UI-ONLY] plan U-003: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.import_pack_upload
    uploadPack: {
      method: 'POST',
      path: '/packs/upload',
      // [UI-ONLY] plan U-003 P1: the engine checks SHA-256 and unpacks after it received the file
      timeoutMs: 600000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '409': 'ERR_CONFLICT', '422': 'ERR_PACK_INVALID', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.import_pack_http: the application window
    // (desktop mode) hands the engine the path the Windows dialog returned, instead of uploading the file
    importPack: {
      method: 'POST',
      path: '/packs/import',
      // [UI-ONLY] same work as the upload after the file has arrived: SHA-256 check and unpacking
      timeoutMs: 600000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_NOT_FOUND',
        '409': 'ERR_CONFLICT',
        '422': 'ERR_PACK_INVALID',
        ...IMPLICIT,
      } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.remove_pack
    removePack: {
      method: 'POST',
      path: '/packs/remove',
      timeoutMs: 30000,
      labels: { '200': 'ok', '400': 'ERR_VALIDATION', '404': 'ERR_NOT_FOUND', '409': 'ERR_CONFLICT', ...IMPLICIT } as Record<
        string,
        string
      >,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.verify_installed
    verifyPacks: {
      method: 'POST',
      path: '/packs/verify',
      // [UI-ONLY] plan U-003 P3: the engine reads every file of every pack again
      timeoutMs: 300000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.manage_packs.endpoints.list_licenses
    listLicenses: {
      method: 'GET',
      path: '/packs/licenses',
      timeoutMs: 10000,
      labels: { '200': 'ok', ...IMPLICIT } as Record<string, string>,
    },
  },
  // [CONTRACT] data_schema.yaml v2.3.0 language_code: ISO 639-1, lowercase
  languageCodePattern: '^[a-z]{2}$',
  // [CONTRACT] api_contract.yaml v2.3.0 endpoint_forms.http_upload + data_schema pack_upload: the file is the part
  // `content`, its original name travels in the part `file_name`
  uploadParts: { file: 'content', fileName: 'file_name' },

  // [UI-ONLY] presentation; numbers follow the interface language, sentences are dictionary keys
  displayLocales: { vi: 'vi', en: 'en-US' } as Record<string, string>,
  percentScale: 100,
  // the spoken/written percentage changes in steps of this many points, so a screen reader is not flooded
  progressTextStep: 10,
  bytesPerUnit: 1000,
  sizeUnits: ['B', 'KB', 'MB', 'GB'] as readonly string[],
  sizeFractionDigits: 1,
  arrow: '→',
  separator: ', ',
  kindOrder: ['vad', 'asr', 'mt', 'punct'] as readonly string[],
  kindTexts: { vad: 'packs.kind.vad', asr: 'packs.kind.asr', mt: 'packs.kind.mt', punct: 'packs.kind.punct' } as Record<string, TextKey>,
  integrityTexts: {
    ok: { text: 'packs.integrity.ok', tone: 'ok' },
    not_verified: { text: 'packs.integrity.not_verified', tone: 'neutral' },
    failed: { text: 'packs.integrity.failed', tone: 'danger' },
    checking: { text: 'packs.integrity.checking', tone: 'neutral' },
    check_failed: { text: 'packs.integrity.check_failed', tone: 'neutral' },
  } as Record<string, { text: TextKey; tone: 'ok' | 'neutral' | 'danger' }>,
  bundledText: 'packs.origin.bundled' as TextKey,
  notBundledText: 'packs.origin.imported' as TextKey,
  noLanguageText: 'packs.no_language' as TextKey,
  emptyListText: 'packs.empty' as TextKey,
  removeConfirm: 'packs.remove.confirm' as TextKey,

  uploadTexts: {
    uploading: 'packs.upload.uploading' as TextKey,
    installing: 'packs.upload.installing' as TextKey,
    installed: 'packs.upload.installed' as TextKey,
    replaced: 'packs.upload.replaced' as TextKey,
    busy: 'packs.upload.busy' as TextKey,
  },
  removeTexts: { done: 'packs.remove.done' as TextKey },
  verifyTexts: {
    packOk: 'packs.verify.pack_ok' as TextKey,
    packFailed: 'packs.verify.pack_failed' as TextKey,
    allOk: 'packs.verify.all_ok' as TextKey,
    someFailed: 'packs.verify.some_failed' as TextKey,
    none: 'packs.verify.none' as TextKey,
  },
  // Local code of a result the engine did not produce (not a contract code).
  busyCode: 'BUSY',
  // the Windows dialog could not be opened (its sentence comes from native_dialogs_ui)
  nativeFailedCode: 'NATIVE_DIALOG_FAILED',

  // [UI-ONLY] one sentence (a dictionary key) for each error code each operation can answer
  errorMessages: {
    common: {
      ERR_UNAUTHORIZED: 'error.ERR_UNAUTHORIZED',
      ERR_INTERNAL: 'session.error.internal',
    },
    upload: {
      ERR_VALIDATION: 'packs.error.upload_validation',
      ERR_PACK_INVALID: 'packs.error.pack_invalid',
      // plan U-004 H7 (contract 1.2.0): a pack of the running session cannot be replaced
      ERR_CONFLICT: 'packs.error.in_use_add',
    },
    import: {
      ERR_VALIDATION: 'packs.error.import_validation',
      ERR_NOT_FOUND: 'packs.error.import_not_found',
      ERR_PACK_INVALID: 'packs.error.pack_invalid',
      ERR_CONFLICT: 'packs.error.in_use_add',
    },
    remove: {
      ERR_VALIDATION: 'packs.error.remove_validation',
      ERR_NOT_FOUND: 'packs.error.remove_not_found',
      ERR_CONFLICT: 'packs.error.in_use_remove',
    },
    list: {},
    verify: {},
    licenses: {},
  } as Record<string, Record<string, TextKey>>,
} as const

export type ManagePacksUiConfigs = typeof MANAGE_PACKS_UI_CONFIGS
