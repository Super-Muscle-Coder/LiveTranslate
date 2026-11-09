// ===WCA-CHECKPOINT-START===
// workflow: session (screen hook)
// clause: external
// component: screens
// last_updated_by: coding-agent@2026-11-08#U008
// last_updated_at: 2026-11-08T09:00:00+07:00
//
// EXPERIENCES:
//   - id: session-use_board_mode-EXP-U008
//     content: >
//       U-008 (replaces use_read_language). While a session runs, the board is told the languages of the session in lane order
//       (sessionLanguages) when it has two or more listening options, else an empty list: a conversation draws cards, a one-way session
//       the plain lines of v1. Nothing is sent while no session runs, so the text of an ended conversation keeps its cards.
//   - id: session-use_board_mode-EXP-U010
//     content: >
//       U-010: with no session running, once the settings are read (ok or not) and the board holds a line, restoreConversation is called with the
//       saved session_mode (null when the settings failed) and conversation_languages, so a reloaded page draws an ended conversation as cards.
//
// UNSOLVED_PROBLEMS: []
// EVIDENCE: []
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { useEffect } from 'react'
import type { SessionView } from '../../../logic/workflows/choose_session/routers'
import type { SettingsView } from '../../../logic/workflows/manage_settings_ui/routers'
import type { ViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { useLogic } from '../../logic_context'

// Screen hook of the shape of the board: tells it whether the running session is a conversation (U-008); with no session running
// (the page was loaded again) it hands the board the saved choice of the set-up page to decide from (U-010). `settings` null = not read yet.
export function useBoardMode(session: SessionView | null, settings: ViewResult<SettingsView> | null, lineCount: number) {
  const { showSubtitles } = useLogic()
  const running = session !== null && session.running
  const conversation = running && session.listenOptions.length >= 2
  // the languages as one string, so a new array with the same languages does not run the effect again
  const languages = conversation ? session.sessionLanguages.join(',') : ''
  useEffect(() => {
    if (!running) return
    showSubtitles.setConversation(languages === '' ? [] : languages.split(','))
  }, [running, languages, showSubtitles])

  const settingsRead = settings !== null
  const saved = settings !== null && settings.kind === 'ok' ? settings.view.selection : null
  const savedMode = saved === null ? null : saved.sessionMode
  const savedLanguages = saved === null ? '' : saved.conversationLanguages.join(',')
  useEffect(() => {
    if (running || !settingsRead || lineCount === 0) return
    showSubtitles.restoreConversation(savedMode, savedLanguages === '' ? [] : savedLanguages.split(','))
  }, [running, settingsRead, lineCount, savedMode, savedLanguages, showSubtitles])
}
