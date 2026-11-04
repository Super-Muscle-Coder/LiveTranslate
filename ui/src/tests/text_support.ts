// Tests that read the sentences of the interface: Configs hold dictionary keys (U-007a), so a test that wants the words turns
// every string that is a key into its Vietnamese (or English) sentence.
import { TEXTS_EN } from '../logic/shared/i18n/texts_en'
import { TEXTS_VI } from '../logic/shared/i18n/texts_vi'

export type Dictionary = Record<string, string>

// Every string inside `value`; a string that is a dictionary key is replaced by its sentence.
export function sentencesIn(value: unknown, dictionary: Dictionary = TEXTS_VI): string[] {
  if (typeof value === 'string') return [dictionary[value] ?? value]
  if (Array.isArray(value)) return value.flatMap((v) => sentencesIn(v, dictionary))
  if (value !== null && typeof value === 'object') return Object.values(value).flatMap((v) => sentencesIn(v, dictionary))
  return []
}

export const VI_TEXTS: Dictionary = TEXTS_VI
export const EN_TEXTS: Dictionary = TEXTS_EN
// The sentence of one key, in Vietnamese
export const viText = (key: string): string => VI_TEXTS[key] ?? `MISSING:${key}`
