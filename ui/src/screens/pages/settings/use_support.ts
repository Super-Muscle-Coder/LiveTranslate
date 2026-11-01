import { useCallback, useEffect, useRef, useState } from 'react'
import type { DownloadView, ViewResult } from '../../../logic/workflows/export_diagnostics_ui/routers'
import { useLogic } from '../../logic_context'

// Screen hook of the "Gửi báo lỗi" card: one press = one call of exportAndSave (which makes ONE export, in both the
// application window and the browser). The result of the last press stays until the next press.
export function useSupport() {
  const { exportDiagnostics } = useLogic()
  const alive = useRef(true)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<ViewResult<DownloadView | null> | null>(null)

  const save = useCallback(async () => {
    setBusy(true)
    setResult(null)
    const done = await exportDiagnostics.exportAndSave()
    if (!alive.current) return
    setResult(done)
    setBusy(false)
  }, [exportDiagnostics])

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  const describe = useCallback((recordingText: boolean) => exportDiagnostics.supportText(recordingText), [exportDiagnostics])
  return { busy, result, save, describe }
}
