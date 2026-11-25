import { useEffect } from 'react'
import { useLogic } from './logic_context'

// Keeps the one connection to the engine for the whole window and asks for the machine profile once the connection is ok
// (plan U-002 Q4). The check is silent (plan U-006e Q2): nothing about it is shown; the page of the session only learns whether
// it is ready. After the same connection the packs are checked once in the background (U-020).
export function useAppStartup() {
  const { connectEngine, checkMachine, managePacks } = useLogic()
  useEffect(() => {
    let alive = true
    void connectEngine.connect().then((result) => {
      if (alive && result.kind === 'ok') {
        void checkMachine.ensureProfile()
        // U-020: the packs are checked once, in the background; it blocks neither the machine check nor opening a session
        void managePacks.autoVerify()
      }
    })
    return () => {
      alive = false
      connectEngine.disconnect()
    }
  }, [connectEngine, checkMachine, managePacks])
}
