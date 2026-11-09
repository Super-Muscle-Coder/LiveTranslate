// U-010: the switch "show the source line" works for one-way only, and its label says so (key unchanged).
import { describe, expect, it } from 'vitest'
import { TEXTS_EN } from '../i18n/texts_en'
import { TEXTS_VI } from '../i18n/texts_vi'

describe('settings.show_source label', () => {
  it('says one-way in both languages', () => {
    expect(TEXTS_VI['settings.show_source']).toBe('Hiện câu gốc (một chiều)')
    expect(TEXTS_EN['settings.show_source']).toBe('Show the original sentence (one-way)')
  })
})
