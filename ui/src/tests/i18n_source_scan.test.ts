// U-007a Việc 3.1: no sentence that a person reads sits outside the dictionary. A scan of the source (comments left out):
//  1. no Vietnamese letter in code, except in the files of the HIDDEN pages (packs, diagnostics, connection) and the dictionary itself;
//  2. every dictionary key the code names exists;
//  3. in the screens of the pages that are on, no sentence typed into JSX (text between tags, or a string in an attribute that is read).
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative, resolve, sep } from 'node:path'
import { describe, expect, it } from 'vitest'
import { TEXTS_VI } from '../logic/shared/i18n/texts_vi'

const SRC = resolve(import.meta.dirname, '..')

function walk(dir: string): string[] {
  const out: string[] = []
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) out.push(...walk(full))
    else if (/\.(ts|tsx)$/.test(name)) out.push(full)
  }
  return out
}
const rel = (file: string) => relative(SRC, file).split(sep).join('/')
const isTest = (r: string) => /(^|\/)tests\//.test(r) || /\.test\.(ts|tsx)$/.test(r)

// Code without comments (block comments, line comments that start a line or follow a space) - strings stay.
function codeOf(text: string): string {
  return text
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .split(/\r?\n/)
    .map((line) => line.replace(/(^|\s)\/\/.*$/, '$1'))
    .join('\n')
}

const FILES = walk(SRC).filter((f) => !isTest(rel(f)))

// HIDDEN pages (plan U-006a Q2-Q3): not on the menu, not translated yet (U-007b brings the packs page back into Settings). Their sentences
// are Vietnamese on purpose and are listed in the report. Nothing else may be here.
const HIDDEN_PAGE_FILES = new Set([
  'screens/pages/packs/PacksPage.tsx',
  'screens/pages/connection_status/ConnectionStatusPage.tsx',
  // the diagnostics page: hidden, not translated yet (U-007b translates it when it comes back)
  'screens/pages/diagnostics/DiagnosticsPage.tsx',
  'logic/workflows/manage_packs_ui/configs.ts',
  'logic/workflows/connect_engine/configs.ts',
  'logic/workflows/export_diagnostics_ui/configs.ts',
])
// glyphs, not sentences
const GLYPH_FILES = new Set(['kit/components/StatusBadge/StatusBadge.tsx', 'kit/components/ProgressNote/ProgressNote.tsx', 'logic/workflows/choose_session/configs.ts'])
const DICTIONARY = new Set(['logic/shared/i18n/texts_vi.ts', 'logic/shared/i18n/texts_en.ts'])

const VIETNAMESE = /[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i

describe('no Vietnamese sentence outside the dictionary (the pages that are on)', () => {
  it('the hidden-page list names files that exist', () => {
    const all = new Set(FILES.map(rel))
    for (const f of HIDDEN_PAGE_FILES) expect(all.has(f), f).toBe(true)
  })

  it('no Vietnamese letter in the code of any other file', () => {
    const offenders: string[] = []
    for (const file of FILES) {
      const r = rel(file)
      if (DICTIONARY.has(r) || HIDDEN_PAGE_FILES.has(r)) continue
      const lines = codeOf(readFileSync(file, 'utf8')).split('\n')
      lines.forEach((line, i) => {
        if (!VIETNAMESE.test(line)) return
        // the glyph files hold marks like "⇄" and "●", never letters; a Vietnamese letter there is still an offender
        offenders.push(`${r}:${i + 1}: ${line.trim().slice(0, 90)}`)
      })
    }
    expect(offenders).toEqual([])
    expect(GLYPH_FILES.size).toBeGreaterThan(0)
  })
})

describe('every dictionary key the code names exists', () => {
  const KEY = /['"`]((?:result|error|input|guide|session|subtitles|notice|settings|support|native|machine|copy|phase|nav|leave|lost|startup)\.[A-Za-z0-9_.]+)['"`]/g

  it('a string that looks like a key is a key', () => {
    const missing: string[] = []
    for (const file of FILES) {
      const r = rel(file)
      if (DICTIONARY.has(r)) continue
      for (const m of codeOf(readFileSync(file, 'utf8')).matchAll(KEY)) {
        const key = m[1] ?? ''
        if (key.includes('${')) continue
        if (!(key in TEXTS_VI)) missing.push(`${r}: ${key}`)
      }
    }
    expect(missing).toEqual([])
  })

  it('keys built from a code (error.<CODE>, input.<code>, notice.<code>) all exist', () => {
    for (const code of ['ERR_VALIDATION', 'ERR_UNAUTHORIZED', 'ERR_NOT_FOUND', 'ERR_CONFLICT', 'ERR_NOT_READY', 'ERR_PACK_MISSING', 'ERR_PACK_INVALID', 'ERR_DEVICE_UNAVAILABLE', 'ERR_DATASET_INVALID', 'ERR_ENGINE_FAILED', 'ERR_INTERNAL']) {
      expect(`error.${code}` in TEXTS_VI, code).toBe(true)
    }
    for (const code of ['required', 'not_integer', 'not_number', 'not_date', 'not_timestamp', 'not_in_list', 'violates_type_constraint']) expect(`input.${code}` in TEXTS_VI, code).toBe(true)
    for (const code of ['session_ready', 'source_ended', 'session_stopped', 'mic_silent', 'mic_lost', 'mic_recovered', 'audio_dropped', 'low_quality_microphone', 'partials_paused_overload', 'mt_fallback_active', 'recognition_failed', 'translation_failed']) {
      expect(`notice.${code}` in TEXTS_VI, code).toBe(true)
    }
  })

  it('every key of the dictionary is used somewhere (no dead sentence)', () => {
    const code = FILES.filter((f) => !DICTIONARY.has(rel(f))).map((f) => codeOf(readFileSync(f, 'utf8'))).join('\n')
    // keys made from a code are used through a template; their prefix stands for them
    const dynamic = /^(error\.ERR_|input\.|notice\.)/
    const unused = Object.keys(TEXTS_VI).filter((key) => !dynamic.test(key) && !code.includes(`'${key}'`) && !code.includes(`"${key}"`))
    expect(unused).toEqual([])
  })
})

// The screens of the pages that are on (session, settings), the layouts, the shared parts and the app root.
const ON_SCREENS = FILES.map(rel).filter(
  (r) => r.startsWith('screens/') && /\.tsx$/.test(r) && !r.startsWith('screens/pages/packs/') && !r.startsWith('screens/pages/connection_status/') && !r.startsWith('screens/pages/diagnostics/'),
)

describe('no sentence typed into JSX in the screens of the pages that are on', () => {
  const READ_ATTRIBUTES = ['aria-label', 'title', 'label', 'placeholder', 'message', 'text', 'summary', 'caption', 'alt', 'hint', 'note', 'busyLabel', 'moreLabel', 'jumpLabel', 'retryLabel', 'confirmLabel', 'cancelLabel', 'actionLabel', 'ariaLabel', 'ariaLabel']
  const attribute = new RegExp(`\\b(?:${READ_ATTRIBUTES.join('|')})="([^"{][^"]*)"`, 'g')
  // the name of the application is a name, not a sentence
  const NAMES = new Set(['Live Translate'])

  it('the scan covers the pages that are on, the app root, the layout and the shared parts', () => {
    for (const f of ['screens/pages/session/SessionPage.tsx', 'screens/pages/settings/SettingsPage.tsx', 'screens/pages/settings/SupportCard.tsx', 'screens/app_root.tsx', 'screens/layouts/main_layout/MainLayout.tsx', 'screens/shared/SubtitleBoard.tsx', 'screens/shared/OperationNotice.tsx', 'screens/shared/MicBlockedAlert.tsx']) {
      expect(ON_SCREENS, f).toContain(f)
    }
  })

  it('no string attribute that is read aloud or drawn is a literal', () => {
    const offenders: string[] = []
    for (const r of ON_SCREENS) {
      for (const m of codeOf(readFileSync(join(SRC, r), 'utf8')).matchAll(attribute)) {
        if (!NAMES.has(m[1] ?? '')) offenders.push(`${r}: ${m[0]}`)
      }
    }
    expect(offenders).toEqual([])
  })

  it('no text between tags', () => {
    const offenders: string[] = []
    for (const r of ON_SCREENS) {
      const text = codeOf(readFileSync(join(SRC, r), 'utf8'))
      // ">words<" with a letter, not an expression, not a generic type
      for (const m of text.matchAll(/>\s*([A-Za-zÀ-ỹ][^<>{}=;()]*[A-Za-zÀ-ỹ.!?…])\s*</g)) {
        if (/^(string|number|boolean|void|unknown|never|null)\b/.test(m[1] ?? '')) continue
        offenders.push(`${r}: ${m[1]}`)
      }
    }
    expect(offenders).toEqual([])
  })
})
