import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { MachineDetailView, MachineView, TierChoiceId } from './entities'
import type { CheckMachineUiServices } from './services'

export type TierChoiceDraft = { choiceId: string }

export function createCheckMachineUiRouters(services: CheckMachineUiServices, tierChoiceIds: readonly TierChoiceId[]) {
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

    loadDetails(): Promise<ViewResult<MachineDetailView>> {
      return services.loadDetails()
    },

    remeasure(): Promise<ViewResult<MachineDetailView>> {
      return services.remeasure()
    },

    chooseTier(draft: TierChoiceDraft): Promise<ViewResult<MachineDetailView>> {
      const errors: Record<string, InputFormatCode> = {}
      const choice = tierChoiceIds.find((id) => id === draft.choiceId)
      if (draft.choiceId === '') errors.choiceId = 'required'
      else if (choice === undefined) errors.choiceId = 'not_in_list'
      if (choice === undefined || Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.chooseTier(choice)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type CheckMachineUiRouters = ReturnType<typeof createCheckMachineUiRouters>
export type { ViewResult } from '../../shared/results'
export type {
  HardwareRowView,
  MachineDetailView,
  MachineSeverity,
  MachineStatus,
  MachineView,
  MeasurementRowView,
  ProfileDetailView,
  TierChoiceId,
} from './entities'
