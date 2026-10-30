import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEndpointConformance, describeEntityConformance, schema } from '../../../shared/tests/contract_support'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  export_request: 'ExportRequest',
  diagnostic_bundle: 'DiagnosticBundle',
  bundle_ref: 'BundleRef',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'exportBundle', workflow: 'export_diagnostics', endpoint: 'export_bundle' },
    { key: 'downloadBundle', workflow: 'export_diagnostics', endpoint: 'download_bundle' },
  ],
  { exportBundle: ['export_request'], downloadBundle: ['bundle_ref'] },
)

describe('values copied from the contract', () => {
  it('the request Configs send is a whole export_request', () => {
    expect(Object.keys(CFG.exportRequest)).toEqual(['target_path'])
    expect(schema.clause_a_common.types.export_request).toContain('target_path: string|null')
  })
})
