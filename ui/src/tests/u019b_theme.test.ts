// U-019 B: the two colour sets of tokens.css (light, dark) checked from the tokens themselves: WCAG contrast of the pairs people read
// (4,5 : 1 for text, 3 : 1 for the parts of controls), the language colours on the subtitle frame, the distance between the language
// colours (OKLab), and the things the owner took out (no gold, no language bar).
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, readSrc, tokenValue } from './css_support'
import { deltaE, over, parseColor, wcag } from './theme_color_math'

// [UI-ONLY] named configuration of this test (WCAG 1.4.3 and 1.4.11; the floor of the language colours is plan U-019 B item 6)
const MIN_TEXT = 4.5
const MIN_PART = 3
const MIN_LANG_DISTANCE_LIGHT = 0.18
const MODES = ['light', 'dark'] as const
type Mode = (typeof MODES)[number]
const tok = (name: string, mode: Mode) => tokenValue(name, mode)

// the grounds text sits on
const GROUNDS = ['--color-surface', '--color-surface-nav', '--color-surface-card', '--color-surface-input', '--color-surface-control', '--color-surface-list']

describe.each(MODES)('%s mode: text', (mode) => {
  it.each(['--color-text', '--color-text-strong', '--color-text-muted', '--color-text-dim', '--color-accent-text'])('%s reads at 4,5 : 1 on every ground', (name) => {
    for (const ground of GROUNDS) expect(wcag(tok(name, mode), tok(ground, mode)), `${name} ${tok(name, mode)} on ${ground} ${tok(ground, mode)}`).toBeGreaterThanOrEqual(MIN_TEXT)
  })

  it('the text on a filled button (accent, hover) reads at 4,5 : 1', () => {
    for (const fill of ['--color-accent', '--color-accent-hover']) expect(wcag(tok('--color-on-accent', mode), tok(fill, mode)), fill).toBeGreaterThanOrEqual(MIN_TEXT)
  })

  it.each([
    ['--color-text-info', '--color-surface-info'],
    ['--color-text-ok', '--color-surface-ok'],
    ['--color-text-warning', '--color-surface-warning'],
    ['--color-text-danger', '--color-surface-danger'],
  ])('status %s reads at 4,5 : 1 on the card and on its own fill %s', (text, fill) => {
    expect(wcag(tok(text, mode), tok('--color-surface-card', mode)), `${text} on card`).toBeGreaterThanOrEqual(MIN_TEXT)
    expect(wcag(tok(text, mode), tok(fill, mode)), `${text} on ${fill}`).toBeGreaterThanOrEqual(MIN_TEXT)
  })

  it('the warning body text reads on the warning fill, and on-warning on the warning colour', () => {
    expect(wcag(tok('--color-text-warning-body', mode), tok('--color-surface-warning', mode))).toBeGreaterThanOrEqual(MIN_TEXT)
    expect(wcag(tok('--color-on-warning', mode), tok('--color-text-warning', mode))).toBeGreaterThanOrEqual(MIN_TEXT)
  })

  it('the subtitle frame: its text and its muted text read on both tones of the frame', () => {
    for (const tone of ['--color-subtitle-top', '--color-subtitle-bottom']) {
      for (const text of ['--color-subtitle-text', '--color-subtitle-muted']) expect(wcag(tok(text, mode), tok(tone, mode)), `${text} on ${tone}`).toBeGreaterThanOrEqual(MIN_TEXT)
    }
  })

  it.each([0, 1, 2, 3])('language colour %i reads at 4,5 : 1 on the subtitle frame (both tones), the card and the panel', (i) => {
    const color = tok(`--color-lang-${i}`, mode)
    for (const ground of ['--color-subtitle-top', '--color-subtitle-bottom', '--color-surface-card', '--color-surface-panel']) {
      expect(wcag(color, tok(ground, mode)), `lang-${i} ${color} on ${ground} ${tok(ground, mode)}`).toBeGreaterThanOrEqual(MIN_TEXT)
    }
  })
})

describe.each(MODES)('%s mode: parts of controls (3 : 1)', (mode) => {
  it('the outline of a control (line-control over the ground) and the focus ring', () => {
    for (const ground of ['--color-surface-card', '--color-surface-control', '--color-surface']) {
      const g = tok(ground, mode)
      expect(wcag(over(tok('--color-line-control', mode), g), g), `outline on ${ground}`).toBeGreaterThanOrEqual(MIN_PART)
      expect(wcag(tok('--color-focus', mode), g), `focus on ${ground}`).toBeGreaterThanOrEqual(MIN_PART)
    }
  })

  it('a filled accent shape (switch on, selected item) stands out from the card at 3 : 1: by its fill, or by its ring where the fill is navy', () => {
    const card = tok('--color-surface-card', mode)
    const fill = wcag(tok('--color-accent', mode), card)
    const edge = parseColor(tok('--color-accent-edge', mode)).a > 0 ? wcag(over(tok('--color-accent-edge', mode), card), card) : 0
    expect(Math.max(fill, edge), `fill ${fill.toFixed(2)}, ring ${edge.toFixed(2)}`).toBeGreaterThanOrEqual(MIN_PART)
  })
})

describe('the language colours are told apart (OKLab distance)', () => {
  const pairs = (mode: Mode) => {
    const colors = [0, 1, 2, 3].map((i) => tok(`--color-lang-${i}`, mode))
    const out: Array<[string, number]> = []
    for (let i = 0; i < colors.length; i++) for (let j = i + 1; j < colors.length; j++) out.push([`${i}-${j}`, deltaE(colors[i] ?? '', colors[j] ?? '')])
    return out
  }

  it('light mode: every pair is at least 0,18 apart', () => {
    for (const [pair, d] of pairs('light')) expect(d, `pair ${pair}`).toBeGreaterThanOrEqual(MIN_LANG_DISTANCE_LIGHT)
  })

  it('dark mode: every pair is clearly apart (the dark values are unchanged from U-017)', () => {
    for (const [pair, d] of pairs('dark')) expect(d, `pair ${pair}`).toBeGreaterThan(0.05)
  })

  it('a language colour is not the accent colour (a language is not mistaken for a selected item)', () => {
    for (const mode of MODES) for (let i = 0; i < 4; i++) expect(deltaE(tok(`--color-lang-${i}`, mode), tok('--color-accent-text', mode)), `${mode} lang-${i}`).toBeGreaterThan(0.05)
  })

  it('bite: the distance sees a difference where there is one, and a colour moved next to another fails the floor', () => {
    expect(deltaE('#c60583', '#c70584')).toBeLessThan(MIN_LANG_DISTANCE_LIGHT)
    expect(deltaE('#c60583', '#057c22')).toBeGreaterThan(MIN_LANG_DISTANCE_LIGHT)
  })

  it('bite: the contrast sees a colour that falls under AA (a light language colour lifted toward the card fails)', () => {
    expect(wcag('#d96bb3', tok('--color-surface-card', 'light'))).toBeLessThan(MIN_TEXT)
    expect(wcag(tok('--color-lang-0', 'light'), tok('--color-surface-card', 'light'))).toBeGreaterThanOrEqual(MIN_TEXT)
  })
})

describe('what the owner took out', () => {
  const files = (dir: string): string[] =>
    readdirSync(dir).flatMap((n) => {
      const f = join(dir, n)
      return statSync(f).isDirectory() ? files(f) : n.endsWith('.css') ? [f] : []
    })
  const css = files(SRC)
    .map((f) => readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\//g, ''))
    .join('\n')

  it('no gold token and no token of a bar on the edge of a language row', () => {
    expect(css).not.toMatch(/--[a-z0-9-]*(gold|brass|lang-bar|lang-edge|edge-bar)[a-z0-9-]*\s*:/i)
  })

  it('no component paints a coloured bar on the inline start of a language row (no left language bar)', () => {
    const turn = readSrc('kit/components/TurnCard/TurnCard.module.css')
    expect(turn).not.toMatch(/border-(inline-start|left)\s*:/)
  })

  it('no overlay with mix-blend-mode or will-change (U-017 lesson)', () => {
    expect(css).not.toMatch(/mix-blend-mode|will-change/)
  })
})
