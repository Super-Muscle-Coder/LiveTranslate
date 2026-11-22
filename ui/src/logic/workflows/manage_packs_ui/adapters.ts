import type { HttpClient, NativeDialogsPort, NativePick, SignalPublisher, UploadClient } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readInteger,
  readList,
  readNothing,
  readNullableString,
  readObject,
  readPattern,
  readString,
} from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { ManagePacksUiConfigs } from './configs'
import type {
  Direction,
  EngineType,
  ImportOrder,
  InstalledPack,
  LicenseEntry,
  PackCheckReport,
  PackImportResult,
  PackKind,
  PackUpload,
  RemovalOrder,
  TierName,
} from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const PACK_KINDS: readonly PackKind[] = ['vad', 'asr', 'mt', 'punct']
const ENGINE_TYPES: readonly EngineType[] = ['silero_vad', 'sherpa_offline_transducer', 'sherpa_streaming', 'ct2_seq2seq', 'onnx_token_classifier']
const INTEGRITY = ['ok', 'not_verified', 'failed'] as const

const TAG = 'manage_packs_ui'

export function createManagePacksUiAdapters(
  resources: { http: HttpClient; upload: UploadClient; packsChanged: SignalPublisher; native: NativeDialogsPort },
  cfg: ManagePacksUiConfigs,
) {
  const languagePattern = new RegExp(cfg.languageCodePattern)

  function readDirection(x: unknown, path: string): Read<Direction> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const source = readPattern(o.value, 'source_lang', path, languagePattern)
    if (!source.ok) return source
    const target = readPattern(o.value, 'target_lang', path, languagePattern)
    if (!target.ok) return target
    return { ok: true, value: { source_lang: source.value, target_lang: target.value } }
  }

  function readInstalledPack(x: unknown, path: string): Read<InstalledPack> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const packId = readString(o.value, 'pack_id', path)
    if (!packId.ok) return packId
    const version = readString(o.value, 'version', path)
    if (!version.ok) return version
    const kind = readEnum(o.value, 'kind', path, PACK_KINDS)
    if (!kind.ok) return kind
    const languages = readList(
      o.value.languages,
      `${path}.languages`,
      (item, p): Read<string> =>
        typeof item === 'string' && languagePattern.test(item) ? { ok: true, value: item } : { ok: false, reason: `${p}: wrong format` },
    )
    if (!languages.ok) return languages
    const directions = readList(o.value.directions, `${path}.directions`, readDirection)
    if (!directions.ok) return directions
    const engineType = readEnum(o.value, 'engine_type', path, ENGINE_TYPES)
    if (!engineType.ok) return engineType
    const minTier = readEnum(o.value, 'min_tier', path, TIERS)
    if (!minTier.ok) return minTier
    const size = readInteger(o.value, 'size_bytes', path, 0)
    if (!size.ok) return size
    const integrity = readEnum(o.value, 'integrity', path, INTEGRITY)
    if (!integrity.ok) return integrity
    const license = readString(o.value, 'license_name', path)
    if (!license.ok) return license
    const bundled = readBoolean(o.value, 'bundled', path)
    if (!bundled.ok) return bundled
    return {
      ok: true,
      value: {
        pack_id: packId.value,
        version: version.value,
        kind: kind.value,
        languages: languages.value,
        directions: directions.value,
        engine_type: engineType.value,
        min_tier: minTier.value,
        size_bytes: size.value,
        integrity: integrity.value,
        license_name: license.value,
        bundled: bundled.value,
      },
    }
  }

  function readImportResult(x: unknown): Read<PackImportResult> {
    const p = 'pack_import_result'
    const o = readObject(x, p)
    if (!o.ok) return o
    const packId = readString(o.value, 'pack_id', p)
    if (!packId.ok) return packId
    const version = readString(o.value, 'version', p)
    if (!version.ok) return version
    const replaced = readNullableString(o.value, 'replaced_version', p)
    if (!replaced.ok) return replaced
    const verified = readInteger(o.value, 'files_verified', p, 0)
    if (!verified.ok) return verified
    return {
      ok: true,
      value: { pack_id: packId.value, version: version.value, replaced_version: replaced.value, files_verified: verified.value },
    }
  }

  function readCheckReport(x: unknown, path: string): Read<PackCheckReport> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const packId = readString(o.value, 'pack_id', path)
    if (!packId.ok) return packId
    const ok = readBoolean(o.value, 'ok', path)
    if (!ok.ok) return ok
    const checked = readInteger(o.value, 'files_checked', path, 0)
    if (!checked.ok) return checked
    const failed = readList(
      o.value.files_failed,
      `${path}.files_failed`,
      (item, p): Read<string> => (typeof item === 'string' ? { ok: true, value: item } : { ok: false, reason: `${p}: expected string` }),
    )
    if (!failed.ok) return failed
    const reason = readNullableString(o.value, 'reason', path)
    if (!reason.ok) return reason
    return {
      ok: true,
      value: { pack_id: packId.value, ok: ok.value, files_checked: checked.value, files_failed: failed.value, reason: reason.value },
    }
  }

  function readLicenseEntry(x: unknown, path: string): Read<LicenseEntry> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const packId = readString(o.value, 'pack_id', path)
    if (!packId.ok) return packId
    const component = readString(o.value, 'component_name', path)
    if (!component.ok) return component
    const license = readString(o.value, 'license_name', path)
    if (!license.ok) return license
    const attribution = readString(o.value, 'attribution_text', path)
    if (!attribution.ok) return attribution
    const text = readString(o.value, 'license_text', path)
    if (!text.ok) return text
    const upstream = readString(o.value, 'upstream_url', path)
    if (!upstream.ok) return upstream
    return {
      ok: true,
      value: {
        pack_id: packId.value,
        component_name: component.value,
        license_name: license.value,
        attribution_text: attribution.value,
        license_text: text.value,
        upstream_url: upstream.value,
      },
    }
  }

  return {
    async listPacks(): Promise<CallResult<InstalledPack[]>> {
      const ep = cfg.endpoints.listPacks
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'list_installed', ep.labels, t, (b) => readList(b, 'installed_pack_list', readInstalledPack))
    },

    // The file goes out as multipart: the file as the part `content`, its original name as the part `file_name`.
    async uploadPack(
      input: PackUpload,
      hooks: { onProgress: (sentBytes: number, totalBytes: number) => void; onSent: () => void },
    ): Promise<CallResult<PackImportResult>> {
      const ep = cfg.endpoints.uploadPack
      const t = await resources.upload.send(ep.path, {
        fields: { [cfg.uploadParts.fileName]: input.file_name },
        file: { part: cfg.uploadParts.file, content: input.content, fileName: input.file_name },
        timeoutMs: ep.timeoutMs,
        onProgress: hooks.onProgress,
        onSent: hooks.onSent,
      })
      return classifyResponse(TAG, 'import_pack_upload', ep.labels, t, readImportResult)
    },

    // Desktop mode: the dialog of Windows gives a path and the engine reads the archive itself (no upload).
    async importPack(input: ImportOrder): Promise<CallResult<PackImportResult>> {
      const ep = cfg.endpoints.importPack
      // Exactly the contract's field, nothing else.
      const body = { archive_path: input.archive_path }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'import_pack_http', ep.labels, t, readImportResult)
    },

    pickPackArchive(): Promise<NativePick> {
      return resources.native.pickPackArchive()
    },

    async removePack(input: RemovalOrder): Promise<CallResult<null>> {
      const ep = cfg.endpoints.removePack
      const body = { pack_id: input.pack_id }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'remove_pack', ep.labels, t, readNothing)
    },

    async verifyPacks(): Promise<CallResult<PackCheckReport[]>> {
      const ep = cfg.endpoints.verifyPacks
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'verify_installed', ep.labels, t, (b) => readList(b, 'pack_check_report_list', readCheckReport))
    },

    async listLicenses(): Promise<CallResult<LicenseEntry[]>> {
      const ep = cfg.endpoints.listLicenses
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'list_licenses', ep.labels, t, (b) => readList(b, 'license_entry_list', readLicenseEntry))
    },

    // Tells the other interface workflows (through the resource Main wired) that the set of packs may have changed.
    announcePacksChanged(): void {
      resources.packsChanged.notify()
    },
  }
}

export type ManagePacksUiAdapters = ReturnType<typeof createManagePacksUiAdapters>
