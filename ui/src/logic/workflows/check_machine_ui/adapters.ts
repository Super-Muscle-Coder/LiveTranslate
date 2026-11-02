import type { HttpClient } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readInteger,
  readList,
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
  MachineProfile,
  SessionTuning,
  TierName,
} from './entities'

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const SOURCES = ['calibration', 'manual'] as const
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

export function createCheckMachineUiAdapters(resources: { http: HttpClient }, cfg: CheckMachineUiConfigs) {
  return {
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
  }
}

export type CheckMachineUiAdapters = ReturnType<typeof createCheckMachineUiAdapters>
