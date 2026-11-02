import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'
import type { MachineView } from '../../../logic/workflows/check_machine_ui/routers'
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
  const [machine, setMachine] = useState<MachineView | null>(null)
  const [refreshResult, setRefreshResult] = useState<ViewResult<unknown> | null>(null)
  const [facts, dispatchFact] = useReducer(micFactsReducer, NO_MIC_FACTS)
  const [stopResult, setStopResult] = useState<ViewResult<StopView> | null>(null)
  const [busy, setBusy] = useState<SetupOperation | null>(null)

  // A different microphone or direction ends the facts that were about the old one (the table in mic_access.ts).
  const setDeviceId = useCallback((next: string) => {
    setDeviceIdState(next)
    if (next !== deviceIdRef.current) dispatchFact({ type: 'device_changed' })
    deviceIdRef.current = next
  }, [])
  const setDirectionId = useCallback((next: string) => {
    setDirectionIdState(next)
    if (next !== directionIdRef.current) dispatchFact({ type: 'direction_changed' })
    directionIdRef.current = next
  }, [])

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

  const start = useCallback(async () => {
    setBusy('start')
    setStopResult(null)
    const result = await chooseSession.start({ deviceId, directionId })
    if (!alive.current) return
    dispatchFact({ type: 'start_done', result })
    setBusy(null)
  }, [chooseSession, deviceId, directionId])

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

  const retryMachine = useCallback(async () => {
    await checkMachine.ensureProfile() // the outcome reaches the page through subscribeState
  }, [checkMachine])

  useEffect(() => {
    alive.current = true
    const unsubscribeSession = chooseSession.subscribeSession(setSession)
    const unsubscribeMachine = checkMachine.subscribeState(setMachine)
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
    machine,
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
    retryMachine,
    openPacks,
  }
}
