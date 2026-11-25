import { useLayoutEffect, useRef } from 'react'
import type { RefObject } from 'react'

// The choreography of CompactBar between its two states (plan U-015 D-H). The final state is always the CSS of the new state; what is played
// here only brings the eye there: transform and opacity of the parts, and one grid-template-rows for the folded rows. Nothing waits for it
// (the session and the microphone never do), a change in the middle of it starts again from where the parts are now, and with
// prefers-reduced-motion, or on the first draw (a page loaded in the middle of a session), nothing is played at all.
// Every duration, delay and the curve are tokens (tokens.css, group morph); none is written here.

const SLOT_NAMES = ['device', 'meter', 'end'] as const

// Animations that keep their last frame (fill both) after they end, so a part stays faded out until the block that holds it has folded.
// They are dropped when the motion is over (nothing may stay hung on a part once the block opens again).
const holds = new WeakSet<Animation>()

type Snapshot = {
  rects: Map<string, DOMRect>
  // how much of the folded rows is shown (0..1) now; null when it cannot be told
  foldShown: number | null
  // the opacity the faded parts have now
  opacity: Map<Element, number>
  // a scroll bar takes room at the side of the page now (its place is kept while the block moves)
  scrollbar: boolean
}

const all = (root: Element, selector: string): HTMLElement[] => Array.from(root.querySelectorAll<HTMLElement>(selector))

// The rows of the folded block (the children of what it holds), the parts that leave the row, in the order they are drawn.
const foldRows = (root: Element): HTMLElement[] => all(root, '[data-fold-content] > * > *')
const extras = (root: Element): HTMLElement[] => all(root, '[data-slot="extra"]')

function measure(root: HTMLElement): Snapshot {
  const rects = new Map<string, DOMRect>()
  for (const name of SLOT_NAMES) {
    const el = root.querySelector<HTMLElement>(`[data-slot="${name}"]`)
    if (el !== null) rects.set(name, el.getBoundingClientRect())
  }
  // the parts that will leave the row are drawn where they were while they fade (they are out of the flow once compact)
  extras(root).forEach((el, i) => rects.set(`extra:${i}`, el.getBoundingClientRect()))
  const fold = root.querySelector<HTMLElement>('[data-fold]')
  const inner = root.querySelector<HTMLElement>('[data-fold-content]')
  const full = inner === null ? 0 : inner.scrollHeight
  const foldShown = fold !== null && full > 0 ? Math.min(1, Math.max(0, fold.offsetHeight / full)) : null
  const opacity = new Map<Element, number>()
  for (const el of [...foldRows(root), ...extras(root)]) {
    const value = Number.parseFloat(getComputedStyle(el).opacity)
    if (Number.isFinite(value)) opacity.set(el, value)
  }
  let region: HTMLElement | null = root.parentElement
  while (region !== null && !['auto', 'scroll'].includes(getComputedStyle(region).overflowY)) region = region.parentElement
  const scrollbar = region !== null && region.offsetWidth - region.clientWidth > 1
  return { rects, foldShown, opacity, scrollbar }
}

// A time token as the browser hands it back: the build may write 280ms as .28s, so both units are read.
export function cssTimeMs(value: string): number {
  const text = value.trim()
  const n = Number.parseFloat(text)
  if (!Number.isFinite(n)) return 0
  return text.endsWith('ms') ? n : text.endsWith('s') ? n * 1000 : n
}

const reducedMotion = (): boolean => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

export function useBlockMorph(rootRef: RefObject<HTMLElement | null>, compact: boolean): void {
  const committed = useRef(compact)
  const snapshot = useRef<Snapshot | null>(null)
  const running = useRef<Animation[]>([])
  const generation = useRef(0)

  // The "before" is read while the DOM still is the before (during the render that brings the change); it includes the parts in flight.
  if (compact !== committed.current && rootRef.current !== null) snapshot.current = measure(rootRef.current)

  useLayoutEffect(() => {
    if (committed.current === compact) return
    committed.current = compact
    const root = rootRef.current
    const before = snapshot.current
    snapshot.current = null
    // a change in the middle of another: the old motion is dropped, the new one starts from the snapshot (where the parts are now)
    for (const animation of running.current) animation.cancel()
    running.current = []
    generation.current += 1
    delete root?.dataset.hold
    if (root === null || before === null || typeof root.animate !== 'function' || reducedMotion()) {
      if (root !== null) {
        delete root.dataset.animating
        delete root.dataset.gutter
        delete root.dataset.hold
      }
      return
    }
    const mine = generation.current
    root.dataset.animating = 'true'
    if (before.scrollbar) root.dataset.gutter = 'true'
    running.current = play(root, compact, before)
    void Promise.all(running.current.map((a) => (a.finished === undefined ? Promise.resolve() : a.finished.catch(() => undefined)))).then(() => {
      if (generation.current === mine) {
        for (const animation of running.current) if (holds.has(animation)) animation.cancel()
        delete root.dataset.animating
        delete root.dataset.gutter
        delete root.dataset.hold
      }
    })
  }, [compact, rootRef])

  useLayoutEffect(
    () => () => {
      for (const animation of running.current) animation.cancel()
      running.current = []
    },
    [],
  )
}

export function play(root: HTMLElement, toCompact: boolean, before: Snapshot): Animation[] {
  const style = getComputedStyle(root)
  const ms = (token: string): number => cssTimeMs(style.getPropertyValue(token))
  const easing = style.getPropertyValue('--ease-morph').trim() || 'linear'
  const lift = 'translateY(calc(var(--distance-morph-lift) * -1))'
  // they come in from the left (never from beyond the right edge)
  const shift = 'translateX(calc(var(--distance-morph-enter-shift) * -1))'
  const out: Animation[] = []
  const go = (el: Element, keyframes: Keyframe[], delay: number, duration: number, hold = false): void => {
    const animation = el.animate(keyframes, { delay, duration, easing, fill: hold ? 'both' : 'backwards' })
    if (hold) holds.add(animation)
    out.push(animation)
  }
  const fromOpacity = (el: Element, fallback: number): number => before.opacity.get(el) ?? fallback

  const slide = ms(toCompact ? '--duration-morph-slide' : '--duration-morph-open-slide')
  // Opening (Stop): the microphone grows from the width of its name to the width of the form. The width itself is animated (flex-basis, once, on
  // this one part), not scaled: the parts follow one another in the row, so none of them can pass over another while it moves. While it moves
  // the row, which ends on ONE line, is not allowed to wrap; a window too narrow for one line wraps as it always does.
  const device = root.querySelector<HTMLElement>('[data-slot="device"]')
  const cluster = device?.parentElement
  const finalDevice = device === null ? 0 : device.getBoundingClientRect().width
  if (!toCompact && device !== null && cluster !== null && cluster !== undefined && cluster.getBoundingClientRect().height < device.getBoundingClientRect().height * 1.5) {
    root.dataset.hold = 'true'
  }
  const firstDevice = before.rects.get('device')
  if (!toCompact && device !== null && firstDevice !== undefined && Math.abs(firstDevice.width - finalDevice) >= 0.5) {
    go(device, [{ flexGrow: 0, flexShrink: 0, flexBasis: `${firstDevice.width}px` }, { flexGrow: 0, flexShrink: 0, flexBasis: `${finalDevice}px` }], 0, slide)
  }
  // Closing (Start): no part changes its real width while it moves. The microphone has the width of its name at once and the parts only
  // slide (transform), so nothing can reach past the right edge of the page for a frame.
  // the parts that stay slide from where they were (measured with the widths above at their first value, so the sum is right at every moment)
  for (const name of SLOT_NAMES) {
    const el = root.querySelector<HTMLElement>(`[data-slot="${name}"]`)
    const first = before.rects.get(name)
    if (el === null || first === undefined) continue
    const last = el.getBoundingClientRect()
    const dx = first.left - last.left
    const dy = first.top - last.top
    if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) continue
    go(el, [{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], 0, slide)
  }
  // Start becomes Stop (and back) in place: the colour moves by CSS, the glyph and the word come in with a fade
  for (const el of all(root, '[data-slot="end"] button > *')) go(el, [{ opacity: 0 }, { opacity: 1 }], 0, ms('--duration-morph-fade'))

  const fold = root.querySelector<HTMLElement>('[data-fold]')
  const inner = root.querySelector<HTMLElement>('[data-fold-inner]')
  const rows = foldRows(root)
  const parts = extras(root)
  const fade = ms('--duration-morph-fade')
  if (toCompact) {
    // the rows and the two buttons fade and rise a little; they stay drawn (visible) for as long as the block is closing.
    // The rows have no opacity of their own in the compact CSS and the block is still drawn until it has folded, so the fade must HOLD its
    // last frame (fill both): with a plain backwards fill they came back to opacity 1 at the end of the fade and flashed while it folded.
    // (The two buttons are not at risk: the compact CSS gives them opacity 0.)
    for (const el of rows) {
      go(el, [{ opacity: fromOpacity(el, 1), transform: 'translateY(0)', visibility: 'visible' }, { opacity: 0, transform: lift, visibility: 'visible' }], 0, fade, true)
    }
    parts.forEach((el, i) => {
      const first = before.rects.get(`extra:${i}`)
      const now = el.getBoundingClientRect()
      const stay = first === undefined ? 'translate(0px, 0px)' : `translate(${first.left - now.left}px, ${first.top - now.top}px)`
      go(el, [{ opacity: fromOpacity(el, 1), transform: stay, visibility: 'visible' }, { opacity: 0, transform: `${stay} ${lift}`, visibility: 'visible' }], 0, fade)
    })
    const foldDelay = ms('--duration-morph-fold-delay')
    const foldTime = ms('--duration-morph-fold')
    if (inner !== null) go(inner, [{ visibility: 'visible' }, { visibility: 'visible' }], 0, foldDelay + foldTime)
    if (fold !== null) go(fold, [{ gridTemplateRows: `${before.foldShown ?? 1}fr` }, { gridTemplateRows: '0fr' }], foldDelay, foldTime)
    // the new part comes in; the language buttons one after the other
    const step = ms('--duration-morph-enter-stagger')
    let index = 0
    for (const slot of all(root, '[data-slot="enter"]')) {
      const buttons = all(slot, '[data-choice-toggles] > button')
      for (const target of buttons.length > 0 ? buttons : [slot]) {
        go(target, [{ opacity: 0, transform: shift }, { opacity: 1, transform: 'none' }], ms('--duration-morph-enter-delay') + index * step, ms('--duration-morph-enter'))
        index += 1
      }
    }
  } else {
    // the block opens first, then the rows fade in from the top, the two buttons last; the reason (if any) is told after everything
    if (fold !== null) go(fold, [{ gridTemplateRows: `${before.foldShown ?? 0}fr` }, { gridTemplateRows: '1fr' }], 0, ms('--duration-morph-open-fold'))
    rows.forEach((el, i) => {
      go(el, [{ opacity: fromOpacity(el, 0), transform: lift }, { opacity: 1, transform: 'none' }], ms('--duration-morph-open-row-delay') + i * ms('--duration-morph-open-row-step'), ms('--duration-morph-open-row'))
    })
    for (const el of parts) go(el, [{ opacity: fromOpacity(el, 0) }, { opacity: 1 }], ms('--duration-morph-open-extras-delay'), fade)
    const after = root.querySelector<HTMLElement>('[data-after]')
    if (after !== null && after.childElementCount > 0) go(after, [{ opacity: 0 }, { opacity: 1 }], ms('--duration-morph-after-delay'), ms('--duration-morph-after'))
  }
  return out
}
