import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { SelectionDraft, SettingsView } from './entities'
import type { ManageSettingsUiServices } from './services'

export function createManageSettingsUiRouters(services: ManageSettingsUiServices, languagePattern: RegExp) {
  return {
    load(): Promise<ViewResult<SettingsView>> {
      return services.load()
    },

    // Remembers the micro and the direction the user picked.
    saveSelection(draft: SelectionDraft): Promise<ViewResult<SettingsView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (draft.sourceLang === '') errors.sourceLang = 'required'
      else if (!languagePattern.test(draft.sourceLang)) errors.sourceLang = 'violates_type_constraint'
      if (draft.targetLang === '') errors.targetLang = 'required'
      else if (!languagePattern.test(draft.targetLang)) errors.targetLang = 'violates_type_constraint'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.saveSelection({
        sourceLang: draft.sourceLang,
        targetLang: draft.targetLang,
        deviceName: draft.deviceName,
        hostApi: draft.hostApi,
      })
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ManageSettingsUiRouters = ReturnType<typeof createManageSettingsUiRouters>
export type { ViewResult } from '../../shared/results'
export type { SelectionDraft, SelectionView, SettingsView } from './entities'
