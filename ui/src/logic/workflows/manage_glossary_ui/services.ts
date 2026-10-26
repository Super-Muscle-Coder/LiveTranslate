// ===WCA-CHECKPOINT-START===
// workflow: manage_glossary_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-10-26#U003
// last_updated_at: 2026-10-26T12:00:00+07:00
//
// EXPERIENCES:
//   - id: manage_glossary_ui-EXP-001
//     content: >
//       The directions offered are derived from the installed packs (CLAUDE.md quy ước 5): every direction of a translation
//       (mt) pack whose integrity is not 'failed', source and target different, whose source language a recognition (asr)
//       pack hears. Same rule as choose_session (plan Q3), written again here because workflows do not import each other (R2).
//   - id: manage_glossary_ui-EXP-002
//     content: >
//       The table is held as text rows in memory; the engine only hears about it on save (PUT /glossary sends the whole
//       table). The saved snapshot is the entries the engine last confirmed, so hasChanges() compares what the user holds
//       with what the engine holds; leaving the page or changing direction with changes asks first (screens).
//   - id: manage_glossary_ui-EXP-003
//     content: >
//       Checked here [UI-ONLY]: a term is empty after trimming both ends, or a source term repeats within the table. Every
//       other limit (rows, length) is the engine's: it answers 400 and the user reads a sentence; nothing is invented here.
//       Terms are sent trimmed. Glossary text is user input, not recognised text: it is never logged by this workflow.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: manage_glossary_ui-EV-001
//     content: >
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. This workflow: services/routers 21, contract conformance 10; glossary page 25; through Main 4.
//   - id: manage_glossary_ui-EV-002
//     content: >
//       Real engine + built ui/dist: directions offered with the four packs: Tiếng Anh → Tiếng Việt, Tiếng Việt → Tiếng Anh. For
//       vi>en: three rows added (the focus went to the new row each time); a blank target plus a repeated source term gave "Thuật
//       ngữ gốc này đã có ở dòng khác." and "Cần nhập cách dịch." with the two cells aria-invalid and nothing sent; after the fix the
//       save answered 200, GET /glossary returned the three entries, and after a page reload the three rows were back.
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { ManageGlossaryUiAdapters } from './adapters'
import type { ManageGlossaryUiConfigs } from './configs'
import type {
  Direction,
  GlossaryDirectionView,
  GlossaryEntry,
  GlossaryRowView,
  GlossarySaveDraft,
  GlossarySavedView,
  GlossarySetupView,
  GlossaryTableView,
  InstalledPack,
  RowProblem,
} from './entities'

type Operation = 'list' | 'load' | 'save'

export function createManageGlossaryUiServices(adapters: ManageGlossaryUiAdapters, cfg: ManageGlossaryUiConfigs, messages: ResultMessages) {
  let languageNames: Intl.DisplayNames | null = null
  try {
    languageNames = new Intl.DisplayNames([cfg.displayLocale], { type: 'language' })
  } catch {
    languageNames = null // a runtime without display names: codes are shown
  }

  let directions: Direction[] = []
  // The entries the engine last confirmed for the direction on screen; null = nothing loaded.
  let snapshot: { directionId: string; entries: GlossaryEntry[] } | null = null

  // ---- presentation helpers ----

  function languageName(code: string): string {
    let name: string | undefined
    try {
      name = languageNames?.of(code)
    } catch {
      name = undefined
    }
    const shown = name === undefined || name === code ? code : name
    return shown.charAt(0).toLocaleUpperCase(cfg.displayLocale) + shown.slice(1)
  }

  const directionId = (d: Direction): string => `${d.source_lang}>${d.target_lang}`
  const directionLabel = (d: Direction): string => `${languageName(d.source_lang)} ${cfg.arrow} ${languageName(d.target_lang)}`

  // The translation directions the installed packs make possible (same rule as choose_session, plan Q3).
  function directionsOf(packs: InstalledPack[]): Direction[] {
    const usable = packs.filter((p) => p.integrity !== 'failed')
    const heard = new Set<string>()
    for (const p of usable) if (p.kind === 'asr') for (const lang of p.languages) heard.add(lang)
    const found: Direction[] = []
    for (const p of usable) {
      if (p.kind !== 'mt') continue
      for (const d of p.directions) {
        if (d.source_lang === d.target_lang || !heard.has(d.source_lang)) continue
        if (!found.some((f) => f.source_lang === d.source_lang && f.target_lang === d.target_lang)) found.push(d)
      }
    }
    return found
  }

  const rowsOf = (entries: GlossaryEntry[]): GlossaryRowView[] => entries.map((e) => ({ source: e.source_term, target: e.target_term }))

  // ---- results ----

  function rejected(operation: Operation, error: ErrorBody): ViewResult<never> {
    const sentence = cfg.errorMessages[operation]?.[error.code] ?? cfg.errorMessages.common?.[error.code] ?? messages.contractViolation
    return { kind: 'rejected', origin: 'system', code: error.code, message: sentence, fieldErrors: {} }
  }

  function failureOf(operation: Operation, r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(operation, r.error)
      case 'unreachable':
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  function resolve(id: string): Direction | null {
    return directions.find((d) => directionId(d) === id) ?? null
  }

  return {
    async prepare(): Promise<ViewResult<GlossarySetupView>> {
      const r = await adapters.listPacks()
      if (r.kind !== 'ok') return failureOf('list', r)
      directions = directionsOf(r.data)
      const options: GlossaryDirectionView[] = directions.map((d) => ({ id: directionId(d), label: directionLabel(d) }))
      return {
        kind: 'ok',
        view: {
          directions: options,
          selectedDirectionId: options[0]?.id ?? null,
          noDirectionText: options.length === 0 ? cfg.noDirectionText : null,
        },
      }
    },

    async load(id: string): Promise<ViewResult<GlossaryTableView>> {
      const direction = resolve(id)
      if (direction === null) return rejectInput({ directionId: 'not_in_list' })
      snapshot = null
      const r = await adapters.getGlossary(direction)
      if (r.kind !== 'ok') return failureOf('load', r)
      if (directionId(r.data.direction) !== id) return { kind: 'contract_violation', message: messages.contractViolation }
      snapshot = { directionId: id, entries: r.data.entries }
      return { kind: 'ok', view: { directionId: id, rows: rowsOf(r.data.entries) } }
    },

    async save(draft: GlossarySaveDraft): Promise<ViewResult<GlossarySavedView>> {
      const direction = resolve(draft.directionId)
      if (direction === null) return rejectInput({ directionId: 'not_in_list' })
      const entries: GlossaryEntry[] = draft.rows.map((row) => ({ source_term: row.source.trim(), target_term: row.target.trim() }))
      const r = await adapters.saveGlossary({ direction, entries })
      if (r.kind !== 'ok') return failureOf('save', r)
      if (directionId(r.data.direction) !== draft.directionId) return { kind: 'contract_violation', message: messages.contractViolation }
      snapshot = { directionId: draft.directionId, entries: r.data.entries }
      return { kind: 'ok', view: { directionId: draft.directionId, rows: rowsOf(r.data.entries), text: cfg.savedText } }
    },

    // true when the rows differ from what the engine last confirmed for this direction.
    hasChanges(id: string, rows: GlossaryRowView[]): boolean {
      if (snapshot === null || snapshot.directionId !== id) return false
      if (snapshot.entries.length !== rows.length) return true
      return rows.some((row, i) => {
        const saved = snapshot?.entries[i]
        return saved === undefined || saved.source_term !== row.source.trim() || saved.target_term !== row.target.trim()
      })
    },

    // Fixed functions for Routers: Routers detect, Services choose the words.
    rejectInput,
    rejectRows(problems: RowProblem[]): ViewResult<never> {
      const fieldErrors = Object.fromEntries(problems.map((p) => [`row${p.index}.${p.field}`, cfg.rowTexts[p.kind]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: cfg.rowSummary, fieldErrors }
    },
  }
}

export type ManageGlossaryUiServices = ReturnType<typeof createManageGlossaryUiServices>
