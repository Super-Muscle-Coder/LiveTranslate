import type { InputFormatCode, ViewResult } from '../../shared/results'
import type {
  LicenseListView,
  PackListView,
  RemoveDoneView,
  RemoveDraft,
  UploadDoneView,
  UploadDraft,
  UploadProgressView,
  VerifyView,
} from './entities'
import type { ManagePacksUiServices } from './services'

export function createManagePacksUiRouters(services: ManagePacksUiServices) {
  return {
    list(): Promise<ViewResult<PackListView>> {
      return services.list()
    },

    // The file name is the only thing checked here; whether the file is a pack is for the engine to say.
    upload(draft: UploadDraft): Promise<ViewResult<UploadDoneView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (draft.fileName.trim() === '') errors.fileName = 'required'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.upload(draft)
    },

    // Desktop mode only (the screen asks native_dialogs_ui whether the bridge is there). null view = the dialog was closed.
    importFromDialog(): Promise<ViewResult<UploadDoneView | null>> {
      return services.importFromDialog()
    },

    remove(draft: RemoveDraft): Promise<ViewResult<RemoveDoneView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (draft.packId === '') errors.packId = 'required'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.remove(draft)
    },

    verify(): Promise<ViewResult<VerifyView>> {
      return services.verify()
    },

    // Background check after the connection: once, never throws, shows its result through the list.
    autoVerify(): Promise<void> {
      return services.autoVerify()
    },

    subscribeChecks(listener: (view: PackListView) => void): () => void {
      return services.subscribeChecks(listener)
    },

    licenses(): Promise<ViewResult<LicenseListView>> {
      return services.licenses()
    },

    // The listener is called at once with the current progress, then on every change. Returns the unsubscribe function.
    subscribeUpload(listener: (view: UploadProgressView) => void): () => void {
      return services.subscribeUpload(listener)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ManagePacksUiRouters = ReturnType<typeof createManagePacksUiRouters>
export type { ViewResult } from '../../shared/results'
export type {
  LicenseListView,
  LicenseView,
  PackCheckRowView,
  PackListView,
  PackRowView,
  RemoveDoneView,
  RemoveDraft,
  UploadDoneView,
  UploadDraft,
  UploadPhase,
  UploadProgressView,
  VerifyView,
} from './entities'
