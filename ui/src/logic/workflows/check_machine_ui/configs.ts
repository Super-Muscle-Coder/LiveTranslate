// Configs of `check_machine_ui`: static data only. Main imports the values (R14).
import type { TextKey } from '../../shared/i18n/translator'
export const CHECK_MACHINE_UI_CONFIGS = {
  endpoints: {
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.assess_machine.endpoints.get_profile
    getProfile: {
      method: 'GET',
      path: '/machine/profile',
      // [UI-ONLY] plan U-002 Q5: one timeout per endpoint
      timeoutMs: 10000,
      labels: { '200': 'ok', '404': 'ERR_NOT_FOUND', '401': 'ERR_UNAUTHORIZED', '500': 'ERR_INTERNAL' } as Record<string, string>,
    },
    // [CONTRACT] api_contract.yaml v2.3.0 clause_b_engine.assess_machine.endpoints.run_assessment
    runAssessment: {
      method: 'POST',
      path: '/machine/assess',
      // [UI-ONLY] a first calibration runs the measurement clips in real time (the engine takes about 80 s); plan U-002 Q4
      timeoutMs: 180000,
      labels: {
        '200': 'ok',
        '400': 'ERR_VALIDATION',
        '404': 'ERR_PACK_MISSING',
        '409': 'ERR_CONFLICT',
        '422': 'ERR_PACK_INVALID',
        '401': 'ERR_UNAUTHORIZED',
        '500': 'ERR_INTERNAL',
      } as Record<string, string>,
    },
  },
  // [UI-ONLY] engine/README_dev.md "assess_machine": the normal start-up call applies a saved profile without measuring
  assessRequest: { force_recalibration: false },

  // [UI-ONLY] one sentence for each error code declared by the endpoints above. Only what is more specific than the common table.
  // U-006e Viec 2.3: a missing or unusable file of the application (the measurement clips, the packs) is one sentence that tells the
  // way out; the engine's own words stay in "Chi tiet ky thuat".
  errorMessages: {
    ERR_NOT_FOUND: 'machine.error.not_found',
    ERR_PACK_MISSING: 'machine.error.pack_missing',
    ERR_PACK_INVALID: 'machine.error.pack_missing',
    ERR_CONFLICT: 'machine.error.conflict',
  } as Record<string, TextKey>,
} as const

export type CheckMachineUiConfigs = typeof CHECK_MACHINE_UI_CONFIGS
