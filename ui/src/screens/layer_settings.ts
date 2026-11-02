import { createContext, useContext } from 'react'

// Numbers of the layer configuration (LAYER_CONFIGS) that the screens need; Main reads them and the app root provides them.
export type ScreenSettings = {
  // how long the subtitle panel waits, scrolled up and still, before it goes back to the newest line
  followResumeMs: number
  // the bar of the session page stays lit this long (ms) after the newest source text arrived
  speechActivityHoldMs: number
  // the copy button of the subtitle panel: how long the check mark (copied) and the short refusal sentence stay (U-006e Việc 3.5)
  copyDoneMs: number
  copyFailedMs: number
  // the dialog over the page when the connection to the engine is lost (U-006b R5)
  connectionLost: {
    title: string
    message: string
    giveUpMessage: string
    retryLabel: string
    graceMs: number
  }
}

export const ScreenSettingsContext = createContext<ScreenSettings | null>(null)

export function useScreenSettings(): ScreenSettings {
  const value = useContext(ScreenSettingsContext)
  if (value === null) throw new Error('ScreenSettingsContext is missing: the app root must provide it')
  return value
}
