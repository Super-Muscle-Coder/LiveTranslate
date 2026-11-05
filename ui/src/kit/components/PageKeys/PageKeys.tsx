import { useEffect, useRef } from 'react'

export type PageKeysProps = {
  // false: no key is listened to
  active: boolean
  // called for every key press anywhere in the page (the handler decides, from the event and its target, whether the key is its own)
  onKeyDown: (event: KeyboardEvent) => void
  // called when a key is released
  onKeyUp?: (event: KeyboardEvent) => void
}

// Listens to the keyboard of the whole page while it is mounted and active (shortcut keys). Draws nothing. It reaches the page
// through its own marker element, so no global object is named here.
export function PageKeys({ active, onKeyDown, onKeyUp }: PageKeysProps) {
  const marker = useRef<HTMLSpanElement | null>(null)
  const down = useRef(onKeyDown)
  const up = useRef(onKeyUp)
  useEffect(() => {
    down.current = onKeyDown
    up.current = onKeyUp
  })
  useEffect(() => {
    const doc = marker.current?.ownerDocument
    if (!active || doc === undefined) return undefined
    const handleDown = (event: KeyboardEvent): void => down.current(event)
    const handleUp = (event: KeyboardEvent): void => up.current?.(event)
    doc.addEventListener('keydown', handleDown)
    doc.addEventListener('keyup', handleUp)
    return () => {
      doc.removeEventListener('keydown', handleDown)
      doc.removeEventListener('keyup', handleUp)
    }
  }, [active])
  return <span ref={marker} hidden />
}
