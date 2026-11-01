// V5: the preview of the subtitles must look as the subtitle window will look, in EVERY theme: the real colours, read from the
// style files and the tokens, not a guess. For each theme: the text colour of the source line and of the translation, against the
// effective background of the frame (the stage's own background; when it has none, the first ancestor that has one).
import { describe, expect, it } from 'vitest'
import { contrast, readSrc, resolveValue, ruleValue } from './css_support'

const stage = readSrc('kit/components/SubtitleStage/SubtitleStage.module.css')
const line = readSrc('kit/components/SubtitleLine/SubtitleLine.module.css')
const scope = readSrc('kit/components/ThemeScope/ThemeScope.module.css')
const frame = readSrc('kit/components/PreviewFrame/PreviewFrame.module.css')

// [UI-ONLY] named configuration of this test: the smallest contrast of text (WCAG 1.4.3, normal text)
const MIN_TEXT_CONTRAST = 4.5

// The scope of the colour tokens at the stage: the theme the user chose, and for "Theo hệ thống" both states of the system.
const THEMES = [
  { name: 'Sáng', scope: 'light' },
  { name: 'Tối', scope: 'dark' },
  { name: 'Theo hệ thống (hệ thống sáng)', scope: 'system-light' },
  { name: 'Theo hệ thống (hệ thống tối)', scope: 'root' },
] as const

// The preview is: PreviewFrame (outside any theme) > ThemeScope (data-theme) > SubtitleStage (framed, fit) > SubtitleLine.
function effectiveBackground(themeScope: (typeof THEMES)[number]['scope']): string {
  const own = ruleValue(stage, '.framed', 'background')
  if (own !== undefined) return resolveValue(own, themeScope) // the stage is inside the theme scope
  const outer = ruleValue(frame, '.frame', 'background')
  if (outer !== undefined) return resolveValue(outer, 'root') // the frame is outside it: the application's own colours
  throw new Error('no background anywhere above the preview text')
}

const textColors = () => ({
  source: ruleValue(line, '.source', 'color') ?? ruleValue(scope, '.scope', 'color'),
  translation: ruleValue(line, '.translation', 'color') ?? ruleValue(scope, '.scope', 'color'),
})

describe('the preview of the subtitles reads in every theme', () => {
  it.each(THEMES)('$name: source and translation are at least 4,5 : 1 against the frame the user sees', ({ scope: s }) => {
    const bg = effectiveBackground(s)
    const { source, translation } = textColors()
    expect(source, 'the source line has a colour').toBeDefined()
    expect(translation, 'the translation has a colour').toBeDefined()
    const sourceColor = resolveValue(source ?? '', s)
    const translationColor = resolveValue(translation ?? '', s)
    expect(contrast(sourceColor, bg), `source ${sourceColor} on ${bg}`).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
    expect(contrast(translationColor, bg), `translation ${translationColor} on ${bg}`).toBeGreaterThanOrEqual(MIN_TEXT_CONTRAST)
  })

  it('the light theme paints a LIGHT frame and the dark theme a DARK one (the frame follows the theme, not the application)', () => {
    const light = effectiveBackground('light')
    const dark = effectiveBackground('dark')
    expect(light.toLowerCase()).not.toBe(dark.toLowerCase())
    expect(contrast(light, '#ffffff')).toBeLessThan(1.2)
    expect(contrast(dark, '#000000')).toBeLessThan(2)
  })

  it('"fit" removes the minimum height only: it keeps the theme background and the border of the frame', () => {
    expect(ruleValue(stage, '.fit', 'min-height')).toBe('0')
    expect(ruleValue(stage, '.fit', 'background')).toBeUndefined()
    expect(ruleValue(stage, '.fit', 'border')).toBeUndefined()
    expect(ruleValue(stage, '.framed', 'background')).toBe('var(--color-surface-raised)')
    expect(ruleValue(stage, '.framed', 'min-height')).toBeDefined() // the window of its own still has its minimum
  })

  it('the theme tokens differ between themes (the test would be empty otherwise)', () => {
    expect(resolveValue('var(--color-text)', 'light')).not.toBe(resolveValue('var(--color-text)', 'dark'))
    expect(resolveValue('var(--color-surface-raised)', 'light')).not.toBe(resolveValue('var(--color-surface-raised)', 'dark'))
  })
})
