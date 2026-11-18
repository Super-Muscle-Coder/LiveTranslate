import { useEffect, useRef, useState } from 'react'

// Screen hook of the settings block of a running session. Whether the block is collapsed is NOT kept here: it follows `running`, which the
// screen reads from the engine's session state (plan U-014, rule 12: no browser storage), so a page that is loaded in the middle of a session
// is collapsed from its first paint. What this hook keeps is only the person's own opening of the collapsed block (read-only look at the
// settings of the running session) and the focus: after Start the focus goes to Stop.
export function useConfigPeek(running: boolean) {
  const [open, setOpen] = useState(false)
  const stopRef = useRef<HTMLButtonElement>(null)
  const wasRunning = useRef(running)

  useEffect(() => {
    // a session that begins or ends starts from the plain state: collapsed while it runs, open when it ended
    setOpen(false)
    if (running && !wasRunning.current) stopRef.current?.focus()
    wasRunning.current = running
  }, [running])

  return { open, toggle: () => setOpen((value) => !value), stopRef }
}
