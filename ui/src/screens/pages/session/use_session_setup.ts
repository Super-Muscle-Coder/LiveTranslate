import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'
import type { MachineStatus } from '../../../logic/workflows/check_machine_ui/routers'
import type {
  DeviceOptionView,
  DirectionListView,
  SessionView,
  SetupView,
  StopView,
  ViewResult,
} from '../../../logic/workflows/choose_session/routers'
import { useLogic } from '../../logic_context'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS } from '../../page_keys'
import { NO_MIC_FACTS, micFactsReducer, micIssueOf, probeNoticeOf, startNoticeOf } from './mic_access'

export type SetupOperation = 'prepare' | 'refresh' | 'probe' | 'start' | 'stop'

// Screen hook: calls Routers, holds the last results and the draft, passes them on. It decides when to call.
// The results of "Thử micro" and "Bắt đầu" are two facts kept by mic_access.ts; what the page shows about the microphone is
// derived from them (plan U-006d T1), so no operation clears a notice that belongs to the other.
// The check of the machine is silent (plan U-006e Q2): this hook only needs to know whether it is done. "Bắt đầu" pressed before it
// is done waits, then starts by itself with the choices that were made at the press.
export function useSessionSetup() {
  const { chooseSession, checkMachine } = useLogic()
  const { goTo } = useNavigation()
  const alive = useRef(true)
  const deviceIdRef = useRef('')
  const directionIdRef = useRef('')

  const [setup, setSetup] = useState<ViewResult<SetupView> | null>(null)
  const [devices, setDevices] = useState<readonly DeviceOptionView[]>([])
  const [deviceId, setDeviceIdState] = useState('')
  const [directionId, setDirectionIdState] = useState('')
  const [session, setSession] = useState<SessionView | null>(null)
  // true while Start waits for the machine check (the button shows the waiting glyph; changing the choices or pressing it again cancels)
  const [waiting, setWaiting] = useState(false)
  const machineStatus = useRef<MachineStatus>('idle')
  // bumped by every Start and every cancel: a wait whose number is no longer current has been cancelled
  const startWait = useRef(0)
  const waitingRef = useRef(false)
  const [refreshResult, setRefreshResult] = useState<ViewResult<unknown> | null>(null)
  const [facts, dispatchFact] = useReducer(micFactsReducer, NO_MIC_FACTS)
  const [stopResult, setStopResult] = useState<ViewResult<StopView> | null>(null)
  const [busy, setBusy] = useState<SetupOperation | null>(null)

  // A different microphone or direction ends the facts that were about the old one (the table in mic_access.ts).
  const cancelStart = useCallback(() => {
    if (!waitingRef.current) return
    startWait.current += 1
    waitingRef.current = false
    setWaiting(false)
  }, [])

  const setDeviceId = useCallback((next: string) => {
    setDeviceIdState(next)
    if (next !== deviceIdRef.current) cancelStart()
    if (next !== deviceIdRef.current) dispatchFact({ type: 'device_changed' })
    deviceIdRef.current = next
  }, [cancelStart])
  const setDirectionId = useCallback((next: string) => {
    setDirectionIdState(next)
    if (next !== directionIdRef.current) {
      cancelStart()
      dispatchFact({ type: 'direction_changed' })
    }
    directionIdRef.current = next
  }, [cancelStart])

  const prepare = useCallback(async () => {
    setBusy('prepare')
    const result = await chooseSession.prepare()
    if (!alive.current) return
    setSetup(result)
    if (result.kind === 'ok') {
      setDevices(result.view.devices)
      setDeviceIdState(result.view.selectedDeviceId)
      deviceIdRef.current = result.view.selectedDeviceId
      setDirectionIdState(result.view.selectedDirectionId ?? '')
      directionIdRef.current = result.view.selectedDirectionId ?? ''
    }
    setBusy(null)
  }, [chooseSession])

  const refreshDevices = useCallback(async () => {
    setBusy('refresh')
    const result = await chooseSession.refreshDevices(deviceId)
    if (!alive.current) return
    setRefreshResult(result)
    if (result.kind === 'ok') {
      setDevices(result.view.devices)
      if (result.view.selectedDeviceId !== deviceIdRef.current) dispatchFact({ type: 'device_changed' })
      setDeviceIdState(result.view.selectedDeviceId)
      deviceIdRef.current = result.view.selectedDeviceId
      dispatchFact({ type: 'devices_refreshed' })
    }
    setBusy(null)
  }, [chooseSession, deviceId])

  const probe = useCallback(async () => {
    setBusy('probe') // the earlier findings stay until this one answers (plan U-006d Việc 1.2)
    const result = await chooseSession.probe({ deviceId })
    if (!alive.current) return
    dispatchFact({ type: 'probe_done', result })
    setBusy(null)
  }, [chooseSession, deviceId])

  const startNow = useCallback(
    async (selection: { deviceId: string; directionId: string }) => {
      setBusy('start')
      setStopResult(null)
      const result = await chooseSession.start(selection)
      if (!alive.current) return
      dispatchFact({ type: 'start_done', result })
      setBusy(null)
    },
    [chooseSession],
  )

  // Start before the machine check is done waits for it (the choices of this press are kept) and then starts by itself. A check
  // that failed is tried again once when Start is pressed; if that fails too, the way out is told in the one card of the start
  // result. The user never sees "the machine is not ready" (plan U-006e Việc 2.2-2.3).
  const start = useCallback(async () => {
    const selection = { deviceId, directionId }
    if (machineStatus.current === 'ready') {
      await startNow(selection)
      return
    }
    startWait.current += 1
    const mine = startWait.current
    waitingRef.current = true
    setWaiting(true)
    setStopResult(null)
    const startedFresh = machineStatus.current === 'failed' // ensureProfile then begins a new check: that is the one retry
    let checked: ViewResult<unknown> = await checkMachine.ensureProfile()
    if (mine !== startWait.current || !alive.current) return
    if (checked.kind !== 'ok' && !startedFresh) {
      checked = await checkMachine.reassess()
      if (mine !== startWait.current || !alive.current) return
    }
    waitingRef.current = false
    setWaiting(false)
    if (checked.kind !== 'ok') {
      dispatchFact({ type: 'start_done', result: checked })
      return
    }
    await startNow(selection)
  }, [checkMachine, deviceId, directionId, startNow])

  const stop = useCallback(async () => {
    setBusy('stop')
    dispatchFact({ type: 'stop_begun' })
    const result = await chooseSession.stop()
    if (!alive.current) return
    setStopResult(result)
    setBusy(null)
  }, [chooseSession])

  const openPacks = useCallback(() => {
    goTo(PAGE_KEYS.packs)
  }, [goTo])

  useEffect(() => {
    alive.current = true
    const unsubscribeSession = chooseSession.subscribeSession(setSession)
    const unsubscribeMachine = checkMachine.subscribeState((view) => {
      machineStatus.current = view.status
    })
    // The set of installed packs changed (the packs screen added or removed one): show the new directions at once.
    const unsubscribeDirections = chooseSession.subscribeDirections((next: DirectionListView) => {
      if (!alive.current) return
      setSetup((previous) =>
        previous === null || previous.kind !== 'ok'
          ? previous
          : { kind: 'ok', view: { ...previous.view, directions: next.directions, noDirectionText: next.noDirectionText } },
      )
      const keep = next.directions.some((d) => d.id === directionIdRef.current)
      if (!keep) setDirectionId(next.directions[0]?.id ?? '')
    })
    void prepare()
    return () => {
      alive.current = false
      unsubscribeSession()
      unsubscribeMachine()
      unsubscribeDirections()
    }
  }, [chooseSession, checkMachine, prepare, setDirectionId])

  const micBlocked = setup !== null && setup.kind === 'ok' ? setup.view.micBlocked : null
  const micIssue = useMemo(() => micIssueOf(facts, micBlocked), [facts, micBlocked])
  const probeResult = probeNoticeOf(facts)
  const startRefusal = startNoticeOf(facts)

  return {
    setup,
    devices,
    deviceId,
    setDeviceId,
    directionId,
    setDirectionId,
    session,
    waiting,
    refreshResult,
    probeResult,
    probeFact: facts.probe,
    startResult: facts.start,
    startRefusal,
    micIssue,
    stopResult,
    busy,
    prepare,
    refreshDevices,
    probe,
    start,
    stop,
    cancelStart,
    openPacks,
  }
}
