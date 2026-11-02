import { useCallback, useEffect, useRef, useState } from 'react'
import type { ConnectionView } from '../../../logic/workflows/connect_engine/routers'
import type { SettingsView } from '../../../logic/workflows/manage_settings_ui/routers'
import type { OpenWindowView, SubtitleBoardView, ViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { useLogic } from '../../logic_context'

// Screen hook of the subtitle screens: calls Routers, holds what they return, passes it on.
// Timing is its job: board updates are applied at most once per animation frame, and a frame is acknowledged only after
// the browser has painted it (two animation frames after React committed it): ui_rendered means "painted".
export function useSubtitleView() {
  const { showSubtitles, connectEngine, manageSettings, chooseSession } = useLogic()
  const [board, setBoard] = useState<SubtitleBoardView | null>(null)
  const [connection, setConnection] = useState<ConnectionView | null>(null)
  const [settings, setSettings] = useState<ViewResult<SettingsView> | null>(null)
  // the running session writes recognised text to the log (measurement mode): the status bar says so
  const [recordsText, setRecordsText] = useState(false)
  const [windowResult, setWindowResult] = useState<ViewResult<OpenWindowView> | null>(null)
  const alive = useRef(true)
  const pending = useRef<SubtitleBoardView | null>(null)
  const scheduled = useRef<number | null>(null)
  const lastAcked = useRef(0)

  // Boards arrive as often as frames do; keep only the newest and apply it on the next animation frame.
  useEffect(() => {
    alive.current = true
    const unsubscribe = showSubtitles.subscribe((next) => {
      pending.current = next
      if (scheduled.current !== null) return
      scheduled.current = requestAnimationFrame(() => {
        scheduled.current = null
        if (pending.current !== null) setBoard(pending.current)
      })
    })
    return () => {
      alive.current = false
      unsubscribe()
      if (scheduled.current !== null) cancelAnimationFrame(scheduled.current)
      scheduled.current = null
    }
  }, [showSubtitles])

  // After this board was committed: wait for two animation frames (it is then on screen), then report it.
  useEffect(() => {
    const target = board?.paintTarget ?? null
    if (target === null || target.seq <= lastAcked.current) return
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        if (!alive.current || target.seq <= lastAcked.current) return
        lastAcked.current = target.seq
        showSubtitles.acknowledgeRendered({ seq: target.seq, sessionId: target.sessionId })
      })
    })
  }, [board, showSubtitles])

  useEffect(() => connectEngine.subscribeState(setConnection), [connectEngine])

  useEffect(() => {
    void manageSettings.load().then((result) => {
      if (alive.current) setSettings(result)
    })
    // A change made on the settings page (same tab) or found when the tab was shown again applies at once.
    return manageSettings.subscribe((view) => {
      if (!alive.current) return
      setSettings({ kind: 'ok', view })
      // the logic tier also calls this when the tab is shown again: what was said about the window then may no longer be true
      setWindowResult(null)
    })
  }, [manageSettings])

  useEffect(() => chooseSession.subscribeSession((view) => setRecordsText(view.recordsText)), [chooseSession])

  // A page opened (or a connection restored) while a session already runs learns from the engine whether it records text.
  const connectionOpen = connection?.phase === 'open'
  useEffect(() => {
    if (connectionOpen) void chooseSession.readSession()
  }, [chooseSession, connectionOpen])

  // "Blocked" is a fact about the last attempt only (plan U-006d Việc 3): the next attempt replaces it (an opened window says
  // nothing), it ends when this tab is shown again (see the settings subscription above: a window blocked by the browser can
  // be allowed from the address bar and then opens, so the sentence would be stale), and leaving the page drops it with the hook.
  const openWindow = useCallback(() => {
    setWindowResult(null)
    setWindowResult(showSubtitles.openSubtitlesOnlyWindow())
  }, [showSubtitles])

  const clear = useCallback(() => {
    showSubtitles.clear()
  }, [showSubtitles])

  const reloadSettings = useCallback(async () => {
    const result = await manageSettings.load()
    if (alive.current) setSettings(result)
  }, [manageSettings])

  return { board, connection, settings, recordsText, windowResult, openWindow, clear, reloadSettings }
}
