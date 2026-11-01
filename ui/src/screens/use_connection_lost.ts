import { useCallback, useEffect, useRef, useState } from 'react'
import type { ConnectionView } from '../logic/workflows/connect_engine/routers'
import { useLogic } from './logic_context'

// Screen hook of the lost-connection dialog (U-006b R5). The dialog is wanted when the connection is not open AND one of:
//  - it had been open before (it was lost),
//  - the connection gave up for good (severity 'problem'),
//  - it has not opened for `graceMs` since the window started (a normal start takes a few hundred ms, so it never flashes).
// It goes by itself when the connection opens again.
export function useConnectionLost(graceMs: number) {
  const { connectEngine } = useLogic()
  const alive = useRef(true)
  const [view, setView] = useState<ConnectionView | null>(null)
  const [wasOpen, setWasOpen] = useState(false)
  const [graceOver, setGraceOver] = useState(false)
  const [retrying, setRetrying] = useState(false)

  useEffect(() => {
    alive.current = true
    const unsubscribe = connectEngine.subscribeState((next) => {
      setView(next)
      if (next.phase === 'open') setWasOpen(true)
    })
    return () => {
      alive.current = false
      unsubscribe()
    }
  }, [connectEngine])

  useEffect(() => {
    const timer = setTimeout(() => setGraceOver(true), graceMs)
    return () => clearTimeout(timer)
  }, [graceMs])

  const retry = useCallback(async () => {
    setRetrying(true)
    await connectEngine.retryNow()
    if (alive.current) setRetrying(false)
  }, [connectEngine])

  const lost = view !== null && view.phase !== 'open' && (wasOpen || graceOver || view.severity === 'problem')
  // a connection that gave up for good is no longer "reconnecting": no turning mark then
  const trying = view !== null && view.severity !== 'problem'
  return { lost, trying, retrying, retry }
}
