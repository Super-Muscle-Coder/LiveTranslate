import type { ViewResult } from '../../shared/results'
import type { BundleView, DownloadView, ExplanationView } from './entities'
import type { ExportDiagnosticsUiServices } from './services'

export function createExportDiagnosticsUiRouters(services: ExportDiagnosticsUiServices) {
  return {
    explanation(): ExplanationView {
      return services.explanation()
    },

    createBundle(): Promise<ViewResult<BundleView>> {
      return services.createBundle()
    },

    // A null view means the person closed the dialog of Windows: nothing was saved and nothing went wrong.
    download(): Promise<ViewResult<DownloadView | null>> {
      return services.download()
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ExportDiagnosticsUiRouters = ReturnType<typeof createExportDiagnosticsUiRouters>
export type { ViewResult } from '../../shared/results'
export type { BundleView, DownloadView, ExplanationView } from './entities'
