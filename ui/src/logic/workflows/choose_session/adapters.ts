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
  LanguageSupport,
  LaneInfo,
  LaneSwitchRequest,
  LaneSwitchResult,
  MicProbeResult,
  ProbeRequest,
  SessionRef,
  SessionRequest,
  SessionStarted,
  SessionState,
  SessionSummary,
  TierName,
} from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const PROBE_STATUSES = ['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const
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

  function readLanguageCode(item: unknown, p: string): Read<string> {
    return typeof item === 'string' && languagePattern.test(item) ? { ok: true, value: item } : { ok: false, reason: `${p}: wrong format` }
  }

  function readLanguageSupport(x: unknown): Read<LanguageSupport> {
    const p = 'language_support'
    const o = readObject(x, p)
    if (!o.ok) return o
    const speech = readList(o.value.speech_languages, `${p}.speech_languages`, readLanguageCode)
    if (!speech.ok) return speech
    const reachable = readList(o.value.reachable, `${p}.reachable`, readDirection)
    if (!reachable.ok) return reachable
    return { ok: true, value: { speech_languages: speech.value, reachable: reachable.value } }
  }

  function readLaneInfo(x: unknown, p: string): Read<LaneInfo> {
    const o = readObject(x, p)
    if (!o.ok) return o
    const laneId = readInteger(o.value, 'lane_id', p, 1)
    if (!laneId.ok) return laneId
    const source = readPattern(o.value, 'source_lang', p, languagePattern)
    if (!source.ok) return source
    const targets = readList(o.value.target_langs, `${p}.target_langs`, readLanguageCode)
    if (!targets.ok) return targets
    const pivot = readBoolean(o.value, 'pivot_used', p)
    if (!pivot.ok) return pivot
    const ready = readBoolean(o.value, 'ready', p)
    if (!ready.ok) return ready
    return { ok: true, value: { lane_id: laneId.value, source_lang: source.value, target_langs: targets.value, pivot_used: pivot.value, ready: ready.value } }
  }

  function readSessionStarted(x: unknown, path: string): Read<SessionStarted> {
    const o = readObject(x, path)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', path, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const lanes = readList(o.value.lanes, `${path}.lanes`, readLaneInfo)
    if (!lanes.ok) return lanes
    if (lanes.value.length < 1 || lanes.value.length > cfg.maxLanes) return { ok: false, reason: `${path}.lanes: wrong number of lanes` }
    const activeLane = readNullableInteger(o.value, 'active_lane_id', path, 1)
    if (!activeLane.ok) return activeLane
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
        lanes: lanes.value,
        active_lane_id: activeLane.value,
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

  function readLaneSwitchResult(x: unknown): Read<LaneSwitchResult> {
    const p = 'lane_switch_result'
    const o = readObject(x, p)
    if (!o.ok) return o
    const active = readNullableInteger(o.value, 'active_lane_id', p, 1)
    if (!active.ok) return active
    return { ok: true, value: { active_lane_id: active.value } }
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

    async getLanguageSupport(): Promise<CallResult<LanguageSupport>> {
      const ep = cfg.endpoints.getLanguageSupport
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'get_language_support', ep.labels, t, readLanguageSupport)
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
        lanes: input.lanes.map((lane) => ({ source_lang: lane.source_lang, target_langs: [...lane.target_langs] })),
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

    async setActiveLane(input: LaneSwitchRequest): Promise<CallResult<LaneSwitchResult>> {
      const ep = cfg.endpoints.setActiveLane
      // Exactly the contract's fields, nothing else.
      const body = { session_id: input.session_id, lane_id: input.lane_id }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse(TAG, 'set_active_lane', ep.labels, t, readLaneSwitchResult)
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
