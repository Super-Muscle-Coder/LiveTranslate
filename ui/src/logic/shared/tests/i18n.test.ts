// U-007a Q2: the translator, the choice of the first language, and the two dictionaries.
import { describe, expect, it, vi } from 'vitest'
import { TEXTS_EN } from '../i18n/texts_en'
import { TEXTS_VI } from '../i18n/texts_vi'
import { UI_LANGUAGES, createTranslator, fillParams, initialLanguage, isUiLanguage, languageFromBrowser } from '../i18n/translator'

const placeholders = (text: string): string[] => [...text.matchAll(/\{([A-Za-z0-9_]+)\}/g)].map((m) => m[1] ?? '').sort()

describe('the language of the browser decides when nothing is saved', () => {
  it.each([
    ['vi-VN', 'vi'],
    ['vi', 'vi'],
    ['VI-vn', 'vi'],
    ['en-US', 'en'],
    ['en', 'en'],
    ['ru', 'en'],
    ['fr-FR', 'en'],
    ['vin', 'en'], // starts with "vi" but is not Vietnamese
    ['', 'en'],
    [undefined, 'en'],
    [null, 'en'],
  ] as const)('navigator.language %j -> %s', (browser, expected) => {
    expect(languageFromBrowser(browser)).toBe(expected)
  })

  it('a saved language of ours wins over the browser; a saved one we do not have does not', () => {
    expect(initialLanguage('en', 'vi-VN')).toBe('en')
    expect(initialLanguage('vi', 'en-US')).toBe('vi')
    expect(initialLanguage('ru', 'vi-VN')).toBe('vi')
    expect(initialLanguage('ru', 'en-US')).toBe('en')
    expect(initialLanguage(null, 'vi-VN')).toBe('vi')
    expect(initialLanguage(undefined, 'ru')).toBe('en')
  })

  it('the interface has exactly English and Vietnamese', () => {
    expect([...UI_LANGUAGES].sort()).toEqual(['en', 'vi'])
    expect(isUiLanguage('en') && isUiLanguage('vi')).toBe(true)
    expect(isUiLanguage('fr') || isUiLanguage('') || isUiLanguage(null) || isUiLanguage(undefined)).toBe(false)
  })
})

describe('the two dictionaries', () => {
  it('have exactly the same keys (a key in one language only is a missing translation)', () => {
    expect(Object.keys(TEXTS_EN).sort()).toEqual(Object.keys(TEXTS_VI).sort())
  })

  it('give every key a sentence in both languages, with the same {placeholders}', () => {
    for (const key of Object.keys(TEXTS_VI) as Array<keyof typeof TEXTS_VI>) {
      expect(TEXTS_VI[key].trim().length, `vi ${key}`).toBeGreaterThan(0)
      expect(TEXTS_EN[key].trim().length, `en ${key}`).toBeGreaterThan(0)
      expect(placeholders(TEXTS_EN[key]), key).toEqual(placeholders(TEXTS_VI[key]))
    }
  })

  it('the English sentences carry no Vietnamese letter, except the three that are the same in both languages by design', () => {
    const vietnamese = /[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i
    const same = new Set(['settings.language', 'settings.language.vi', 'settings.preview_vi'])
    for (const [key, text] of Object.entries(TEXTS_EN)) if (!same.has(key)) expect(text, key).not.toMatch(vietnamese)
  })

  it('English differs from Vietnamese everywhere but where the text is the same in both on purpose', () => {
    const sameOnPurpose = new Set(['settings.language', 'settings.language.en', 'settings.language.vi', 'settings.preview_vi', 'settings.preview_en'])
    for (const key of Object.keys(TEXTS_VI) as Array<keyof typeof TEXTS_VI>) if (!sameOnPurpose.has(key)) expect(TEXTS_EN[key], key).not.toBe(TEXTS_VI[key])
  })
})

describe('the translator', () => {
  it('speaks the language it was made with and changes at once, telling the listeners once', () => {
    const t = createTranslator('vi')
    const heard: string[] = []
    const off = t.subscribe((l) => heard.push(l))
    expect(t.t('nav.settings')).toBe('Cài đặt')
    t.setLanguage('en')
    expect(t.t('nav.settings')).toBe('Settings')
    t.setLanguage('en') // no change: nobody is told
    expect(heard).toEqual(['en'])
    off()
    t.setLanguage('vi')
    expect(heard).toEqual(['en'])
    expect(t.language()).toBe('vi')
  })

  it('fills {name} from the parameters and leaves an unknown {name} as it is', () => {
    const t = createTranslator('en')
    expect(t.t('session.running_with', { languages: 'A, B' })).toBe('Running: A, B.')
    expect(t.t('session.running_with')).toBe('Running: {languages}.')
    expect(fillParams('{a} {a} {b}', { a: 1 })).toBe('1 1 {b}')
    expect(fillParams('x', undefined)).toBe('x')
  })

  it('a key that is not in the dictionary is shown as itself, never as nothing', () => {
    const t = createTranslator('en')
    expect(t.t('no.such.key' as never)).toBe('no.such.key')
  })

  it('names a language in the interface language, with a capital; an unknown code stays the code', () => {
    const t = createTranslator('vi')
    expect(t.languageName('en')).toBe('Tiếng Anh')
    t.setLanguage('en')
    expect(t.languageName('vi')).toBe('Vietnamese')
    expect(t.languageName('en')).toBe('English')
    expect(createTranslator('en').languageName('zz-not-a-language')).toMatch(/^Zz-not-a-language$|^Zz/)
  })

  it('a runtime without display names shows the code (no crash)', () => {
    const real = Intl.DisplayNames
    vi.stubGlobal('Intl', { ...Intl, DisplayNames: undefined })
    try {
      expect(createTranslator('en').languageName('fr')).toBe('Fr')
    } finally {
      vi.stubGlobal('Intl', { ...Intl, DisplayNames: real })
    }
  })
})

// U-007c Việc 4: the two forms of a number in English ("1 file", "2 files"); Vietnamese has one form and does not change.
describe('the number of things in a sentence (plural)', () => {
  const en = createTranslator('en')
  const vi = createTranslator('vi')
  it.each([
    [0, '0 files', '0 tệp'],
    [1, '1 file', '1 tệp'],
    [2, '2 files', '2 tệp'],
  ] as const)('diag.files with %i', (count, english, vietnamese) => {
    expect(en.t('diag.files', { count })).toBe(english)
    expect(vi.t('diag.files', { count })).toBe(vietnamese)
  })

  it.each([
    [0, '0 packs are damaged. Remove them and add them again.'],
    [1, '1 pack is damaged. Remove it and add it again.'],
    [2, '2 packs are damaged. Remove them and add them again.'],
  ] as const)('packs.verify.some_failed with %i', (count, english) => {
    expect(en.t('packs.verify.some_failed', { count })).toBe(english)
  })

  it.each([
    [0, 'Damaged: 0 files do not match.', 'Intact (0 files checked).'],
    [1, 'Damaged: 1 file does not match.', 'Intact (1 file checked).'],
    [2, 'Damaged: 2 files do not match.', 'Intact (2 files checked).'],
  ] as const)('the check of one pack with %i', (n, failed, ok) => {
    expect(en.t('packs.verify.pack_failed', { failed: n })).toBe(failed)
    expect(en.t('packs.verify.pack_ok', { checked: n })).toBe(ok)
  })

  it('a number given as text counts the same; a token without its number is left as it is', () => {
    expect(fillParams('{n|a|b}', { n: '1' })).toBe('a')
    expect(fillParams('{n|a|b}', { n: '12' })).toBe('b')
    expect(fillParams('{n|a|b}', {})).toBe('{n|a|b}')
  })

  it('no English sentence with a number is written for one form only ("1 files"): every {count}, {checked}, {failed} meets a plural token', () => {
    for (const [key, text] of Object.entries(TEXTS_EN)) {
      for (const name of ['count', 'checked', 'failed']) {
        if (text.includes(`{${name}}`)) expect(text, key).toContain(`{${name}|`)
      }
    }
  })

  it('"recognised" is written "recognized" in every English sentence', () => {
    for (const [key, text] of Object.entries(TEXTS_EN)) expect(text, key).not.toMatch(/recognis/i)
  })
})
