import { useEffect } from 'react'
import { useLogic } from './logic_context'

export type LaunchViewName = 'subtitles_only' | null

// Keeps the one connection to the engine for the whole window and, in the main window, asks for the machine profile
// once the connection is ok (plan U-002 Q4). The subtitles-only window only listens: it never assesses the machine.
export function useAppStartup(launchView: LaunchViewName) {
  const { connectEngine, checkMachine } = useLogic()
  useEffect(() => {
    let alive = true
    void connectEngine.connect().then((result) => {
      if (alive && result.kind === 'ok' && launchView === null) void checkMachine.ensureProfile()
    })
    return () => {
      alive = false
      connectEngine.disconnect()
    }
  }, [connectEngine, checkMachine, launchView])
}
