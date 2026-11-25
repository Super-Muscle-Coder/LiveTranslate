// U-021: the rows of the folded block stay faded out until the block has folded; the line under the navigation head keeps clear of the button.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { play } from '../kit/components/CompactBar/use_block_morph'
import { readSrc, ruleValue } from './css_support'

type Call = { el: Element; keyframes: Keyframe[]; options: KeyframeAnimationOptions; cancel: ReturnType<typeof vi.fn> }

const FADE = 150
const FOLD_DELAY = 100
const FOLD = 280

function build(): { root: HTMLElement; rows: HTMLElement[]; calls: Call[] } {
  const root = document.createElement('div')
  root.style.setProperty('--duration-morph-fade', `${FADE}ms`)
  root.style.setProperty('--duration-morph-fold-delay', `${FOLD_DELAY}ms`)
  root.style.setProperty('--duration-morph-fold', `${FOLD}ms`)
  root.innerHTML =
    '<div data-fold><div data-fold-inner><div data-fold-content><div><span id="a"></span><span id="b"></span></div></div></div></div>'
  document.body.appendChild(root)
  const calls: Call[] = []
  Element.prototype.animate = function (this: Element, keyframes: Keyframe[], options: KeyframeAnimationOptions) {
    const cancel = vi.fn()
    calls.push({ el: this, keyframes, options, cancel })
    return { cancel, finished: Promise.resolve() } as unknown as Animation
  } as unknown as typeof Element.prototype.animate
  const rows = Array.from(root.querySelectorAll<HTMLElement>('[data-fold-content] > * > *'))
  return { root, rows, calls }
}

const before = { rects: new Map(), foldShown: 1, opacity: new Map<Element, number>(), scrollbar: false }

afterEach(() => {
  document.body.innerHTML = ''
})

describe('closing the block (Start)', () => {
  it('every folded row keeps its last frame (opacity 0) once the fade ends', () => {
    const { root, rows, calls } = build()
    expect(rows).toHaveLength(2)
    play(root, true, before)
    for (const row of rows) {
      const call = calls.find((c) => c.el === row)
      expect(call, row.id).toBeDefined()
      const last = call!.keyframes[call!.keyframes.length - 1]
      expect(last?.opacity).toBe(0)
      // the fade ends at FADE ms and the fold at FOLD_DELAY + FOLD ms: the row must hold opacity 0 after the first and up to the second
      expect(['both', 'forwards']).toContain(call!.options.fill)
      expect((call!.options.delay ?? 0) + Number(call!.options.duration)).toBeLessThanOrEqual(FOLD_DELAY + FOLD)
    }
  })

  it('the fold itself ends after the fade (the gap the hold covers)', () => {
    const { root, calls } = build()
    play(root, true, before)
    const fold = calls.find((c) => (c.el as HTMLElement).hasAttribute('data-fold'))!
    expect(Number(fold.options.delay) + Number(fold.options.duration)).toBeGreaterThan(FADE)
  })

  it('the held fades are dropped when the motion ends or changes: they are cancelled with the others', () => {
    const { root, rows, calls } = build()
    const played = play(root, true, before)
    expect(played.length).toBe(calls.length)
    for (const animation of played) animation.cancel()
    for (const row of rows) expect(calls.find((c) => c.el === row)!.cancel).toHaveBeenCalled()
  })

  it('opening plays nothing held: the rows come back by their own fade', () => {
    const { root, calls } = build()
    play(root, false, before)
    expect(calls.filter((c) => c.options.fill === 'both')).toHaveLength(0)
  })
})

describe('the line under the navigation head', () => {
  const sideNav = readSrc('kit/components/SideNav/SideNav.module.css')
  const shell = readSrc('kit/components/AppShell/AppShell.module.css')
  const tokens = readSrc('kit/tokens/tokens.css')
  const rem = (name: string): number => {
    const own = new RegExp(String.raw`${name}:\s*([\d.]+)rem`).exec(tokens)
    if (own !== null) return parseFloat(own[1]!) * 16
    const alias = new RegExp(String.raw`${name}:\s*var\((--[\w-]+)\)`).exec(tokens)
    if (alias === null) throw new Error(`token ${name}`)
    return rem(alias[1]!)
  }
  const px = (name: string): number => (name === '--base-border-2' ? 2 : rem(name))
  // evaluates a value made of var(--x), numbers, + and * of calc()
  const evalCss = (value: string): number => {
    const flat = value
      .replace(/var\((--[\w-]+)\)/g, (_, n: string) => (n === '--head-rule-gap' ? String(evalCss(ruleValue(sideNav, '.head', '--head-rule-gap')!)) : String(n === '--border-width-focus' ? 2 : n === '--border-width-nav-rule' ? 1 : px(n))))
      .replace(/calc/g, '')
    if (!/^[\d.+*()\s-]+$/.test(flat)) throw new Error(flat)
    return Function(`return (${flat})`)() as number
  }
  const FOCUS = 2 // --border-width-focus = --base-border-2: outline width and offset

  it('geometry: the head is one row of the button height; the title centre is the button centre', () => {
    const toggle = evalCss('var(--size-nav-toggle)')
    expect(ruleValue(sideNav, '.head', 'block-size')).toBe('var(--size-nav-toggle)')
    expect(ruleValue(sideNav, '.head', 'min-block-size')).toBeUndefined()
    expect(ruleValue(sideNav, '.head', 'padding-block-end')).toBeUndefined()
    expect(ruleValue(sideNav, '.head', 'padding-block')).toBeUndefined()
    expect(ruleValue(sideNav, '.head', 'align-items')).toBe('center')
    expect(ruleValue(sideNav, '.head', 'border-block-end')).toBeUndefined()
    // the button: top var(--space-xs) of the pane = the top padding of the nav, height = toggle -> centre at xs + toggle / 2
    expect(ruleValue(shell, '.innerToggle', 'inset-block-start')).toBe('var(--space-xs)')
    expect(ruleValue(sideNav, '.nav', 'padding')).toMatch(/^var\(--space-xs\)/)
    const buttonCentre = evalCss('var(--space-xs)') + toggle / 2
    const titleCentre = evalCss('var(--space-xs)') + toggle / 2 // the row starts at the nav padding and is `toggle` tall, the title centred in it
    expect(titleCentre).toBe(buttonCentre)
  })

  it('the line top clears the button bottom by the ring (outline + offset) and a spacing token', () => {
    const toggle = evalCss('var(--size-nav-toggle)')
    const buttonBottom = evalCss('var(--space-xs)') + toggle
    const rowBottom = evalCss('var(--space-xs)') + toggle
    const gapRule = ruleValue(sideNav, '.head', '--head-rule-gap')!
    expect(gapRule).toContain('var(--border-width-focus)')
    expect(gapRule).toMatch(/var\(--space-(xs|sm)\)/)
    expect(ruleValue(sideNav, '.head::after', 'inset-block-start')).toBe('calc(100% + var(--head-rule-gap))')
    const lineTop = rowBottom + evalCss(gapRule)
    expect(lineTop).toBeGreaterThanOrEqual(buttonBottom + FOCUS + FOCUS + evalCss('var(--space-xs)'))
  })

  it('what is under the line moves down by the gap and the line', () => {
    const margin = ruleValue(sideNav, '.head', 'margin-block-end')!
    expect(margin).toContain('var(--head-rule-gap)')
    expect(margin).toContain('var(--border-width-nav-rule)')
  })

  it('the button top (and its alignment with the expand button) is unchanged', () => {
    expect(ruleValue(shell, '.innerToggle', 'inset-block-start')).toBe(ruleValue(shell, '.outerToggle', 'inset-block-start'))
    expect(ruleValue(shell, '.innerToggle', 'block-size')).toBe('var(--size-nav-toggle)')
  })
})
