import type { HttpClient } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readInteger,
  readList,
  readObject,
  readPattern,
  readString,
} from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { ManageGlossaryUiConfigs } from './configs'
import type { Direction, EngineType, GlossaryEntry, GlossaryTable, InstalledPack, PackKind, TierName } from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const PACK_KINDS: readonly PackKind[] = ['vad', 'asr', 'mt']
const ENGINE_TYPES: readonly EngineType[] = ['silero_vad', 'sherpa_offline_transducer', 'sherpa_streaming', 'ct2_seq2seq']
const INTEGRITY = ['ok', 'not_verified', 'failed'] as const

const TAG = 'manage_glossary_ui'

export function createManageGlossaryUiAdapters(resources: { http: HttpClient }, cfg: ManageGlossaryUiConfigs) {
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

  function readEntry(x: unknown, path: string): Read<GlossaryEntry> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const source = readString(o.value, 'source_term', path)
    if (!source.ok) return source
    const target = readString(o.value, 'target_term', path)
    if (!target.ok) return target
    return { ok: true, value: { source_term: source.value, target_term: target.value } }
  }

  function readGlossaryTable(x: unknown): Read<GlossaryTable> {
    const p = 'glossary_table'
    const o = readObject(x, p)
    if (!o.ok) return o
    const direction = readDirection(o.value.direction, `${p}.direction`)
    if (!direction.ok) return direction
    const entries = readList(o.value.entries, `${p}.entries`, readEntry)
    if (!entries.ok) return entries
    return { ok: true, value: { direction: direction.value, entries: entries.value } }
  }

  return {
    async listPacks(): Promise<CallResult<InstalledPack[]>> {
      const ep = cfg.endpoints.listPacks
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'list_installed', ep.labels, t, (b) => readList(b, 'installed_pack_list', readInstalledPack))
    },

    // `glossary_query` is a direction: its two fields go in the query string.
    async getGlossary(input: Direction): Promise<CallResult<GlossaryTable>> {
      const ep = cfg.endpoints.getGlossary
      const query = { [cfg.queryKeys.source]: input.source_lang, [cfg.queryKeys.target]: input.target_lang }
      const t = await resources.http.send(ep.method, ep.path, { query, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'get_glossary_http', ep.labels, t, readGlossaryTable)
    },

    async saveGlossary(input: GlossaryTable): Promise<CallResult<GlossaryTable>> {
      const ep = cfg.endpoints.saveGlossary
      // Exactly the contract's fields, nothing else.
      const body = {
        direction: { source_lang: input.direction.source_lang, target_lang: input.direction.target_lang },
        entries: input.entries.map((e) => ({ source_term: e.source_term, target_term: e.target_term })),
      }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'save_glossary', ep.labels, t, readGlossaryTable)
    },
  }
}

export type ManageGlossaryUiAdapters = ReturnType<typeof createManageGlossaryUiAdapters>
