// U-020: the lapis of the chosen cell, the head of the navigation, the slider drawn from tokens.
import { describe, expect, it } from 'vitest'
import { wcag } from './theme_color_math'
import { contrast, readSrc, ruleValue, tokenValue } from './css_support'

const MODES = ['light', 'dark'] as const
const segmented = readSrc('kit/components/SegmentedControl/SegmentedControl.module.css')
const toggles = readSrc('kit/components/ChoiceToggles/ChoiceToggles.module.css')
const sideNav = readSrc('kit/components/SideNav/SideNav.module.css')
const shell = readSrc('kit/components/AppShell/AppShell.module.css')
const slider = readSrc('kit/components/Slider/Slider.module.css')

describe('the chosen cell is lapis', () => {
  it('the two values the owner chose', () => {
    expect(tokenValue('--color-selected-fill', 'light')).toBe('#3164a3')
    expect(tokenValue('--color-selected-fill', 'dark')).toBe('#2f6db5')
  })

  it.each(MODES)('%s: the text on it reads at 4,5 : 1', (mode) => {
    expect(contrast(tokenValue('--color-on-selected', mode), tokenValue('--color-selected-fill', mode))).toBeGreaterThanOrEqual(4.5)
  })

  it('dark: the fill stands out of the frame and the navigation by 3 : 1', () => {
    for (const under of ['--color-surface-card', '--color-surface-nav']) {
      expect(contrast(tokenValue('--color-selected-fill', 'dark'), tokenValue(under, 'dark')), under).toBeGreaterThanOrEqual(3)
    }
  })

  it('light: the fill stands out of the page and the navigation by 3 : 1', () => {
    for (const under of ['--color-surface', '--color-surface-nav']) {
      expect(contrast(tokenValue('--color-selected-fill', 'light'), tokenValue(under, 'light')), under).toBeGreaterThanOrEqual(3)
    }
  })

  it('segments, toggles and navigation use it, with no ring', () => {
    expect(ruleValue(segmented, '.thumb', 'background')).toBe('var(--color-selected-fill)')
    expect(ruleValue(segmented, '.selected', 'color')).toBe('var(--color-on-selected)')
    expect(ruleValue(toggles, '.on', 'background')).toBe('var(--color-selected-fill)')
    expect(ruleValue(toggles, '.on', 'border-color')).toBe('var(--color-selected-fill)')
    expect(ruleValue(sideNav, '.active', 'background')).toBe('var(--color-selected-fill)')
    expect(ruleValue(sideNav, '.active', 'color')).toBe('var(--color-on-selected)')
    expect(ruleValue(sideNav, '.active', 'box-shadow')).toBeUndefined()
    expect(ruleValue(segmented, '.thumb', 'box-shadow')).toBeUndefined()
  })

  it('the hover of a cell that is not chosen does not look like the chosen one', () => {
    expect(ruleValue(segmented, '.segment:hover:enabled', 'background')).not.toBe('var(--color-selected-fill)')
    expect(ruleValue(sideNav, '.item:hover', 'background')).not.toBe('var(--color-selected-fill)')
  })
})

describe('the head of the navigation', () => {
  it('both buttons take the same size and the same top, and the mark (U-026: it replaced the title) starts the row', () => {
    expect(ruleValue(shell, '.innerToggle', 'inset-block-start')).toBe(ruleValue(shell, '.outerToggle', 'inset-block-start'))
    expect(ruleValue(shell, '.innerToggle', 'inline-size')).toBe('var(--size-nav-toggle)')
    expect(ruleValue(shell, '.outerToggle', 'inline-size')).toBe('var(--size-nav-toggle)')
    expect(ruleValue(shell, '.innerToggle', 'block-size')).toBe(ruleValue(shell, '.outerToggle', 'block-size'))
    expect(ruleValue(sideNav, '.brand', 'padding-inline-start')).toBe('var(--space-field)')
    expect(ruleValue(sideNav, '.head', 'block-size')).toBe('var(--size-nav-toggle)')
  })

  it('the buttons are about 30 % larger than before', () => {
    expect(parseFloat(tokenValue('--base-nav-toggle', 'light')) / 2.25).toBeCloseTo(1.3, 1)
    expect(parseFloat(tokenValue('--base-nav-toggle-icon', 'light')) / 1.25).toBeCloseTo(1.3, 1)
  })

  it.each(MODES)('%s: a thin line under the head, in tokens', (mode) => {
    expect(ruleValue(sideNav, '.head::after', 'border-block-start')).toBe('var(--border-width-nav-rule) solid var(--color-nav-rule)')
    expect(tokenValue('--color-nav-rule', mode)).toMatch(/^rgb\(/)
    expect(tokenValue('--border-width-nav-rule', mode)).toBe('1px')
  })

  it('the line is lapis in the light mode and white in the dark one', () => {
    expect(tokenValue('--color-nav-rule', 'light')).toContain('49 100 163')
    expect(tokenValue('--color-nav-rule', 'dark')).toContain('255 255 255')
  })

  it('the page keeps clear of the button', () => {
    expect(ruleValue(shell, '.main', 'padding')).toContain('var(--size-nav-toggle)')
  })
})

describe('the slider is drawn from tokens', () => {
  it('track, fill and thumb come from tokens that differ between the modes', () => {
    expect(ruleValue(slider, '.input::-webkit-slider-runnable-track', 'background')).toContain('var(--color-slider-track)')
    expect(ruleValue(slider, '.input::-webkit-slider-thumb', 'background')).toBe('var(--color-slider-thumb)')
    expect(ruleValue(slider, '.input', 'appearance')).toBe('none')
    expect(tokenValue('--color-slider-track', 'dark')).not.toBe(tokenValue('--color-slider-track', 'light'))
  })

  it('dark: the track is not white; the fill reads against the frame at 3 : 1', () => {
    const track = tokenValue('--color-slider-track', 'dark')
    expect(wcag(track, '#ffffff')).toBeGreaterThan(3)
    expect(contrast(track, tokenValue('--color-surface-card', 'dark'))).toBeGreaterThanOrEqual(1.4)
    expect(contrast(tokenValue('--color-slider-fill', 'dark'), tokenValue('--color-surface-card', 'dark'))).toBeGreaterThanOrEqual(3)
  })
})
