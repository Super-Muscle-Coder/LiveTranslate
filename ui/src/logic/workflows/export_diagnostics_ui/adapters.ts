import type { FileDownloader, HttpClient, NativeDialogsPort, NativePick, Transport } from '../../shared/resources'
import { classifyResponse, readInteger, readNothing, readObject, readString } from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { ExportDiagnosticsUiConfigs } from './configs'
import type { BundleRef, DiagnosticBundle, ExportRequest } from './entities'

function readDiagnosticBundle(x: unknown): Read<DiagnosticBundle> {
  const p = 'diagnostic_bundle'
  const o = readObject(x, p)
  if (!o.ok) return o
  const zipPath = readString(o.value, 'zip_path', p)
  if (!zipPath.ok) return zipPath
  const size = readInteger(o.value, 'size_bytes', p, 0)
  if (!size.ok) return size
  const files = readInteger(o.value, 'files_included', p, 0)
  if (!files.ok) return files
  return { ok: true, value: { zip_path: zipPath.value, size_bytes: size.value, files_included: files.value } }
}

export function createExportDiagnosticsUiAdapters(
  resources: { http: HttpClient; downloader: FileDownloader; native: NativeDialogsPort },
  cfg: ExportDiagnosticsUiConfigs,
) {
  return {
    async exportBundle(input: ExportRequest): Promise<CallResult<DiagnosticBundle>> {
      const ep = cfg.endpoints.exportBundle
      // Exactly the contract's field, nothing else.
      const body = { target_path: input.target_path }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse('export_diagnostics_ui', 'export_bundle', ep.labels, t, readDiagnosticBundle)
    },

    nativeAvailable(): boolean {
      return resources.native.isAvailable()
    },

    // Desktop mode: the dialog of Windows asks where to save; the name is only a suggestion.
    pickSavePath(suggestedName: string): Promise<NativePick> {
      return resources.native.pickSavePath(suggestedName)
    },

    // The file is saved only on label 200. Any other answer is an error body and nothing is written.
    async downloadBundle(input: BundleRef): Promise<CallResult<null>> {
      const ep = cfg.endpoints.downloadBundle
      const done = await resources.downloader.fetchAndSave(ep.path, {
        query: { file_name: input.file_name },
        fileName: input.file_name,
        timeoutMs: ep.timeoutMs,
      })
      const t: Transport = done.kind === 'saved' ? { kind: 'response', label: 200, body: null } : done
      return classifyResponse('export_diagnostics_ui', 'download_bundle', ep.labels, t, readNothing)
    },
  }
}

export type ExportDiagnosticsUiAdapters = ReturnType<typeof createExportDiagnosticsUiAdapters>
