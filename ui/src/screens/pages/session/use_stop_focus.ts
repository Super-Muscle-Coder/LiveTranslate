import { useEffect, useRef } from 'react'

// Screen hook of the Start / Stop button: the moment a session runs the focus is on it (as Stop), whatever else moves; it never waits for
// the motion of the block. The button is the same element before and after, so a keyboard user who pressed Start is still on it.
export function useStopFocus(running: boolean) {
  const stopRef = useRef<HTMLButtonElement>(null)
  const wasRunning = useRef(running)

  useEffect(() => {
    if (running && !wasRunning.current) stopRef.current?.focus()
    wasRunning.current = running
  }, [running])

  return stopRef
}
