import { useEffect, useState } from 'react'
import type { ConnectionView } from '../../../logic/workflows/connect_engine/routers'
import { useLogic } from '../../logic_context'

// The layout shows the connection state in its header, so it has a hook of its own: subscribe, hold, pass.
export function useMainLayout() {
  const { connectEngine } = useLogic()
  const [connection, setConnection] = useState<ConnectionView | null>(null)
  useEffect(() => connectEngine.subscribeState(setConnection), [connectEngine])
  return { connection }
}
