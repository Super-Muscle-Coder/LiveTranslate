import { useCallback, useEffect, useRef, useState } from 'react'
import type { FontScaleAction, SettingsView, ViewResult } from '../../../logic/workflows/manage_settings_ui/routers'
import { useLogic } from '../../logic_context'

// Screen hook of the settings page. Every control saves at once (read, change one field, write all, show what the engine
// confirmed); there is no draft to lose. The shown values are always the last ones the engine confirmed.
export function useSettings() {
  const { manageSettings } = useLogic()
  const alive = useRef(true)
  const [settings, setSettings] = useState<SettingsView | null>(null)
  const [loadResult, setLoadResult] = useState<ViewResult<SettingsView> | null>(null)
  const [changeResult, setChangeResult] = useState<ViewResult<SettingsView> | null>(null)
  const [busy, setBusy] = useState(false)
  const [askingMeasurement, setAskingMeasurement] = useState(false)

  const load = useCallback(async () => {
    const result = await manageSettings.load()
    if (alive.current) setLoadResult(result)
  }, [manageSettings])

  const run = useCallback(async (call: () => Promise<ViewResult<SettingsView>>) => {
    setBusy(true)
    const result = await call()
    if (!alive.current) return
    setChangeResult(result)
    setBusy(false)
  }, [])

  const stepFontScale = useCallback((action: FontScaleAction) => run(() => manageSettings.setFontScale(action)), [manageSettings, run])
  const setTheme = useCallback((theme: string) => run(() => manageSettings.setTheme(theme)), [manageSettings, run])
  const setShowSourceLine = useCallback((show: boolean) => run(() => manageSettings.setShowSourceLine(show)), [manageSettings, run])
  const setGlossaryEnabled = useCallback((on: boolean) => run(() => manageSettings.setGlossaryEnabled(on)), [manageSettings, run])

  // Turning measurement mode on asks first (it writes recognised text to disk); turning it off needs no question.
  const setMeasurementMode = useCallback(
    (on: boolean) => {
      if (on) {
        setAskingMeasurement(true)
        return Promise.resolve()
      }
      return run(() => manageSettings.setMeasurementMode(false))
    },
    [manageSettings, run],
  )
  const confirmMeasurement = useCallback(async () => {
    setAskingMeasurement(false)
    await run(() => manageSettings.setMeasurementMode(true))
  }, [manageSettings, run])
  const cancelMeasurement = useCallback(() => setAskingMeasurement(false), [])

  useEffect(() => {
    alive.current = true
    const unsubscribe = manageSettings.subscribe(setSettings)
    void load()
    return () => {
      alive.current = false
      unsubscribe()
    }
  }, [manageSettings, load])

  return {
    settings,
    loadResult,
    changeResult,
    busy,
    askingMeasurement,
    load,
    stepFontScale,
    setTheme,
    setShowSourceLine,
    setGlossaryEnabled,
    setMeasurementMode,
    confirmMeasurement,
    cancelMeasurement,
  }
}
