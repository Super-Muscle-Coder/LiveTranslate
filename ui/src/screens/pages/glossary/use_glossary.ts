import { useCallback, useEffect, useRef, useState } from 'react'
import type {
  GlossaryRowView,
  GlossarySavedView,
  GlossarySetupView,
  GlossaryTableView,
  ViewResult,
} from '../../../logic/workflows/manage_glossary_ui/routers'
import { useLogic } from '../../logic_context'
import { useNavigation } from '../../navigation_context'

// A row as the page holds it: the key keeps React's identity of a row stable while rows are added and removed.
export type DraftRow = GlossaryRowView & { key: number }

const plain = (draft: DraftRow[]): GlossaryRowView[] => draft.map((r) => ({ source: r.source, target: r.target }))

const LEAVE_MESSAGE = 'Bảng thuật ngữ có thay đổi chưa lưu. Rời trang thì các thay đổi đó sẽ mất.'

// Screen hook of the glossary page: holds the rows being edited and the last result of each call. It decides when to
// call; whether the rows differ from what the engine holds is asked of Routers (hasChanges), not worked out here.
export function useGlossary() {
  const { manageGlossary, manageSettings } = useLogic()
  const { setLeaveGuard } = useNavigation()
  const alive = useRef(true)
  const nextKey = useRef(1)

  const [setup, setSetup] = useState<ViewResult<GlossarySetupView> | null>(null)
  const [directionId, setDirectionId] = useState('')
  const [rows, setRows] = useState<DraftRow[]>([])
  // the rows the engine last confirmed, to go back to
  const [confirmedRows, setConfirmedRows] = useState<DraftRow[]>([])
  const [loadResult, setLoadResult] = useState<ViewResult<GlossaryTableView> | null>(null)
  const [saveResult, setSaveResult] = useState<ViewResult<GlossarySavedView> | null>(null)
  const [pendingDirection, setPendingDirection] = useState<string | null>(null)
  const [focusRequest, setFocusRequest] = useState<{ row: number; token: number } | null>(null)
  const [busy, setBusy] = useState<'prepare' | 'load' | 'save' | null>(null)
  // plan U-004 H5: the glossary switch lives on the settings page; this page only reminds when it is off
  const [glossaryOff, setGlossaryOff] = useState(false)

  const withKeys = useCallback((table: GlossaryRowView[]): DraftRow[] => {
    return table.map((row) => {
      const key = nextKey.current
      nextKey.current += 1
      return { ...row, key }
    })
  }, [])

  const dirty = manageGlossary.hasChanges(directionId, plain(rows))

  const loadTable = useCallback(
    async (id: string) => {
      setBusy('load')
      setLoadResult(null)
      setSaveResult(null)
      const result = await manageGlossary.load(id)
      if (!alive.current) return
      setLoadResult(result)
      if (result.kind === 'ok') {
        const loaded = withKeys(result.view.rows)
        setRows(loaded)
        setConfirmedRows(loaded)
      } else {
        setRows([])
        setConfirmedRows([])
      }
      setBusy(null)
    },
    [manageGlossary, withKeys],
  )

  const prepare = useCallback(async () => {
    setBusy('prepare')
    const result = await manageGlossary.prepare()
    if (!alive.current) return
    setSetup(result)
    setBusy(null)
    if (result.kind === 'ok' && result.view.selectedDirectionId !== null) {
      setDirectionId(result.view.selectedDirectionId)
      await loadTable(result.view.selectedDirectionId)
    }
  }, [manageGlossary, loadTable])

  // Asking for another direction with unsaved rows asks first; with none, it just switches.
  const chooseDirection = useCallback(
    (id: string) => {
      if (id === directionId) return
      if (manageGlossary.hasChanges(directionId, plain(rows))) {
        setPendingDirection(id)
        return
      }
      setDirectionId(id)
      void loadTable(id)
    },
    [manageGlossary, directionId, rows, loadTable],
  )
  const confirmDirection = useCallback(() => {
    const id = pendingDirection
    setPendingDirection(null)
    if (id === null) return
    setDirectionId(id)
    void loadTable(id)
  }, [pendingDirection, loadTable])
  const cancelDirection = useCallback(() => setPendingDirection(null), [])

  const edit = useCallback((index: number, field: 'source' | 'target', value: string) => {
    setSaveResult(null)
    setRows((current) => current.map((row, i) => (i === index ? { ...row, [field]: value } : row)))
  }, [])

  const addRow = useCallback(() => {
    setSaveResult(null)
    const key = nextKey.current
    nextKey.current += 1
    setFocusRequest({ row: rows.length, token: key })
    setRows((current) => [...current, { key, source: '', target: '' }])
  }, [rows.length])

  const removeRow = useCallback((index: number) => {
    setSaveResult(null)
    setRows((current) => current.filter((_, i) => i !== index))
  }, [])

  const save = useCallback(async () => {
    setBusy('save')
    const result = await manageGlossary.save({ directionId, rows: plain(rows) })
    if (!alive.current) return
    setSaveResult(result)
    if (result.kind === 'ok') {
      const saved = withKeys(result.view.rows)
      setRows(saved)
      setConfirmedRows(saved)
    }
    setBusy(null)
  }, [manageGlossary, directionId, rows, withKeys])

  // "Undo unsaved changes": back to the rows the engine last confirmed, no call needed.
  const revert = useCallback(() => {
    setSaveResult(null)
    setRows(confirmedRows)
  }, [confirmedRows])

  // Leaving the page with unsaved rows asks first (the app root shows the question).
  useEffect(() => {
    setLeaveGuard(dirty ? () => LEAVE_MESSAGE : null)
    return () => setLeaveGuard(null)
  }, [setLeaveGuard, dirty])

  useEffect(() => {
    const unsubscribe = manageSettings.subscribe((view) => setGlossaryOff(!view.glossaryEnabled))
    void manageSettings.load()
    return unsubscribe
  }, [manageSettings])

  useEffect(() => {
    alive.current = true
    void prepare()
    return () => {
      alive.current = false
    }
  }, [prepare])

  return {
    glossaryOff,
    setup,
    directionId,
    rows,
    dirty,
    loadResult,
    saveResult,
    pendingDirection,
    focusRequest,
    busy,
    prepare,
    loadTable,
    chooseDirection,
    confirmDirection,
    cancelDirection,
    edit,
    addRow,
    removeRow,
    save,
    revert,
  }
}
