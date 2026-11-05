import { useCallback, useEffect, useRef, useState } from 'react'
import type { SettingsView, ViewResult } from '../../../logic/workflows/manage_settings_ui/routers'
import { useLogic } from '../../logic_context'

// Screen hook of the settings page. Every control saves at once (read, change one field, write all, show what the engine
// confirmed); there is no draft to lose. The shown values are always the last ones the engine confirmed, except the font-size
// slider: while it is being moved it shows the value under the thumb (previewPercent) and nothing is sent; it saves once, when
// the movement is over (R3).
export function useSettings() {
  const { manageSettings } = useLogic()
  const alive = useRef(true)
  const [settings, setSettings] = useState<SettingsView | null>(null)
  const [loadResult, setLoadResult] = useState<ViewResult<SettingsView> | null>(null)
  const [changeResult, setChangeResult] = useState<ViewResult<SettingsView> | null>(null)
  const [busy, setBusy] = useState(false)
  const [previewPercent, setPreviewPercent] = useState<number | null>(null)
  // the change result whose "saved" sentence has already been on screen long enough
  const [staleResult, setStaleResult] = useState<ViewResult<SettingsView> | null>(null)
  const sliderSaving = useRef(false)
  const sliderQueued = useRef<number | null>(null)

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

  // The slider moved: show it, send nothing.
  const previewFontPercent = useCallback((percent: number) => setPreviewPercent(percent), [])

  // The slider was let go: one save. A save that is still running is followed by the latest value asked meanwhile.
  const commitFontPercent = useCallback(
    async (percent: number) => {
      if (sliderSaving.current) {
        sliderQueued.current = percent
        return
      }
      sliderSaving.current = true
      let next: number | null = percent
      while (next !== null) {
        const asked: number = next
        sliderQueued.current = null
        await run(() => manageSettings.setFontPercent(asked))
        if (alive.current) setPreviewPercent((shown) => (shown === asked ? null : shown))
        next = sliderQueued.current
      }
      sliderSaving.current = false
    },
    [manageSettings, run],
  )

  const setTheme = useCallback((theme: string) => run(() => manageSettings.setTheme(theme)), [manageSettings, run])
  const setShowSourceLine = useCallback((show: boolean) => run(() => manageSettings.setShowSourceLine(show)), [manageSettings, run])
  // Measurement mode can only be turned OFF here (R2: when it is on, the page says so and offers the way out).
  // U-007a Q2: the interface language, saved in the engine's settings and applied at once
  const setUiLanguage = useCallback((code: string) => run(() => manageSettings.setUiLanguage(code)), [manageSettings, run])
  const stopRecordingText = useCallback(() => run(() => manageSettings.setMeasurementMode(false)), [manageSettings, run])

  // "Đã lưu cài đặt." stays on screen for the time the logic names, then goes (the region itself stays, so it is announced).
  const savedFor = changeResult !== null && changeResult.kind === 'ok' ? changeResult.view.timing.savedNoticeMs : null
  useEffect(() => {
    if (changeResult === null || savedFor === null) return
    const timer = setTimeout(() => setStaleResult(changeResult), savedFor)
    return () => clearTimeout(timer)
  }, [changeResult, savedFor])
  const savedShown = changeResult !== null && changeResult.kind === 'ok' && staleResult !== changeResult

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
    savedShown,
    busy,
    previewPercent,
    load,
    previewFontPercent,
    commitFontPercent,
    setTheme,
    setShowSourceLine,
    setUiLanguage,
    stopRecordingText,
  }
}
