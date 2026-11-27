import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'
import type { MachineStatus } from '../../../logic/workflows/check_machine_ui/routers'
import type {
  ConversationView,
  DeviceOptionView,
  LanguageListView,
  OneWayView,
  SessionMode,
  SessionView,
  SetupView,
  StartDraft,
  StopView,
  ViewResult,
} from '../../../logic/workflows/choose_session/routers'
import { useLogic } from '../../logic_context'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS, PAGE_SECTIONS } from '../../page_keys'

export type SetupOperation = 'prepare' | 'refresh' | 'probe' | 'start' | 'stop'

// Screen hook: calls Routers, holds the last results and the draft, passes them on. It decides when to call.
// The results of "Thử micro" and "Bắt đầu" are two facts kept by choose_session (micFactsReducer); what the page shows about the microphone is
// derived from them (plan U-006d T1), so no operation clears a notice that belongs to the other.
// The check of the machine is silent (plan U-006e Q2): this hook only needs to know whether it is done. "Bắt đầu" pressed before it
// is done waits, then starts by itself with the choices that were made at the press.
export function useSessionSetup() {
  const { chooseSession, checkMachine } = useLogic()
  const { goTo } = useNavigation()
  const alive = useRef(true)
  const deviceIdRef = useRef('')
  const selectionRef = useRef({ mode: 'one_way' as SessionMode, sourceLang: '', targetLang: '', conversationLanguages: [] as string[] })

  const [setup, setSetup] = useState<ViewResult<SetupView> | null>(null)
  const [devices, setDevices] = useState<readonly DeviceOptionView[]>([])
  const [deviceId, setDeviceIdState] = useState('')
  // What the person chose, kept in the state and in selectionRef (the callbacks read the ref, so they never see an older choice).
  const [mode, setModeState] = useState<SessionMode>('one_way')
  const [sourceLang, setSourceLangState] = useState('')
  const [targetLang, setTargetLangState] = useState('')
  const [conversationLanguages, setConversationLanguagesState] = useState<string[]>([])
  const [oneWay, setOneWay] = useState<OneWayView>({ sources: [], targets: {} })
  const [conversation, setConversation] = useState<ConversationView>({ options: [], startable: false })
  const [session, setSession] = useState<SessionView | null>(null)
  // true while Start waits for the machine check (the button shows the waiting glyph; changing the choices or pressing it again cancels)
  const [waiting, setWaiting] = useState(false)
  const machineStatus = useRef<MachineStatus>('idle')
  // bumped by every Start and every cancel: a wait whose number is no longer current has been cancelled
  const startWait = useRef(0)
  const waitingRef = useRef(false)
  const [refreshResult, setRefreshResult] = useState<ViewResult<unknown> | null>(null)
  const [facts, dispatchFact] = useReducer(chooseSession.micFactsReducer, undefined, chooseSession.initialMicFacts)
  const [stopResult, setStopResult] = useState<ViewResult<StopView> | null>(null)
  const [busy, setBusy] = useState<SetupOperation | null>(null)

  // A different microphone or direction ends the facts that were about the old one (the table in choose_session/services.ts).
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
  // A different mode or language ends the facts that were about the old choice.
  const choose = useCallback(
    (next: Partial<typeof selectionRef.current>) => {
      const previous = selectionRef.current
      const merged = { ...previous, ...next }
      selectionRef.current = merged
      setModeState(merged.mode)
      setSourceLangState(merged.sourceLang)
      setTargetLangState(merged.targetLang)
      setConversationLanguagesState(merged.conversationLanguages)
      cancelStart()
      dispatchFact({ type: 'direction_changed' })
    },
    [cancelStart],
  )

  const setMode = useCallback((next: string) => {
    if (next === 'one_way' || next === 'conversation') choose({ mode: next })
  }, [choose])

  // The language heard changes: its targets are other ones. Subtitles only stays subtitles only. A translation keeps its target when
  // the new language can be translated to it; otherwise the first translation, and only when there is none, subtitles only. (The target
  // of a translation is never "the language heard": that would silently turn the translation into subtitles only.)
  const setSourceLang = useCallback(
    (next: string) => {
      const previous = selectionRef.current
      const targets = oneWay.targets[next] ?? []
      const wasSubtitlesOnly = previous.targetLang === previous.sourceLang
      const translations = targets.filter((o) => !o.subtitlesOnly)
      const target = wasSubtitlesOnly
        ? (targets.find((o) => o.subtitlesOnly)?.code ?? '')
        : (translations.find((o) => o.code === previous.targetLang) ?? translations[0] ?? targets[0])?.code ?? ''
      choose({ sourceLang: next, targetLang: target })
    },
    [choose, oneWay],
  )
  const setTargetLang = useCallback((next: string) => choose({ targetLang: next }), [choose])

  // A language of the conversation is added or taken away; the logic tier says what is still allowed.
  const toggleConversationLanguage = useCallback(
    (code: string) => {
      const current = selectionRef.current.conversationLanguages
      const next = current.includes(code) ? current.filter((c) => c !== code) : [...current, code]
      choose({ conversationLanguages: next })
      setConversation(chooseSession.evaluateConversation(next))
    },
    [choose, chooseSession],
  )

  const prepare = useCallback(async () => {
    setBusy('prepare')
    const result = await chooseSession.prepare()
    if (!alive.current) return
    setSetup(result)
    if (result.kind === 'ok') {
      setDevices(result.view.devices)
      setDeviceIdState(result.view.selectedDeviceId)
      deviceIdRef.current = result.view.selectedDeviceId
      selectionRef.current = {
        mode: result.view.selectedMode,
        sourceLang: result.view.selectedSourceLang,
        targetLang: result.view.selectedTargetLang,
        conversationLanguages: result.view.selectedConversationLanguages,
      }
      setModeState(result.view.selectedMode)
      setSourceLangState(result.view.selectedSourceLang)
      setTargetLangState(result.view.selectedTargetLang)
      setConversationLanguagesState(result.view.selectedConversationLanguages)
      setOneWay(result.view.oneWay)
      setConversation(result.view.conversation)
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
    async (selection: StartDraft) => {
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
    const selection: StartDraft = { deviceId, ...selectionRef.current }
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
  }, [checkMachine, deviceId, startNow])

  const stop = useCallback(async () => {
    setBusy('stop')
    dispatchFact({ type: 'stop_begun' })
    const result = await chooseSession.stop()
    if (!alive.current) return
    setStopResult(result)
    setBusy(null)
  }, [chooseSession])

  const openPacks = useCallback(() => {
    goTo(PAGE_KEYS.settings, PAGE_SECTIONS.settingsAdvanced)
  }, [goTo])

  useEffect(() => {
    alive.current = true
    const unsubscribeSession = chooseSession.subscribeSession(setSession)
    const unsubscribeMachine = checkMachine.subscribeState((view) => {
      machineStatus.current = view.status
    })
    // The set of installed packs changed (the packs screen added or removed one): show the new languages at once.
    const unsubscribeLanguages = chooseSession.subscribeLanguages((next: LanguageListView) => {
      if (!alive.current) return
      setSetup((previous) =>
        previous === null || previous.kind !== 'ok'
          ? previous
          : { kind: 'ok', view: { ...previous.view, oneWay: next.oneWay, noLanguageText: next.noLanguageText, conversationAvailable: next.conversationAvailable } },
      )
      setOneWay(next.oneWay)
      const current = selectionRef.current
      const targets = next.oneWay.targets[current.sourceLang] ?? []
      if (!targets.some((o) => o.code === current.targetLang)) {
        const source = next.oneWay.sources[0]?.code ?? ''
        choose({ sourceLang: source, targetLang: next.oneWay.targets[source]?.[0]?.code ?? '' })
      }
      setConversation(chooseSession.evaluateConversation(selectionRef.current.conversationLanguages))
    })
    void prepare()
    return () => {
      alive.current = false
      unsubscribeSession()
      unsubscribeMachine()
      unsubscribeLanguages()
    }
  }, [chooseSession, checkMachine, prepare, choose])

  const micBlocked = setup !== null && setup.kind === 'ok' ? setup.view.micBlocked : null
  const micIssue = useMemo(() => chooseSession.micIssueOf(facts, micBlocked), [chooseSession, facts, micBlocked])
  const probeResult = chooseSession.probeNoticeOf(facts)
  const startRefusal = chooseSession.startNoticeOf(facts)

  return {
    setup,
    devices,
    deviceId,
    setDeviceId,
    mode,
    setMode,
    sourceLang,
    setSourceLang,
    targetLang,
    setTargetLang,
    conversationLanguages,
    toggleConversationLanguage,
    oneWay,
    conversation,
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
