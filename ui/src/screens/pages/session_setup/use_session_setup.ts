import { useCallback, useEffect, useRef, useState } from 'react'
import type { MachineView } from '../../../logic/workflows/check_machine_ui/routers'
import type {
  DeviceOptionView,
  DirectionListView,
  ProbeView,
  SessionView,
  SetupView,
  StopView,
  ViewResult,
} from '../../../logic/workflows/choose_session/routers'
import { useLogic } from '../../logic_context'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS } from '../../page_keys'

export type SetupOperation = 'prepare' | 'refresh' | 'probe' | 'start' | 'stop'

// Screen hook: calls Routers, holds the last results and the draft, passes them on. It decides when to call.
export function useSessionSetup() {
  const { chooseSession, checkMachine } = useLogic()
  const { goTo } = useNavigation()
  const alive = useRef(true)

  const [setup, setSetup] = useState<ViewResult<SetupView> | null>(null)
  const [devices, setDevices] = useState<readonly DeviceOptionView[]>([])
  const [deviceId, setDeviceId] = useState('')
  const [directionId, setDirectionId] = useState('')
  const [session, setSession] = useState<SessionView | null>(null)
  const [machine, setMachine] = useState<MachineView | null>(null)
  const [refreshResult, setRefreshResult] = useState<ViewResult<unknown> | null>(null)
  const [probeResult, setProbeResult] = useState<ViewResult<ProbeView> | null>(null)
  const [startResult, setStartResult] = useState<ViewResult<SessionView> | null>(null)
  const [stopResult, setStopResult] = useState<ViewResult<StopView> | null>(null)
  const [busy, setBusy] = useState<SetupOperation | null>(null)

  const prepare = useCallback(async () => {
    setBusy('prepare')
    const result = await chooseSession.prepare()
    if (!alive.current) return
    setSetup(result)
    if (result.kind === 'ok') {
      setDevices(result.view.devices)
      setDeviceId(result.view.selectedDeviceId)
      setDirectionId(result.view.selectedDirectionId ?? '')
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
      setDeviceId(result.view.selectedDeviceId)
    }
    setBusy(null)
  }, [chooseSession, deviceId])

  const probe = useCallback(async () => {
    setBusy('probe')
    setProbeResult(null)
    const result = await chooseSession.probe({ deviceId })
    if (!alive.current) return
    setProbeResult(result)
    setBusy(null)
  }, [chooseSession, deviceId])

  const start = useCallback(async () => {
    setBusy('start')
    setStopResult(null)
    const result = await chooseSession.start({ deviceId, directionId })
    if (!alive.current) return
    setStartResult(result)
    setBusy(null)
    if (result.kind === 'ok') goTo(PAGE_KEYS.subtitleView)
  }, [chooseSession, deviceId, directionId, goTo])

  const stop = useCallback(async () => {
    setBusy('stop')
    setStartResult(null)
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
      setDirectionId((current) => (next.directions.some((d) => d.id === current) ? current : (next.directions[0]?.id ?? '')))
    })
    void prepare()
    return () => {
      alive.current = false
      unsubscribeSession()
      unsubscribeMachine()
      unsubscribeDirections()
    }
  }, [chooseSession, checkMachine, prepare])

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
    startResult,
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
