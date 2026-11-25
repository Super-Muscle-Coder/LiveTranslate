// The subtitle frame reads in both modes (U-019 B). The frame follows the application's mode (there is no mode of its own any more):
// its text colours come from the frame tokens, set on the frame itself, and read at 4,5 : 1 on both tones of its gradient. The
// numbers of every pair are in u019b_theme.test.ts; this file checks the wiring in the style files.
import { describe, expect, it } from 'vitest'
import { contrast, readSrc, ruleValue, tokenValue } from './css_support'

const stage = readSrc('kit/components/SubtitleStage/SubtitleStage.module.css')
const line = readSrc('kit/components/SubtitleLine/SubtitleLine.module.css')

// [UI-ONLY] named configuration of this test: the smallest contrast of text (WCAG 1.4.3, normal text)
const MIN_TEXT_CONTRAST = 4.5
const MODES = ['light', 'dark'] as const

describe('the subtitle frame reads in every mode', () => {
  it('the frame paints the two tones of the frame tokens and takes its text colours from them', () => {
    expect(ruleValue(stage, '.framed', 'background')).toBe('linear-gradient(180deg, var(--color-subtitle-top), var(--color-subtitle-bottom))')
    expect(ruleValue(stage, '.framed', '--color-text')).toBe('var(--color-subtitle-text)')
    expect(ruleValue(stage, '.framed', '--color-text-muted')).toBe('var(--color-subtitle-muted)')
  })

  it('the lines name the text tokens, which the frame redefines: source muted, translation main', () => {
    expect(ruleValue(line, '.source', 'color')).toBe('var(--color-text-muted)')
    expect(ruleValue(line, '.translation', 'color')).toBe('var(--color-text)')
  })

  it.each(MODES)('%s: the frame text reads at 4,5 : 1 on both tones', (mode) => {
    for (const tone of ['--color-subtitle-top', '--color-subtitle-bottom']) {
      for (const text of ['--color-subtitle-text', '--color-subtitle-muted']) {
        expect(contrast(tokenValue(text, mode), tokenValue(tone, mode)), `${text} on ${tone}`).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
      }
    }
  })

  it('"fit" removes the minimum height only: it keeps the frame background and the border', () => {
    expect(ruleValue(stage, '.fit', 'min-height')).toBe('0')
    expect(ruleValue(stage, '.fit', 'background')).toBeUndefined()
    expect(ruleValue(stage, '.fit', 'border')).toBeUndefined()
    expect(ruleValue(stage, '.framed', 'min-height')).toBeDefined()
  })

  it('the two modes differ (the tests above would be empty otherwise)', () => {
    expect(tokenValue('--color-subtitle-top', 'light')).not.toBe(tokenValue('--color-subtitle-top', 'dark'))
    expect(tokenValue('--color-text', 'light')).not.toBe(tokenValue('--color-text', 'dark'))
    expect(contrast(tokenValue('--color-subtitle-top', 'light'), '#ffffff')).toBeLessThan(1.2)
    expect(contrast(tokenValue('--color-subtitle-top', 'dark'), '#000000')).toBeLessThan(2)
  })
})
