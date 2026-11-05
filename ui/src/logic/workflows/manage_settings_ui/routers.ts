import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { FontScaleAction, SelectionDraft, SettingsView } from './entities'
import type { ManageSettingsUiServices } from './services'

const FONT_SCALE_ACTIONS: readonly FontScaleAction[] = ['smaller', 'larger', 'default']

export function createManageSettingsUiRouters(services: ManageSettingsUiServices, languagePattern: RegExp, uiLanguages: readonly string[]) {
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
      if (draft.sessionMode !== 'one_way' && draft.sessionMode !== 'conversation') errors.sessionMode = 'not_in_list'
      if (draft.conversationLanguages.some((code) => !languagePattern.test(code))) errors.conversationLanguages = 'violates_type_constraint'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.saveSelection({
        sourceLang: draft.sourceLang,
        targetLang: draft.targetLang,
        sessionMode: draft.sessionMode,
        conversationLanguages: [...draft.conversationLanguages],
        deviceName: draft.deviceName,
        hostApi: draft.hostApi,
      })
    },

    // One step smaller / larger, or back to the default. The engine decides whether the new value is acceptable.
    setFontScale(action: string): Promise<ViewResult<SettingsView>> {
      const known = FONT_SCALE_ACTIONS.find((a) => a === action)
      if (known === undefined) return Promise.resolve(services.rejectInput({ action: 'not_in_list' }))
      return services.setFontScale(known)
    },

    // The slider: a percentage. The engine still decides whether the value is acceptable.
    setFontPercent(percent: number): Promise<ViewResult<SettingsView>> {
      if (!Number.isFinite(percent)) return Promise.resolve(services.rejectInput({ percent: 'not_number' }))
      return services.setFontPercent(percent)
    },

    setTheme(theme: string): Promise<ViewResult<SettingsView>> {
      if (theme !== 'light' && theme !== 'dark' && theme !== 'system') return Promise.resolve(services.rejectInput({ theme: 'not_in_list' }))
      return services.setTheme(theme)
    },

    setShowSourceLine(show: boolean): Promise<ViewResult<SettingsView>> {
      return services.setShowSourceLine(show)
    },

    // The language a conversation is read in (U-007b D5), or null for the default. Anything that is not a language code is refused.
    setReadLanguage(code: string | null): Promise<ViewResult<SettingsView>> {
      if (code !== null && !languagePattern.test(code)) return Promise.resolve(services.rejectInput({ readLanguage: 'violates_type_constraint' }))
      return services.setReadLanguage(code)
    },

    // The interface language chosen in Settings; a code the application does not have is refused.
    setUiLanguage(code: string): Promise<ViewResult<SettingsView>> {
      if (!uiLanguages.includes(code)) return Promise.resolve(services.rejectInput({ uiLanguage: 'not_in_list' }))
      return services.setUiLanguage(code)
    },

    // At start-up: take the language saved in the settings.
    applySavedLanguage(): Promise<ViewResult<SettingsView>> {
      return services.applySavedLanguage()
    },

    setMeasurementMode(on: boolean): Promise<ViewResult<SettingsView>> {
      return services.setMeasurementMode(on)
    },

    // The listener hears every settings the engine confirmed (at once with the latest, if known). Returns the unsubscribe function.
    subscribe(listener: (view: SettingsView) => void): () => void {
      return services.subscribe(listener)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ManageSettingsUiRouters = ReturnType<typeof createManageSettingsUiRouters>
export type { ViewResult } from '../../shared/results'
export type { TextKey, Translator as InterfaceText, UiLanguage } from '../../shared/i18n/translator'
export type { FontControlView, FontScaleAction, SelectionDraft, SelectionView, SettingsTimingView, SettingsView } from './entities'
