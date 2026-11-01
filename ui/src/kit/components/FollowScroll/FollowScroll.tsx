import { useCallback, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './FollowScroll.module.css'

// How close to the end (in pixels) still counts as "at the end".
const AT_END_PX = 24
// A scroll event this soon after the component itself scrolled, and not moving away from the end, belongs to that scroll,
// not to the user. (New text can arrive many times a second, so the mark is renewed all the time: it must not hide the user
// scrolling UP, which our own scrolling never does.)
const OWN_SCROLL_MARK_MS = 900

export type FollowScrollProps = {
  // accessible name of the scrolling region (it takes the focus so the keyboard can scroll it)
  label: string
  // text of the button that jumps to the newest content
  jumpLabel: string
  // how many items the content holds, and a key that changes whenever the newest item changes (new text in it)
  itemCount: number
  changeKey: string
  // how long the user may stay still, scrolled up, before the view goes back to the newest item
  resumeAfterMs: number
  children: ReactNode
}

function prefersReducedMotion(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Keeps the end of its content in view. While the user has scrolled up it lets go: nothing moves, a button offers the way
// back (when something new arrived), and after `resumeAfterMs` without scrolling it returns to the end by itself. It decides
// only from the scroll position and from a short mark on its own scrolls; it never guesses from mouse or touch events.
export function FollowScroll({ label, jumpLabel, itemCount, changeKey, resumeAfterMs, children }: FollowScrollProps) {
  const scroller = useRef<HTMLDivElement | null>(null)
  const ownScrollUntil = useRef(0)
  const lastTop = useRef(0)
  const resumeTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const pausedRef = useRef(false)
  const lastCount = useRef(itemCount)
  const [paused, setPausedState] = useState(false)
  const [unseen, setUnseen] = useState(0)

  const setPaused = useCallback((next: boolean) => {
    pausedRef.current = next
    setPausedState(next)
  }, [])

  const clearResume = useCallback(() => {
    if (resumeTimer.current !== null) clearTimeout(resumeTimer.current)
    resumeTimer.current = null
  }, [])

  const toEnd = useCallback(() => {
    const el = scroller.current
    if (el === null) return
    ownScrollUntil.current = Date.now() + OWN_SCROLL_MARK_MS
    if (typeof el.scrollTo === 'function') el.scrollTo({ top: el.scrollHeight, behavior: prefersReducedMotion() ? 'auto' : 'smooth' })
    else el.scrollTop = el.scrollHeight
  }, [])

  const release = useCallback(
    (scroll: boolean) => {
      clearResume()
      setPaused(false)
      setUnseen(0)
      if (scroll) toEnd()
    },
    [clearResume, setPaused, toEnd],
  )

  // New content: follow it, or count it while the user is looking at older lines.
  useEffect(() => {
    const added = itemCount - lastCount.current
    lastCount.current = itemCount
    if (pausedRef.current) {
      if (added > 0) setUnseen((count) => count + added)
      return
    }
    toEnd()
  }, [itemCount, changeKey, toEnd])

  useEffect(() => clearResume, [clearResume])

  const onScroll = () => {
    const el = scroller.current
    if (el === null) return
    const movedUp = el.scrollTop < lastTop.current
    lastTop.current = el.scrollTop
    if (Date.now() < ownScrollUntil.current && !movedUp) return
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight
    if (distance <= AT_END_PX) {
      if (pausedRef.current) release(false)
      return
    }
    if (!pausedRef.current) {
      setPaused(true)
      setUnseen(0)
    }
    clearResume()
    resumeTimer.current = setTimeout(() => release(true), resumeAfterMs)
  }

  return (
    <div className={styles.frame}>
      <div ref={scroller} className={styles.scroller} role="group" aria-label={label} tabIndex={0} onScroll={onScroll}>
        {children}
      </div>
      {paused && unseen > 0 ? (
        <button type="button" className={styles.jump} aria-label={`${jumpLabel} (${unseen})`} onClick={() => release(true)}>
          <Icon name="arrow-down" size="sm" />
          {jumpLabel}
        </button>
      ) : null}
    </div>
  )
}
