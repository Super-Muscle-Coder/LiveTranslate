import { useCallback, useEffect, useRef, useState } from 'react'
import type { BundleView, DownloadView, ViewResult } from '../../../logic/workflows/export_diagnostics_ui/routers'
import { useLogic } from '../../logic_context'

export type DiagnosticsOperation = 'create' | 'download'

// Screen hook of the diagnostics page: asks Routers to make the bundle and to save it, and holds the last result of each.
export function useDiagnostics() {
  const { exportDiagnostics } = useLogic()
  const alive = useRef(true)
  const [bundle, setBundle] = useState<ViewResult<BundleView> | null>(null)
  const [saved, setSaved] = useState<ViewResult<DownloadView> | null>(null)
  const [busy, setBusy] = useState<DiagnosticsOperation | null>(null)

  const create = useCallback(async () => {
    setBusy('create')
    setSaved(null)
    const result = await exportDiagnostics.createBundle()
    if (!alive.current) return
    setBundle(result)
    setBusy(null)
  }, [exportDiagnostics])

  const download = useCallback(async () => {
    setBusy('download')
    const result = await exportDiagnostics.download()
    if (!alive.current) return
    // The person closed the dialog of Windows: nothing was saved and nothing went wrong, so nothing is said.
    if (result.kind === 'ok' && result.view === null) setSaved(null)
    else setSaved(result.kind === 'ok' && result.view !== null ? { kind: 'ok', view: result.view } : (result as Exclude<typeof result, { kind: 'ok' }>))
    setBusy(null)
  }, [exportDiagnostics])

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  return { explanation: exportDiagnostics.explanation(), bundle, saved, busy, create, download }
}
