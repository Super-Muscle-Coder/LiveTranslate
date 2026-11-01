import { useEffect, useRef, useState } from 'react'

// True for `holdMs` after `count` last changed (the newest source text arrived) while `enabled`. It changes state only at those
// two edges, never per frame. The first board seen (count goes from null to a number) is the starting point, not a change.
export function useSpeechActivity(count: number | null, enabled: boolean, holdMs: number): boolean {
  const [active, setActive] = useState(false)
  const last = useRef<number | null>(count)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => {
    if (count === last.current) return
    const baseline = last.current === null
    last.current = count
    if (baseline) return // the first board seen is the starting point, whatever it already counts
    if (!enabled) return
    setActive(true)
    if (timer.current !== null) clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      timer.current = null
      setActive(false)
    }, holdMs)
  }, [count, enabled, holdMs])
  useEffect(
    () => () => {
      if (timer.current !== null) clearTimeout(timer.current)
    },
    [],
  )
  return enabled && active
}
