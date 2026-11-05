import { useCallback, useEffect, useRef, useState } from 'react'
import type { ListenView, SessionView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import { useLogic } from '../../logic_context'
import { isSpace, listenKeyAction } from './listen_keys'

// Screen hook of the language buttons: calls Routers, holds the last refusal, passes it on. The keys work only while a session
// with more than one language runs; the logic tier decides what a press means (a language that is not ready is left alone).
export function useListen(session: SessionView | null) {
  const { chooseSession } = useLogic()
  const alive = useRef(true)
  const [refusal, setRefusal] = useState<ViewResult<ListenView> | null>(null)
  const several = session !== null && session.running && session.listenOptions.length >= 2

  const show = useCallback((result: ViewResult<ListenView>) => {
    if (alive.current) setRefusal(result.kind === 'ok' ? null : result)
  }, [])

  const pressLane = useCallback((laneId: number) => void chooseSession.pressLane(laneId).then(show), [chooseSession, show])

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  // The refusal belongs to the session that gave it.
  useEffect(() => {
    if (!several) setRefusal(null)
  }, [several])

  const onKeyDown = useCallback(
    (event: KeyboardEvent): void => {
      const action = listenKeyAction(event, event.target)
      if (action === null) return
      event.preventDefault() // Space must not also click the focused button, nor scroll the page
      void (action.kind === 'next' ? chooseSession.pressNext() : chooseSession.pressPosition(action.position)).then(show)
    },
    [chooseSession, show],
  )
  // The click of a button is made when Space is released: stop that one too, when the press was ours.
  const onKeyUp = useCallback((event: KeyboardEvent): void => {
    if (isSpace(event) && listenKeyAction({ key: event.key, ctrlKey: event.ctrlKey, altKey: event.altKey, metaKey: event.metaKey, repeat: false, defaultPrevented: false }, event.target) !== null) {
      event.preventDefault()
    }
  }, [])

  return { refusal, pressLane, keysActive: several, onKeyDown, onKeyUp }
}
