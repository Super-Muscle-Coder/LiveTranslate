// U-008 step 1.1: the root cause of "Bắt đầu looks pressable with one language chosen". The logic is right (the button IS disabled, see
// u007a.test); the RecordButton had no look for a locked state, so a locked button was painted like a live one. Both halves are pinned.
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { RecordButton } from '../kit'
import { norm, readSrc, ruleValue } from './css_support'

afterEach(cleanup)

const css = readSrc('kit/components/RecordButton/RecordButton.module.css')

describe('a locked record button is visibly locked', () => {
  it('idle + disabled is a real disabled attribute', () => {
    render(<RecordButton state="idle" label="Bắt đầu" onPress={() => undefined} disabled />)
    expect((screen.getByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('the style gives the disabled idle button its own look: grey surface, dim text, not-allowed cursor (no accent colour)', () => {
    expect(norm(ruleValue(css, '.idle:disabled', 'background') ?? '')).toBe('var(--color-surface-disabled)')
    expect(norm(ruleValue(css, '.idle:disabled', 'color') ?? '')).toBe('var(--color-text-dim)')
    expect(norm(ruleValue(css, '.idle:disabled', 'cursor') ?? '')).toBe('not-allowed')
  })

  it('hover does not light a locked button up', () => {
    expect(css).toMatch(/\.idle:hover:not\(:disabled\)/)
  })
})
