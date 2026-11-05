import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { SessionView } from '../../../logic/workflows/choose_session/routers'
import type { SettingsView } from '../../../logic/workflows/manage_settings_ui/routers'
import type { ViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { useText } from '../../i18n'
import { useLogic } from '../../logic_context'

// Screen hook of the language the subtitles are read in (plan U-007b D5). The logic tier says which languages the running session
// offers and which one is read (the saved one, else the interface language, else the first); this hook gives the board the language
// while a session runs and saves the person's choice through the settings. A one-way session offers none: it is read as it comes.
export function useReadLanguage(session: SessionView | null, settings: ViewResult<SettingsView> | null) {
  const { chooseSession, showSubtitles, manageSettings } = useLogic()
  const { language } = useText()
  const alive = useRef(true)
  const [refusal, setRefusal] = useState<Awaited<ReturnType<typeof manageSettings.setReadLanguage>> | null>(null)
  const saved = settings !== null && settings.kind === 'ok' ? settings.view.readLanguage : null
  const running = session !== null && session.running
  const view = useMemo(() => (session === null || !session.running ? null : chooseSession.readLanguageView(saved, language)), [chooseSession, session, saved, language])
  const selected = view === null ? null : view.selected

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  // While a session runs the board follows it; when it ends the board keeps the language it had.
  useEffect(() => {
    if (running) showSubtitles.setReadLanguage(selected)
  }, [running, selected, showSubtitles])

  const choose = useCallback(
    (code: string) => {
      void manageSettings.setReadLanguage(code).then((result) => {
        if (alive.current) setRefusal(result.kind === 'ok' ? null : result)
      })
    },
    [manageSettings],
  )

  return { view, choose, refusal }
}
