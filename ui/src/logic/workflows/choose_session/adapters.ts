import type { FrameSource, StreamFrame } from '../../shared/frames'
import type { HttpClient, MachinePort, SelectionSettings, SettingsPort, SignalSource } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readInteger,
  readList,
  readNullableInteger,
  readNullableNumber,
  readNullableString,
  readObject,
  readPattern,
  readString,
} from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { ChooseSessionConfigs } from './configs'
import type {
  AudioDevice,
  Direction,
  EngineType,
  InstalledPack,
  MicProbeResult,
  PackKind,
  ProbeRequest,
  SessionRef,
  SessionRequest,
  SessionStarted,
  SessionState,
  SessionSummary,
  TierName,
} from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const PACK_KINDS: readonly PackKind[] = ['vad', 'asr', 'mt']
const ENGINE_TYPES: readonly EngineType[] = ['silero_vad', 'sherpa_offline_transducer', 'sherpa_streaming', 'ct2_seq2seq']
const PROBE_STATUSES = ['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const
const INTEGRITY = ['ok', 'not_verified', 'failed'] as const
const END_REASONS = ['user_stop', 'source_ended', 'error'] as const

export function createChooseSessionAdapters(
  resources: { http: HttpClient; frames: FrameSource; settings: SettingsPort; machine: MachinePort; packsChanged: SignalSource },
  cfg: ChooseSessionConfigs,
) {
  const sessionIdPattern = new RegExp(cfg.sessionIdPattern)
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

  function readAudioDevice(x: unknown, path: string): Read<AudioDevice> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const name = readString(o.value, 'name', path)
    if (!name.ok) return name
    const hostApi = readString(o.value, 'host_api', path)
    if (!hostApi.ok) return hostApi
    const channels = readInteger(o.value, 'max_input_channels', path, 0)
    if (!channels.ok) return channels
    const rate = readInteger(o.value, 'default_sample_rate', path, 0)
    if (!rate.ok) return rate
    const isDefault = readBoolean(o.value, 'is_default', path)
    if (!isDefault.ok) return isDefault
    return {
      ok: true,
      value: {
        name: name.value,
        host_api: hostApi.value,
        max_input_channels: channels.value,
        default_sample_rate: rate.value,
        is_default: isDefault.value,
      },
    }
  }

  function readMicProbeResult(x: unknown): Read<MicProbeResult> {
    const p = 'mic_probe_result'
    const o = readObject(x, p)
    if (!o.ok) return o
    const status = readEnum(o.value, 'status', p, PROBE_STATUSES)
    if (!status.ok) return status
    const rms = readNullableNumber(o.value, 'rms_dbfs', p)
    if (!rms.ok) return rms
    const rate = readNullableInteger(o.value, 'native_sample_rate', p, 0)
    if (!rate.ok) return rate
    const bluetooth = readBoolean(o.value, 'low_quality_bluetooth_suspected', p)
    if (!bluetooth.ok) return bluetooth
    return {
      ok: true,
      value: {
        status: status.value,
        rms_dbfs: rms.value,
        native_sample_rate: rate.value,
        low_quality_bluetooth_suspected: bluetooth.value,
      },
    }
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
    const languages = readList(o.value.languages, `${path}.languages`, (item, p): Read<string> =>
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

  function readSessionStarted(x: unknown, path: string): Read<SessionStarted> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', path, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const direction = readDirection(o.value.direction, `${path}.direction`)
    if (!direction.ok) return direction
    const pivot = readBoolean(o.value, 'pivot_used', path)
    if (!pivot.ok) return pivot
    const partials = readBoolean(o.value, 'partials_enabled', path)
    if (!partials.ok) return partials
    const tier = readEnum(o.value, 'tier', path, TIERS)
    if (!tier.ok) return tier
    const logPath = readString(o.value, 'log_path', path)
    if (!logPath.ok) return logPath
    const logText = readBoolean(o.value, 'log_text', path)
    if (!logText.ok) return logText
    return {
      ok: true,
      value: {
        session_id: sessionId.value,
        direction: direction.value,
        pivot_used: pivot.value,
        partials_enabled: partials.value,
        tier: tier.value,
        log_path: logPath.value,
        log_text: logText.value,
      },
    }
  }

  function readSessionState(x: unknown): Read<SessionState> {
    const p = 'session_state'
    const o = readObject(x, p)
    if (!o.ok) return o
    const active = readBoolean(o.value, 'active', p)
    if (!active.ok) return active
    if (o.value.current === null) return { ok: true, value: { active: active.value, current: null } }
    const current = readSessionStarted(o.value.current, `${p}.current`)
    if (!current.ok) return current
    return { ok: true, value: { active: active.value, current: current.value } }
  }

  function readSessionSummary(x: unknown): Read<SessionSummary> {
    const p = 'session_summary'
    const o = readObject(x, p)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', p, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const reason = readEnum(o.value, 'ended_reason', p, END_REASONS)
    if (!reason.ok) return reason
    const errorCode = readNullableString(o.value, 'error_code', p)
    if (!errorCode.ok) return errorCode
    const duration = readInteger(o.value, 'audio_duration_ms', p, 0)
    if (!duration.ok) return duration
    const finals = readInteger(o.value, 'final_segment_count', p, 0)
    if (!finals.ok) return finals
    const translated = readInteger(o.value, 'translated_segment_count', p, 0)
    if (!translated.ok) return translated
    const dropped = readInteger(o.value, 'chunks_dropped', p, 0)
    if (!dropped.ok) return dropped
    const logPath = readString(o.value, 'log_path', p)
    if (!logPath.ok) return logPath
    return {
      ok: true,
      value: {
        session_id: sessionId.value,
        ended_reason: reason.value,
        error_code: errorCode.value,
        audio_duration_ms: duration.value,
        final_segment_count: finals.value,
        translated_segment_count: translated.value,
        chunks_dropped: dropped.value,
        log_path: logPath.value,
      },
    }
  }

  const TAG = 'choose_session'

  return {
    async listDevices(): Promise<CallResult<AudioDevice[]>> {
      const ep = cfg.endpoints.listDevices
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'list_devices', ep.labels, t, (b) => readList(b, 'audio_device_list', readAudioDevice))
    },

    async probeDevice(input: ProbeRequest): Promise<CallResult<MicProbeResult>> {
      const ep = cfg.endpoints.probeDevice
      // Exactly the contract's fields, nothing else.
      const body = { device_name: input.device_name, host_api: input.host_api, duration_ms: input.duration_ms }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'probe_device', ep.labels, t, readMicProbeResult)
    },

    async listPacks(): Promise<CallResult<InstalledPack[]>> {
      const ep = cfg.endpoints.listPacks
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'list_installed', ep.labels, t, (b) => readList(b, 'installed_pack_list', readInstalledPack))
    },

    async getSessionState(): Promise<CallResult<SessionState>> {
      const ep = cfg.endpoints.getSessionState
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'get_session_state', ep.labels, t, readSessionState)
    },

    async startSession(input: SessionRequest): Promise<CallResult<SessionStarted>> {
      const ep = cfg.endpoints.startSession
      const body = {
        source: {
          kind: input.source.kind,
          device_name: input.source.device_name,
          host_api: input.source.host_api,
          file_path: input.source.file_path,
          realtime_factor: input.source.realtime_factor,
        },
        direction: { source_lang: input.direction.source_lang, target_lang: input.direction.target_lang },
        log_text: input.log_text,
      }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'start_session', ep.labels, t, (b) => readSessionStarted(b, 'session_started'))
    },

    async stopSession(input: SessionRef): Promise<CallResult<SessionSummary>> {
      const ep = cfg.endpoints.stopSession
      const body = { session_id: input.session_id }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'stop_session', ep.labels, t, readSessionSummary)
    },

    // --- other workflows, reached through resources Main hands in ---
    subscribeFrames(listener: (frame: StreamFrame) => void): () => void {
      return resources.frames.subscribe(listener)
    },
    subscribePacksChanged(listener: () => void): () => void {
      return resources.packsChanged.subscribe(listener)
    },
    loadSavedSelection(): Promise<SelectionSettings | null> {
      return resources.settings.load()
    },
    saveSelection(selection: Omit<SelectionSettings, 'measurementMode'>): Promise<boolean> {
      return resources.settings.saveSelection(selection)
    },
    ensureMachineProfile(): Promise<boolean> {
      return resources.machine.ensureProfile()
    },
  }
}

export type ChooseSessionAdapters = ReturnType<typeof createChooseSessionAdapters>
