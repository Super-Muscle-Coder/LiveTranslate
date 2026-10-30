import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEndpointConformance, describeEntityConformance, api, schema } from '../../../shared/tests/contract_support'
import { MANAGE_SETTINGS_UI_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  direction: 'Direction',
  user_settings: 'UserSettings',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'getSettings', workflow: 'manage_settings', endpoint: 'get_settings' },
    { key: 'saveSettings', workflow: 'manage_settings', endpoint: 'save_settings' },
  ],
  { getSettings: 'none', saveSettings: ['new_settings'] },
)

describe('the contract inputs of these endpoints', () => {
  it('PUT /settings takes new_settings, which is a whole user_settings', () => {
    expect(api.clause_b_engine.manage_settings.endpoints.save_settings.input).toEqual(['new_settings'])
  })
})

describe('values copied from shared_values', () => {
  it('the font-size range is the contract subtitle_font_scale_range, and nothing else is in the way of the steps', () => {
    expect(CFG.fontScaleRange).toEqual(schema.clause_a_common.shared_values.subtitle_font_scale_range.value)
  })
})
