import { useSyncExternalStore } from 'react'
import type { InterfaceText, TextKey, UiLanguage } from '../logic/workflows/manage_settings_ui/routers'
import { useLogic } from './logic_context'

export type Translate = (key: TextKey, params?: Record<string, string | number>) => string

// The sentences of the screens, in the interface language. A change of language re-renders every screen that calls this hook.
export function useText(): { t: Translate; language: UiLanguage; languageName: InterfaceText['languageName'] } {
  const { interfaceText } = useLogic()
  const language = useSyncExternalStore(
    (listener) => interfaceText.subscribe(listener),
    () => interfaceText.language(),
  )
  return { t: (key, params) => interfaceText.t(key, params), language, languageName: (code) => interfaceText.languageName(code) }
}
