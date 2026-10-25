import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEndpointConformance, describeEntityConformance, fromSchema } from '../../../shared/tests/contract_support'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  direction: 'Direction',
  tier_name: 'TierName',
  pack_kind: 'PackKind',
  engine_type: 'EngineType',
  audio_device: 'AudioDevice',
  probe_request: 'ProbeRequest',
  mic_probe_result: 'MicProbeResult',
  installed_pack: 'InstalledPack',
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
    { key: 'listPacks', workflow: 'manage_packs', endpoint: 'list_installed_http' },
    { key: 'getSessionState', workflow: 'translate_live', endpoint: 'get_session_state' },
    { key: 'startSession', workflow: 'translate_live', endpoint: 'start_session' },
    { key: 'stopSession', workflow: 'translate_live', endpoint: 'stop_session' },
  ],
  {
    listDevices: 'none',
    probeDevice: ['probe_request'],
    listPacks: 'none',
    getSessionState: 'none',
    startSession: ['session_request'],
    stopSession: ['session_ref'],
  },
)

describe('values Configs copy from the contract', () => {
  it('the notice codes with an effect are exactly the contract list', () => {
    const typed = fromSchema('notice_code')
    const codes = typed.shape.kind === 'literals' ? typed.shape.values : []
    expect(Object.keys(CFG.noticeEffects).sort()).toEqual([...codes].sort())
  })

  it('the patterns accept contract examples and reject near misses', () => {
    expect(new RegExp(CFG.sessionIdPattern).test('s20261025T090000-a1b2')).toBe(true)
    expect(new RegExp(CFG.sessionIdPattern).test('s20261025T090000-A1B2')).toBe(false)
    expect(new RegExp(CFG.languageCodePattern).test('vi')).toBe(true)
    expect(new RegExp(CFG.languageCodePattern).test('vie')).toBe(false)
  })
})
