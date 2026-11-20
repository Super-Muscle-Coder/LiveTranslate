// ===WCA-CHECKPOINT-START===
// workflow: shared
// clause: external
// component: i18n
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: shared-i18n-EXP-001
//     content: >
//       U-007a Q2. Two dictionaries written by hand (texts_vi.ts, texts_en.ts), no i18n library. Keys are stable names; the English
//       dictionary is typed Record<TextKey, string>, so a missing key is a compile error, and a test compares the key sets and the
//       {placeholders} of both. Configs hold keys, never sentences; Services and screens call t(key) when they build a view, so a
//       language change shows at once (the screens remount, Services read the language again).
//   - id: shared-i18n-EXP-002
//     content: >
//       The language lives in memory (this translator) and in user_settings.ui_language on the engine (quy ước 12: never localStorage).
//       Default: the saved value when it is a supported code, else the language of the browser (navigator.language starting with
//       "vi" gives vi, anything else en).
//
//   - id: shared-i18n-EXP-003
//     content: >
//       U-007c: a sentence can have two forms by number, "{count|file|files}" (first form when the number is 1, second otherwise,
//       0 included). Only texts_en.ts uses it; texts_vi.ts keeps plain {count}. A test checks that every {count}, {checked} or
//       {failed} in English meets such a token, and that English writes "recognized".
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE: []
//
// NOTES:
//   - content: >
//       The engine's default for ui_language is "vi", so "never saved" and "saved vi" look the same in GET /settings (see the U-007a report).
// ===WCA-CHECKPOINT-END===
import { TEXTS_EN } from './texts_en'
import { TEXTS_VI, type TextKey } from './texts_vi'

export type { TextKey } from './texts_vi'

// The interface languages (data_schema user_settings.ui_language: "ui quyết định tập hỗ trợ").
export const UI_LANGUAGES = ['en', 'vi'] as const
export type UiLanguage = (typeof UI_LANGUAGES)[number]

export type TextParams = Record<string, string | number>

export type Translator = {
  language(): UiLanguage
  setLanguage(language: UiLanguage): void
  // The sentence of `key` in the current language; {name} placeholders are filled from `params`.
  t(key: TextKey, params?: TextParams): string
  // The name of a language code in the current interface language, first letter in capitals; the code itself when unknown.
  languageName(code: string): string
  // Called after every language change. Returns the unsubscribe function.
  subscribe(listener: (language: UiLanguage) => void): () => void
}

const DICTIONARIES: Record<UiLanguage, Record<TextKey, string>> = { vi: TEXTS_VI, en: TEXTS_EN }

export function isUiLanguage(x: unknown): x is UiLanguage {
  return UI_LANGUAGES.some((l) => l === x)
}

// The language of the browser (Windows display language): "vi", "vi-VN" give vi; anything else, or nothing, gives en.
export function languageFromBrowser(browserLanguage: string | null | undefined): UiLanguage {
  const code = (browserLanguage ?? '').toLowerCase()
  return code === 'vi' || code.startsWith('vi-') ? 'vi' : 'en'
}

// The saved choice when it is one of ours, else the browser's language.
export function initialLanguage(saved: string | null | undefined, browserLanguage: string | null | undefined): UiLanguage {
  return isUiLanguage(saved) ? saved : languageFromBrowser(browserLanguage)
}

// Two forms by number: "{count|file|files}" is the first form when `count` is 1 and the second form for anything else (0, 2, ...).
// Only the English dictionary uses it; Vietnamese has no plural form and writes plain {count}. The forms hold no "|", "{" or "}".
const PLURAL_TOKEN = /\{([A-Za-z0-9_]+)\|([^|{}]*)\|([^|{}]*)\}/g

export function fillParams(text: string, params: TextParams | undefined): string {
  if (params === undefined) return text
  const counted = text.replace(PLURAL_TOKEN, (whole, name: string, one: string, other: string) => {
    const value = params[name]
    if (value === undefined) return whole
    return Number(value) === 1 ? one : other
  })
  return counted.replace(/\{([A-Za-z0-9_]+)\}/g, (whole, name: string) => {
    const value = params[name]
    return value === undefined ? whole : String(value)
  })
}

export function createTranslator(initial: UiLanguage): Translator {
  let current: UiLanguage = initial
  const listeners = new Set<(language: UiLanguage) => void>()
  let names: { language: UiLanguage; display: Intl.DisplayNames | null } | null = null

  function displayNames(): Intl.DisplayNames | null {
    if (names !== null && names.language === current) return names.display
    let display: Intl.DisplayNames | null = null
    try {
      display = new Intl.DisplayNames([current], { type: 'language' })
    } catch {
      display = null // a runtime without display names: codes are shown
    }
    names = { language: current, display }
    return display
  }

  return {
    language: () => current,
    setLanguage(language) {
      if (language === current) return
      current = language
      for (const listener of [...listeners]) listener(language)
    },
    t: (key, params) => fillParams(DICTIONARIES[current][key] ?? key, params),
    languageName(code) {
      let name: string | undefined
      try {
        name = displayNames()?.of(code)
      } catch {
        name = undefined
      }
      const shown = name === undefined || name === code ? code : name
      return shown.charAt(0).toLocaleUpperCase(current) + shown.slice(1)
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
  }
}
