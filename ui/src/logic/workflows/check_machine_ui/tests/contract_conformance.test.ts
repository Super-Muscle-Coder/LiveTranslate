import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEndpointConformance, describeEntityConformance, schema } from '../../../shared/tests/contract_support'
import { CHECK_MACHINE_UI_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  tier_name: 'TierName',
  advice_code: 'AdviceCode',
  session_tuning: 'SessionTuning',
  machine_profile: 'MachineProfile',
  assessment_request: 'AssessmentRequest',
  hardware_report: 'HardwareReport',
  tier_choice: 'TierChoice',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'getProfile', workflow: 'assess_machine', endpoint: 'get_profile' },
    { key: 'runAssessment', workflow: 'assess_machine', endpoint: 'run_assessment' },
    { key: 'setTier', workflow: 'assess_machine', endpoint: 'set_tier' },
    { key: 'getHardware', workflow: 'inspect_hardware', endpoint: 'get_report_http' },
  ],
  { getProfile: 'none', runAssessment: ['assessment_request'], setTier: ['tier_choice'], getHardware: 'none' },
)

describe('start-up request', () => {
  it('the request Configs send is a whole assessment_request', () => {
    expect(Object.keys(CFG.assessRequest)).toEqual(['force_recalibration'])
    expect(schema.clause_a_common.types.assessment_request).toContain('force_recalibration: boolean')
  })
})
