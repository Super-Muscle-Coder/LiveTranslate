import { useCallback, useEffect, useState } from 'react'
import type { ConnectionView, ViewResult } from '../../../logic/workflows/connect_engine/routers'
import { useLogic } from '../../logic_context'

// Screen hook: calls Routers, holds the last results, passes them on. It decides when to call, nothing else.
export function useConnectionStatus() {
  const { connectEngine } = useLogic()
  const [view, setView] = useState<ConnectionView | null>(null)
  const [lastResult, setLastResult] = useState<ViewResult<ConnectionView> | null>(null)
  const [busy, setBusy] = useState(false)

  const connect = useCallback(async () => {
    setBusy(true)
    const result = await connectEngine.connect()
    setLastResult(result)
    setBusy(false)
  }, [connectEngine])

  const disconnect = useCallback(() => {
    setLastResult(connectEngine.disconnect())
  }, [connectEngine])

  useEffect(() => {
    const unsubscribe = connectEngine.subscribeState(setView)
    void connect()
    return () => {
      unsubscribe()
      connectEngine.disconnect()
    }
  }, [connectEngine, connect])

  return { view, lastResult, busy, connect, disconnect }
}
