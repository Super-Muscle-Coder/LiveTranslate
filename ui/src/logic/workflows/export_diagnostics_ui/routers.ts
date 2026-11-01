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

    // One click, one export, saved (U-006b). A null view means the person closed the dialog of Windows.
    exportAndSave(): Promise<ViewResult<DownloadView | null>> {
      return services.exportAndSave()
    },

    supportText(recordingText: boolean): string {
      return services.supportText(recordingText)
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
