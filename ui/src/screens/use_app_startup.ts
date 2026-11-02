import { useEffect } from 'react'
import { useLogic } from './logic_context'

// Keeps the one connection to the engine for the whole window and asks for the machine profile once the connection is ok
// (plan U-002 Q4). The check is silent (plan U-006e Q2): nothing about it is shown; the page of the session only learns whether
// it is ready.
export function useAppStartup() {
  const { connectEngine, checkMachine } = useLogic()
  useEffect(() => {
    let alive = true
    void connectEngine.connect().then((result) => {
      if (alive && result.kind === 'ok') void checkMachine.ensureProfile()
    })
    return () => {
      alive = false
      connectEngine.disconnect()
    }
  }, [connectEngine, checkMachine])
}
