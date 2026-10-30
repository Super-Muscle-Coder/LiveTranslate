import { useCallback, useEffect, useRef, useState } from 'react'
import type { MachineDetailView, MachineView, ViewResult } from '../../../logic/workflows/check_machine_ui/routers'
import { useLogic } from '../../logic_context'

export type MachineOperation = 'load' | 'remeasure' | 'tier'

// Screen hook of the machine page: reads the hardware and the profile when it opens, and calls Routers for measuring again and
// for choosing a tier by hand. It decides when to call; every number and every sentence comes from the view it is given.
export function useMachineCheck() {
  const { checkMachine, chooseSession } = useLogic()
  const alive = useRef(true)

  const [detail, setDetail] = useState<MachineDetailView | null>(null)
  const [loadResult, setLoadResult] = useState<ViewResult<MachineDetailView> | null>(null)
  const [actionResult, setActionResult] = useState<ViewResult<MachineDetailView> | null>(null)
  const [machine, setMachine] = useState<MachineView | null>(null)
  const [sessionRunning, setSessionRunning] = useState(false)
  const [busy, setBusy] = useState<MachineOperation | null>(null)
  const [asking, setAsking] = useState(false)
  // true once the tier was changed while a session runs: the change counts from the next session
  const [appliesLater, setAppliesLater] = useState(false)
  // the last thing that finished, said in words for a screen reader
  const [doneText, setDoneText] = useState('')

  const load = useCallback(async () => {
    setBusy('load')
    const result = await checkMachine.loadDetails()
    if (!alive.current) return
    setLoadResult(result)
    if (result.kind === 'ok') setDetail(result.view)
    setBusy(null)
  }, [checkMachine])

  const askRemeasure = useCallback(() => setAsking(true), [])
  const cancelRemeasure = useCallback(() => setAsking(false), [])

  const confirmRemeasure = useCallback(async () => {
    setAsking(false)
    setBusy('remeasure')
    setActionResult(null)
    setDoneText('')
    const result = await checkMachine.remeasure()
    if (!alive.current) return
    setActionResult(result)
    if (result.kind === 'ok') {
      setDetail(result.view)
      setLoadResult(result)
      setAppliesLater(false)
      setDoneText('Đã đo xong máy.')
    }
    setBusy(null)
  }, [checkMachine])

  const chooseTier = useCallback(
    async (choiceId: string) => {
      setBusy('tier')
      setActionResult(null)
      setDoneText('')
      const result = await checkMachine.chooseTier({ choiceId })
      if (!alive.current) return
      setActionResult(result)
      if (result.kind === 'ok') {
        setDetail(result.view)
        setAppliesLater(sessionRunning)
        setDoneText('Đã đổi mức máy.')
      }
      setBusy(null)
    },
    [checkMachine, sessionRunning],
  )

  useEffect(() => {
    alive.current = true
    const stopMachine = checkMachine.subscribeState(setMachine)
    const stopSession = chooseSession.subscribeSession((view) => setSessionRunning(view.running))
    void load()
    return () => {
      alive.current = false
      stopMachine()
      stopSession()
    }
  }, [checkMachine, chooseSession, load])

  return {
    detail,
    loadResult,
    actionResult,
    // the progress text of the measurement while it runs
    progressText: busy === 'remeasure' && machine?.status === 'checking' ? machine.progressText : null,
    doneText,
    sessionRunning,
    busy,
    asking,
    appliesLater,
    load,
    askRemeasure,
    cancelRemeasure,
    confirmRemeasure,
    chooseTier,
  }
}
