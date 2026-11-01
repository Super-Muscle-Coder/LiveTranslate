import { createContext, useContext } from 'react'

// Numbers of the layer configuration (LAYER_CONFIGS) that the screens need; Main reads them and the app root provides them.
export type ScreenSettings = {
  // how long the subtitle panel waits, scrolled up and still, before it goes back to the newest line
  followResumeMs: number
}

export const ScreenSettingsContext = createContext<ScreenSettings | null>(null)

export function useScreenSettings(): ScreenSettings {
  const value = useContext(ScreenSettingsContext)
  if (value === null) throw new Error('ScreenSettingsContext is missing: the app root must provide it')
  return value
}
