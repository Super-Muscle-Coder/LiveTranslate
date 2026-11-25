import { useCallback, useEffect, useRef, useState } from 'react'
import type {
  LicenseListView,
  PackListView,
  PackRowView,
  RemoveDoneView,
  UploadDoneView,
  UploadProgressView,
  VerifyView,
  ViewResult,
} from '../../../logic/workflows/manage_packs_ui/routers'
import { useLogic } from '../../logic_context'

export type PacksOperation = 'list' | 'upload' | 'remove' | 'verify' | 'licenses'

const IDLE_PROGRESS: UploadProgressView = { phase: 'idle', percent: null, text: '' }

// Screen hook of the packs page: calls Routers, holds the last result of each operation, passes them on. It decides when
// to call: the list and the licences are read when the page opens and again after anything changed the set of packs.
export function usePacks() {
  const { managePacks } = useLogic()
  const alive = useRef(true)

  const [list, setList] = useState<ViewResult<PackListView> | null>(null)
  const [licenses, setLicenses] = useState<ViewResult<LicenseListView> | null>(null)
  const [progress, setProgress] = useState<UploadProgressView>(IDLE_PROGRESS)
  const [uploadResult, setUploadResult] = useState<ViewResult<UploadDoneView> | null>(null)
  const [removeResult, setRemoveResult] = useState<ViewResult<RemoveDoneView> | null>(null)
  const [verifyResult, setVerifyResult] = useState<ViewResult<VerifyView> | null>(null)
  const [pendingRemove, setPendingRemove] = useState<PackRowView | null>(null)
  const [busy, setBusy] = useState<PacksOperation | null>(null)

  const loadList = useCallback(async () => {
    const result = await managePacks.list()
    if (alive.current) setList(result)
  }, [managePacks])

  const loadLicenses = useCallback(async () => {
    const result = await managePacks.licenses()
    if (alive.current) setLicenses(result)
  }, [managePacks])

  const reload = useCallback(async () => {
    setBusy('list')
    await Promise.all([loadList(), loadLicenses()])
    if (alive.current) setBusy(null)
  }, [loadList, loadLicenses])

  const pickFile = useCallback(
    async (file: File) => {
      setBusy('upload')
      setUploadResult(null)
      setRemoveResult(null)
      setVerifyResult(null)
      const result = await managePacks.upload({ fileName: file.name, content: file })
      if (!alive.current) return
      setUploadResult(result)
      if (result.kind === 'ok') await Promise.all([loadList(), loadLicenses()])
      if (alive.current) setBusy(null)
    },
    [managePacks, loadList, loadLicenses],
  )

  // Application window: the dialog of Windows picks the archive and the engine imports it by path. Closing the dialog changes
  // nothing and says nothing.
  const pickWithDialog = useCallback(async () => {
    setBusy('upload')
    setUploadResult(null)
    setRemoveResult(null)
    setVerifyResult(null)
    const result = await managePacks.importFromDialog()
    if (!alive.current) return
    if (result.kind === 'ok' && result.view === null) {
      setBusy(null)
      return
    }
    const shown: ViewResult<UploadDoneView> = result.kind === 'ok' && result.view !== null ? { kind: 'ok', view: result.view } : (result as Exclude<typeof result, { kind: 'ok' }>)
    setUploadResult(shown)
    if (shown.kind === 'ok') await Promise.all([loadList(), loadLicenses()])
    if (alive.current) setBusy(null)
  }, [managePacks, loadList, loadLicenses])

  const askRemove = useCallback((row: PackRowView) => setPendingRemove(row), [])
  const cancelRemove = useCallback(() => setPendingRemove(null), [])

  const confirmRemove = useCallback(async () => {
    const row = pendingRemove
    if (row === null) return
    setPendingRemove(null)
    setBusy('remove')
    setUploadResult(null)
    setVerifyResult(null)
    const result = await managePacks.remove({ packId: row.packId })
    if (!alive.current) return
    setRemoveResult(result)
    // ok: the pack is gone. 404: it was gone already. Either way the list must be read again.
    if (result.kind === 'ok' || (result.kind === 'rejected' && result.code === 'ERR_NOT_FOUND')) {
      await Promise.all([loadList(), loadLicenses()])
    }
    if (alive.current) setBusy(null)
  }, [managePacks, pendingRemove, loadList, loadLicenses])

  const verify = useCallback(async () => {
    setBusy('verify')
    setUploadResult(null)
    setRemoveResult(null)
    const result = await managePacks.verify()
    if (!alive.current) return
    setVerifyResult(result)
    if (result.kind === 'ok') await loadList() // the integrity column changed
    if (alive.current) setBusy(null)
  }, [managePacks, loadList])

  useEffect(() => {
    alive.current = true
    const unsubscribe = managePacks.subscribeUpload(setProgress)
    // the integrity column follows the check kept by the logic (background check, button, import, remove)
    const unsubscribeChecks = managePacks.subscribeChecks((view) => {
      if (alive.current) setList({ kind: 'ok', view })
    })
    void reload()
    return () => {
      alive.current = false
      unsubscribe()
      unsubscribeChecks()
    }
  }, [managePacks, reload])

  return {
    list,
    licenses,
    progress,
    uploadResult,
    removeResult,
    verifyResult,
    pendingRemove,
    busy,
    reload,
    loadLicenses,
    pickFile,
    pickWithDialog,
    askRemove,
    cancelRemove,
    confirmRemove,
    verify,
  }
}
