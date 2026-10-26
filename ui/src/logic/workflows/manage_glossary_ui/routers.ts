import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { GlossaryRowView, GlossarySaveDraft, GlossarySavedView, GlossarySetupView, GlossaryTableView, RowProblem } from './entities'
import type { ManageGlossaryUiServices } from './services'

export function createManageGlossaryUiRouters(services: ManageGlossaryUiServices, directionIdPattern: RegExp) {
  function directionProblem(id: string): Record<string, InputFormatCode> {
    if (id === '') return { directionId: 'required' }
    if (!directionIdPattern.test(id)) return { directionId: 'violates_type_constraint' }
    return {}
  }

  return {
    // Reads the installed packs and gives the directions whose glossary can be edited.
    prepare(): Promise<ViewResult<GlossarySetupView>> {
      return services.prepare()
    },

    load(directionId: string): Promise<ViewResult<GlossaryTableView>> {
      const errors = directionProblem(directionId)
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.load(directionId)
    },

    // Checks the cells here (empty after trimming, a source term that repeats), then sends the whole table.
    save(draft: GlossarySaveDraft): Promise<ViewResult<GlossarySavedView>> {
      const errors = directionProblem(draft.directionId)
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      const problems: RowProblem[] = []
      const seen = new Set<string>()
      draft.rows.forEach((row, index) => {
        const source = row.source.trim()
        const target = row.target.trim()
        if (source === '') problems.push({ index, field: 'source', kind: 'empty_source' })
        else if (seen.has(source)) problems.push({ index, field: 'source', kind: 'duplicate_source' })
        else seen.add(source)
        if (target === '') problems.push({ index, field: 'target', kind: 'empty_target' })
      })
      if (problems.length > 0) return Promise.resolve(services.rejectRows(problems))
      return services.save(draft)
    },

    // Do these rows differ from what the engine last confirmed? The screen asks the user before it throws them away.
    hasChanges(directionId: string, rows: GlossaryRowView[]): boolean {
      return services.hasChanges(directionId, rows)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ManageGlossaryUiRouters = ReturnType<typeof createManageGlossaryUiRouters>
export type { ViewResult } from '../../shared/results'
export type {
  GlossaryDirectionView,
  GlossaryRowView,
  GlossarySaveDraft,
  GlossarySavedView,
  GlossarySetupView,
  GlossaryTableView,
} from './entities'
