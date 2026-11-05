// The interface language of a screen test: the real dictionary, in Vietnamese unless a test asks for another language. It lives here, not
// under screens/, because a screen (its tests too) may import only types from Routers (R8).
import { createTranslator } from '../logic/shared/i18n/translator'
import type { UiLanguage } from '../logic/shared/i18n/translator'

export const testInterfaceText = (language: UiLanguage = 'vi') => createTranslator(language)
