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

    download(): Promise<ViewResult<DownloadView>> {
      return services.download()
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ExportDiagnosticsUiRouters = ReturnType<typeof createExportDiagnosticsUiRouters>
export type { ViewResult } from '../../shared/results'
export type { BundleView, DownloadView, ExplanationView } from './entities'
