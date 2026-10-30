import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { DeviceDraft, DeviceListView, DirectionListView, ProbeView, SessionView, SetupView, StartDraft, StopView } from './entities'
import type { ChooseSessionServices } from './services'

export function createChooseSessionRouters(services: ChooseSessionServices, directionIdPattern: RegExp) {
  return {
    // Reads micros, installed packs, the running session and the saved choice; gives the whole set-up view.
    prepare(): Promise<ViewResult<SetupView>> {
      return services.prepare()
    },

    // Reads only the running session (used by the screens that never list micros, like the subtitles-only window).
    readSession(): Promise<ViewResult<SessionView>> {
      return services.readSession()
    },

    // `selectedDeviceId` is the micro now selected; the answer says which stays selected.
    refreshDevices(selectedDeviceId: string): Promise<ViewResult<DeviceListView>> {
      return services.refreshDevices(selectedDeviceId)
    },

    probe(draft: DeviceDraft): Promise<ViewResult<ProbeView>> {
      return services.probe(draft)
    },

    start(draft: StartDraft): Promise<ViewResult<SessionView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (draft.directionId === '') errors.directionId = 'required'
      else if (!directionIdPattern.test(draft.directionId)) errors.directionId = 'violates_type_constraint'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.start(draft)
    },

    stop(): Promise<ViewResult<StopView>> {
      return services.stop()
    },

    // The listener hears the direction list again whenever the set of installed packs changed. Returns the unsubscribe function.
    subscribeDirections(listener: (view: DirectionListView) => void): () => void {
      return services.subscribeDirections(listener)
    },

    // The listener is called at once with the current view, then on every change. Returns the unsubscribe function.
    subscribeSession(listener: (view: SessionView) => void): () => void {
      return services.subscribeSession(listener)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ChooseSessionRouters = ReturnType<typeof createChooseSessionRouters>
export type { GuideContent, ViewResult } from '../../shared/results'
export type {
  DeviceDraft,
  DeviceListView,
  DeviceOptionView,
  DirectionListView,
  DirectionOptionView,
  ProbeSeverity,
  ProbeView,
  SessionView,
  SetupView,
  StartDraft,
  StopView,
} from './entities'
