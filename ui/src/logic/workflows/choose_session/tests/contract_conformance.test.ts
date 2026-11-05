import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEndpointConformance, describeEntityConformance, fromSchema, schema } from '../../../shared/tests/contract_support'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  direction: 'Direction',
  tier_name: 'TierName',
  pack_kind: 'PackKind',
  engine_type: 'EngineType',
  audio_device: 'AudioDevice',
  probe_request: 'ProbeRequest',
  mic_probe_result: 'MicProbeResult',
  language_support: 'LanguageSupport',
  lane_request: 'LaneRequest',
  lane_info: 'LaneInfo',
  lane_switch_request: 'LaneSwitchRequest',
  lane_switch_result: 'LaneSwitchResult',
  audio_source: 'AudioSource',
  session_request: 'SessionRequest',
  session_started: 'SessionStarted',
  session_state: 'SessionState',
  session_ref: 'SessionRef',
  session_summary: 'SessionSummary',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'listDevices', workflow: 'inspect_audio_input', endpoint: 'list_devices' },
    { key: 'probeDevice', workflow: 'inspect_audio_input', endpoint: 'probe_device' },
    { key: 'getLanguageSupport', workflow: 'manage_packs', endpoint: 'get_language_support' },
    { key: 'getSessionState', workflow: 'translate_live', endpoint: 'get_session_state' },
    { key: 'startSession', workflow: 'translate_live', endpoint: 'start_session' },
    { key: 'stopSession', workflow: 'translate_live', endpoint: 'stop_session' },
    { key: 'setActiveLane', workflow: 'translate_live', endpoint: 'set_active_lane' },
  ],
  {
    listDevices: 'none',
    probeDevice: ['probe_request'],
    getLanguageSupport: 'none',
    getSessionState: 'none',
    startSession: ['session_request'],
    stopSession: ['session_ref'],
    setActiveLane: ['lane_switch_request'],
  },
)

describe('values Configs copy from the contract', () => {
  it('the notice codes with an effect are exactly the contract list', () => {
    const typed = fromSchema('notice_code')
    const codes = typed.shape.kind === 'literals' ? typed.shape.values : []
    expect(Object.keys(CFG.noticeEffects).sort()).toEqual([...codes].sort())
  })

  it('maxLanes is the contract max_lanes (bite: a different number must turn this red)', () => {
    expect(CFG.maxLanes).toBe(schema.clause_a_common.shared_values.max_lanes.value)
  })

  it('the patterns accept contract examples and reject near misses', () => {
    expect(new RegExp(CFG.sessionIdPattern).test('s20261025T090000-a1b2')).toBe(true)
    expect(new RegExp(CFG.sessionIdPattern).test('s20261025T090000-A1B2')).toBe(false)
    expect(new RegExp(CFG.languageCodePattern).test('vi')).toBe(true)
    expect(new RegExp(CFG.languageCodePattern).test('vie')).toBe(false)
  })
})
