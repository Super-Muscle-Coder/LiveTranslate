// U-008 2.2: the colours of the languages of a conversation. For every theme the card can sit in, each colour must read at 4.5 : 1
// or more against the card (and against the panel behind it), computed from the token values; the colours must differ; and the card
// takes its source colour from the theme's text token, never a fixed black.
import { describe, expect, it } from 'vitest'
import { LANGUAGE_COLORS } from '../kit'
import { contrast, readSrc, ruleValue, tokenValue } from './css_support'

// [UI-ONLY] named configuration of this test: the smallest contrast of text (WCAG 1.4.3, normal text)
const MIN_TEXT_CONTRAST = 4.5
const THEMES = ['root', 'light', 'dark'] as const
const SLOTS = Array.from({ length: LANGUAGE_COLORS }, (_, i) => i)
const card = readSrc('kit/components/TurnCard/TurnCard.module.css')

describe('the colours of the languages', () => {
  it('four slots: vi, en, ru, de (U-019 B: the tuner has four language colours; max_lanes is 3)', () => {
    expect(LANGUAGE_COLORS).toBe(4)
  })

  it.each(THEMES)('%s: every colour is at least 4,5 : 1 on the card and on the panel behind it', (theme) => {
    const cardBg = tokenValue('--color-surface-raised', theme)
    const panelBg = tokenValue('--color-surface-panel', theme)
    for (const i of SLOTS) {
      const color = tokenValue(`--color-lang-${i}`, theme)
      expect(contrast(color, cardBg), `slot ${i} ${color} on card ${cardBg}`).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
      expect(contrast(color, panelBg), `slot ${i} ${color} on panel ${panelBg}`).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
    }
  })

  it.each(THEMES)('%s: the source text and the colours are told apart from the card, and the colours are all different', (theme) => {
    const cardBg = tokenValue('--color-surface-raised', theme)
    expect(contrast(tokenValue('--color-text', theme), cardBg)).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
    const colors = SLOTS.map((i) => tokenValue(`--color-lang-${i}`, theme).toLowerCase())
    expect(new Set(colors).size).toBe(SLOTS.length)
  })

  it('the card styles: the source takes the main text token (not black), the translations a language token each, a size smaller than the source', () => {
    expect(ruleValue(card, '.source', 'color')).toBe('var(--color-text)')
    for (const i of SLOTS) expect(ruleValue(card, `.lang${i}`, 'color')).toBe(`var(--color-lang-${i})`)
    expect(card).not.toMatch(/#000|black/i)
    expect(ruleValue(card, '.source', 'font-size')).toContain('--font-size-subtitle-translation')
    expect(ruleValue(card, '.translation', 'font-size')).toContain('--font-size-xl')
  })
})
