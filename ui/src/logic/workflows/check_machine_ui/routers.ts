import type { ViewResult } from '../../shared/results'
import type { MachineView } from './entities'
import type { CheckMachineUiServices } from './services'

export function createCheckMachineUiRouters(services: CheckMachineUiServices) {
  return {
    ensureProfile(): Promise<ViewResult<MachineView>> {
      return services.ensureProfile()
    },

    reassess(): Promise<ViewResult<MachineView>> {
      return services.reassess()
    },

    // The listener is called at once with the current view, then on every change. Returns the unsubscribe function.
    subscribeState(listener: (view: MachineView) => void): () => void {
      return services.subscribeState(listener)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type CheckMachineUiRouters = ReturnType<typeof createCheckMachineUiRouters>
export type { ViewResult } from '../../shared/results'
export type { MachineSeverity, MachineStatus, MachineView } from './entities'
