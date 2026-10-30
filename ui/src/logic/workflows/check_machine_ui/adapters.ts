import type { HttpClient } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readInteger,
  readList,
  readNullableString,
  readNumber,
  readObject,
  readString,
} from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { CheckMachineUiConfigs } from './configs'
import type {
  AdviceCode,
  AssessmentRequest,
  HardwareReport,
  MachineProfile,
  SessionTuning,
  TierChoice,
  TierName,
} from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const SOURCES = ['calibration', 'manual'] as const
const CHANNEL_MODES = ['single', 'dual_or_more', 'unknown'] as const
const POWER_SOURCES = ['ac', 'battery', 'unknown'] as const
const ADVICE: readonly AdviceCode[] = ['add_second_ram_stick', 'use_light_mode', 'machine_unsupported', 'plug_in_power']

function readTuning(x: unknown): Read<SessionTuning> {
  const p = 'machine_profile.tuning'
  const o = readObject(x, p)
  if (!o.ok) return o
  const asr = readInteger(o.value, 'asr_threads', p, 0)
  if (!asr.ok) return asr
  const mt = readInteger(o.value, 'mt_threads', p, 0)
  if (!mt.ok) return mt
  const partials = readBoolean(o.value, 'partials_enabled', p)
  if (!partials.ok) return partials
  const min = readInteger(o.value, 'partial_interval_min_ms', p, 0)
  if (!min.ok) return min
  const max = readInteger(o.value, 'partial_interval_max_ms', p, 0)
  if (!max.ok) return max
  return {
    ok: true,
    value: {
      asr_threads: asr.value,
      mt_threads: mt.value,
      partials_enabled: partials.value,
      partial_interval_min_ms: min.value,
      partial_interval_max_ms: max.value,
    },
  }
}

function readMeasurements(x: unknown): Read<MachineProfile['measurements']> {
  if (x === null) return { ok: true, value: null }
  const p = 'machine_profile.measurements'
  const o = readObject(x, p)
  if (!o.ok) return o
  const rtf = readNumber(o.value, 'asr_rtf', p)
  if (!rtf.ok) return rtf
  const finalize = readInteger(o.value, 'finalize_ms', p, 0)
  if (!finalize.ok) return finalize
  const translate = readInteger(o.value, 'translate_ms', p, 0)
  if (!translate.ok) return translate
  return { ok: true, value: { asr_rtf: rtf.value, finalize_ms: finalize.value, translate_ms: translate.value } }
}

function readMachineProfile(x: unknown): Read<MachineProfile> {
  const p = 'machine_profile'
  const o = readObject(x, p)
  if (!o.ok) return o
  const tier = readEnum(o.value, 'tier', p, TIERS)
  if (!tier.ok) return tier
  const source = readEnum(o.value, 'tier_source', p, SOURCES)
  if (!source.ok) return source
  const tuning = readTuning(o.value.tuning)
  if (!tuning.ok) return tuning
  const measurements = readMeasurements(o.value.measurements)
  if (!measurements.ok) return measurements
  const advice = readList(o.value.advice, `${p}.advice`, (item, path): Read<AdviceCode> => {
    const hit = ADVICE.find((a) => a === item)
    return hit !== undefined ? { ok: true, value: hit } : { ok: false, reason: `${path}: not an allowed value` }
  })
  if (!advice.ok) return advice
  const calibrated = readInteger(o.value, 'calibrated_wall_ms', p, null)
  if (!calibrated.ok) return calibrated
  const fingerprint = readString(o.value, 'pack_fingerprint', p)
  if (!fingerprint.ok) return fingerprint
  return {
    ok: true,
    value: {
      tier: tier.value,
      tier_source: source.value,
      tuning: tuning.value,
      measurements: measurements.value,
      advice: advice.value,
      calibrated_wall_ms: calibrated.value,
      pack_fingerprint: fingerprint.value,
    },
  }
}

function readHardwareReport(x: unknown): Read<HardwareReport> {
  const p = 'hardware_report'
  const o = readObject(x, p)
  if (!o.ok) return o
  const osName = readString(o.value, 'os_name', p)
  if (!osName.ok) return osName
  const osBuild = readString(o.value, 'os_build', p)
  if (!osBuild.ok) return osBuild
  const cpuName = readString(o.value, 'cpu_name', p)
  if (!cpuName.ok) return cpuName
  const cores = readInteger(o.value, 'cpu_physical_cores', p, 0)
  if (!cores.ok) return cores
  const threads = readInteger(o.value, 'cpu_logical_threads', p, 0)
  if (!threads.ok) return threads
  const avx2 = readBoolean(o.value, 'cpu_has_avx2', p)
  if (!avx2.ok) return avx2
  const ram = readInteger(o.value, 'ram_total_mb', p, 0)
  if (!ram.ok) return ram
  let sticks: number | null = null
  if (o.value.ram_stick_count !== null) {
    const read = readInteger(o.value, 'ram_stick_count', p, 0)
    if (!read.ok) return read
    sticks = read.value
  }
  const channel = readEnum(o.value, 'ram_channel_mode', p, CHANNEL_MODES)
  if (!channel.ok) return channel
  const disk = readInteger(o.value, 'disk_free_mb', p, 0)
  if (!disk.ok) return disk
  const webview2 = readNullableString(o.value, 'webview2_version', p)
  if (!webview2.ok) return webview2
  const power = readEnum(o.value, 'power_source', p, POWER_SOURCES)
  if (!power.ok) return power
  return {
    ok: true,
    value: {
      os_name: osName.value,
      os_build: osBuild.value,
      cpu_name: cpuName.value,
      cpu_physical_cores: cores.value,
      cpu_logical_threads: threads.value,
      cpu_has_avx2: avx2.value,
      ram_total_mb: ram.value,
      ram_stick_count: sticks,
      ram_channel_mode: channel.value,
      disk_free_mb: disk.value,
      webview2_version: webview2.value,
      power_source: power.value,
    },
  }
}

export function createCheckMachineUiAdapters(resources: { http: HttpClient }, cfg: CheckMachineUiConfigs) {
  return {
    async getHardware(): Promise<CallResult<HardwareReport>> {
      const ep = cfg.endpoints.getHardware
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse('check_machine_ui', 'get_hardware', ep.labels, t, readHardwareReport)
    },

    async getProfile(): Promise<CallResult<MachineProfile>> {
      const ep = cfg.endpoints.getProfile
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse('check_machine_ui', 'get_profile', ep.labels, t, readMachineProfile)
    },

    async runAssessment(input: AssessmentRequest): Promise<CallResult<MachineProfile>> {
      const ep = cfg.endpoints.runAssessment
      // Exactly the contract's field, nothing else.
      const body = { force_recalibration: input.force_recalibration }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse('check_machine_ui', 'run_assessment', ep.labels, t, readMachineProfile)
    },

    async setTier(input: TierChoice): Promise<CallResult<MachineProfile>> {
      const ep = cfg.endpoints.setTier
      // Exactly the contract's field, nothing else.
      const body = { tier: input.tier }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse('check_machine_ui', 'set_tier', ep.labels, t, readMachineProfile)
    },
  }
}

export type CheckMachineUiAdapters = ReturnType<typeof createCheckMachineUiAdapters>
