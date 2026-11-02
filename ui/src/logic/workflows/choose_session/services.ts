// ===WCA-CHECKPOINT-START===
// workflow: choose_session
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-02#U006d
// last_updated_at: 2026-10-25T09:00:00+07:00
//
// EXPERIENCES:
//   - id: choose_session-EXP-001
//     content: >
//       Directions are derived from the installed packs, never listed in code (CLAUDE.md quy ước 5): every language of
//       an asr pack gives a "subtitles only" direction (same language both sides), plus every direction of an mt pack
//       whose source language an asr pack hears. Packs with integrity 'failed' are ignored. No pivot through a third
//       language is offered (plan Q3). Language names come from Intl.DisplayNames, falling back to the code.
//   - id: choose_session-EXP-002
//     content: >
//       POST /session/start answers 503 ERR_NOT_READY until the machine profile is applied. start() asks the machine
//       workflow (through a port Main fills) to apply it and tries once more (notReadyRetries in Configs); if that
//       does not help the user sees the ERR_NOT_READY sentence.
//   - id: choose_session-EXP-003
//     content: >
//       The user's choice is saved (PUT /settings, via the settings port) before the start request, so a start that
//       fails does not lose the choice. The result of saving is ignored: a failed save never blocks a session.
//   - id: choose_session-EXP-005
//     content: >
//       U-003: manage_packs_ui announces "packs changed" through a signal resource (R2). While a screen listens to
//       subscribeDirections, this workflow reads GET /packs again and rebuilds the directions (same rule as prepare()). It
//       does not measure the machine again: a changed pack set may no longer match the machine profile, and the next start
//       answers 503, which the existing retry (ensureProfile, then start again) handles.
//   - id: choose_session-EXP-006
//     content: >
//       SessionView.recordsText says whether the running session writes text to the log (measurement mode). It is known for
//       a session this tab started (log_text of the request); for a session found by GET /session/current the engine does not
//       say, so the measurement_mode setting stands in (it can be wrong if it was changed during the session).
//   - id: choose_session-EXP-004
//     content: >
//       Whether a session is running is read from GET /session/current at prepare(), from POST /session/start and /stop,
//       and from the frame stream (session_ready, source_ended, recognition_failed, translation_failed); a session ended
//       by the engine therefore turns the set-up page back to "can start" without a reload.
//   - id: choose_session-EXP-U006b
//     content: >
//       U-006b A3: the subtitles-only direction label keeps the capital of the language name ("Chỉ phụ đề: Tiếng Anh"), as every other sentence does. The ERR_PACK_MISSING sentence no longer sends the person to import a pack (that page is hidden).
//
//   - id: choose_session-EXP-U006c
//     content: >
//       U-006c S8 (condition C-1 of the U-006b audit): stop() no longer builds "<sentence> N câu đã chốt."; its view text is the
//       plain sentence of the end reason (segmentCountText is gone from configs). The page draws nothing for a stop that worked; the
//       text is only for assistive technology. ProbeView carries `status` (the probe's own verdict) so the page can pick the icon;
//       levelFraction is still clamped to 0..1 here (meterFloorDbfs..0), the bars never get a number outside the range.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: choose_session-EV-001
//     content: >
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: adapters 57 (every label of the six
//       endpoints, implicit 401/500, bodies, what is sent), services 51, contract conformance 23. Bite: 503 retry removed.
//   - id: choose_session-EV-002
//     content: >
//       Real engine, page session_setup: S1 prepare (GET /audio/devices -> 16 real devices, GET /packs -> four directions
//       Tiếng Anh→Tiếng Việt, Tiếng Việt→Tiếng Anh, two "Chỉ phụ đề", GET /session/current, saved direction vi>en
//       selected); S2 POST /audio/probe on the default micro -> -54,7 dBFS, "Micro thu được tiếng bình thường." with a
//       meter; S6 "Bắt đầu" -> POST /session/start 503 ERR_NOT_READY -> machine reassess (404) -> no second start ->
//       "Máy chưa được kiểm tra xong ..." with the choices kept; S9 engine stopped -> "Thử micro" -> unreachable sentence
//       and "Thử micro lại". Screenshots: ui/docs/evidence/session_setup-*.jpg. NOT observed: a started session, stop,
//       the 424 / 422 / 404 answers of start.
//   - id: choose_session-EV-003
//     content: >
//       U-003, 2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. packs_changed 11 tests: directions rebuilt after an add / remove, a start accepts a rebuilt direction, no
//       call when nobody listens, a failed re-read keeps the old directions, the machine is not measured again, recordsText for
//       a started / found / stopped session. Real engine: after adding mt-envit5 through the packs page the set-up page offered four
//       directions, after removing it two.
//   - id: choose_session-EXP-007
//     content: >
//       U-006d: prepare() also gives `micBlocked` (the sentence of open_failed and the permission guide) so the screen can draw ONE
//       card for "the microphone cannot be opened" whether Thử micro or Bắt đầu found it. The engine tells only ERR_DEVICE_UNAVAILABLE,
//       so the sentence says "có thể" for both causes (blocked permission, busy or unplugged); no field was added to the contract.
//
// NOTES:
//   - GET /session/current is also called by connect_engine (U-001); the I1 table listed it only there.
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, sentenceForError, systemRejection } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { StreamFrame } from '../../shared/frames'
import type { ChooseSessionAdapters } from './adapters'
import type { ChooseSessionConfigs } from './configs'
import type {
  AudioDevice,
  DeviceDraft,
  DeviceListView,
  DeviceOptionView,
  Direction,
  DirectionListView,
  DirectionOptionView,
  InstalledPack,
  ProbeView,
  SessionRequest,
  SessionView,
  SetupView,
  StartDraft,
  StopView,
} from './entities'

export function createChooseSessionServices(adapters: ChooseSessionAdapters, cfg: ChooseSessionConfigs, messages: ResultMessages) {
  const numbers = new Intl.NumberFormat(cfg.displayLocale, {
    minimumFractionDigits: cfg.numberFractionDigits,
    maximumFractionDigits: cfg.numberFractionDigits,
  })
  let languageNames: Intl.DisplayNames | null = null
  try {
    languageNames = new Intl.DisplayNames([cfg.displayLocale], { type: 'language' })
  } catch {
    languageNames = null // a runtime without display names: codes are shown
  }

  let devices: AudioDevice[] = []
  let directionOptions: DirectionOptionView[] = []
  let measurementMode = false
  let currentSessionId: string | null = null
  let currentText: string | null = null
  let currentRecordsText = false
  const directionListeners = new Set<(view: DirectionListView) => void>()
  const sessionListeners = new Set<(view: SessionView) => void>()

  // ---- presentation helpers ----

  function languageName(code: string): string {
    let name: string | undefined
    try {
      name = languageNames?.of(code)
    } catch {
      name = undefined
    }
    const shown = name === undefined || name === code ? code : name
    return shown.charAt(0).toLocaleUpperCase(cfg.displayLocale) + shown.slice(1)
  }

  function directionText(d: Direction): string {
    return d.source_lang === d.target_lang
      ? `${cfg.subtitlesOnlyLabel}: ${languageName(d.source_lang)}`
      : `${languageName(d.source_lang)} ${cfg.arrow} ${languageName(d.target_lang)}`
  }

  const directionId = (d: Direction): string => `${d.source_lang}>${d.target_lang}`
  const deviceId = (d: AudioDevice): string => `${d.host_api}${cfg.deviceIdSeparator}${d.name}`

  function deviceOptions(): DeviceOptionView[] {
    return [
      { id: cfg.defaultDeviceId, label: cfg.defaultDeviceLabel },
      ...devices.map((d) => ({ id: deviceId(d), label: `${d.name} (${d.host_api})` })),
    ]
  }

  // The directions the installed packs make possible (plan Q3).
  function directionsOf(packs: InstalledPack[]): DirectionOptionView[] {
    const usable = packs.filter((p) => p.integrity !== 'failed')
    const heard: string[] = []
    for (const p of usable) {
      if (p.kind !== 'asr') continue
      for (const lang of p.languages) if (!heard.includes(lang)) heard.push(lang)
    }
    const found: Direction[] = []
    const add = (d: Direction) => {
      if (!found.some((f) => f.source_lang === d.source_lang && f.target_lang === d.target_lang)) found.push(d)
    }
    for (const p of usable) {
      if (p.kind !== 'mt') continue
      for (const d of p.directions) if (d.source_lang !== d.target_lang && heard.includes(d.source_lang)) add(d)
    }
    for (const lang of heard) add({ source_lang: lang, target_lang: lang })
    return found.map((d) => ({
      id: directionId(d),
      label: directionText(d),
      sourceLang: d.source_lang,
      targetLang: d.target_lang,
      subtitlesOnly: d.source_lang === d.target_lang,
    }))
  }

  function resolveDevice(id: string): { name: string | null; hostApi: string | null } | null {
    if (id === cfg.defaultDeviceId) return { name: null, hostApi: null }
    const hit = devices.find((d) => deviceId(d) === id)
    return hit === undefined ? null : { name: hit.name, hostApi: hit.host_api }
  }

  function sessionView(): SessionView {
    const running = currentSessionId !== null
    return {
      running,
      recordsText: running && currentRecordsText,
      runningText: running ? (currentText ?? cfg.runningText) : null,
      canStart: !running,
      canStop: running,
    }
  }

  function emitSession(): void {
    const view = sessionView()
    for (const listener of sessionListeners) listener(view)
  }

  function setRunning(sessionId: string, text: string | null, recordsText: boolean): void {
    currentSessionId = sessionId
    currentText = text
    currentRecordsText = recordsText
    emitSession()
  }

  function setStopped(): void {
    currentSessionId = null
    currentText = null
    currentRecordsText = false
    emitSession()
  }

  // ---- results ----

  function rejected(error: ErrorBody): ViewResult<never> {
    return systemRejection(error, sentenceForError(error.code, cfg.errorMessages, messages))
  }

  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(r.error)
      case 'unreachable':
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  function rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
    const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
    return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
  }

  // ---- the frame stream tells when the engine ended (or started) a session by itself ----

  // The set of installed packs changed (a pack was added, removed or checked): read it again and rebuild the directions.
  // Only worth a call while a screen listens; prepare() rebuilds them anyway when the set-up screen opens.
  adapters.subscribePacksChanged(() => {
    if (directionListeners.size === 0) return
    void adapters.listPacks().then((packs) => {
      if (packs.kind !== 'ok') return // the old directions stay; the next prepare() shows the failure
      directionOptions = directionsOf(packs.data)
      const view: DirectionListView = {
        directions: directionOptions,
        noDirectionText: directionOptions.length === 0 ? cfg.noDirectionText : null,
      }
      for (const listener of [...directionListeners]) listener(view)
    })
  })

  adapters.subscribeFrames((frame: StreamFrame) => {
    if (frame.notice === null) return
    const effect = cfg.noticeEffects[frame.notice.code]
    if (effect === 'ended') setStopped()
    else if (effect === 'running' && currentSessionId !== frame.notice.session_id) {
      // A session another card started: its direction and log_text are only in GET /session/current.
      const sessionId = frame.notice.session_id
      setRunning(sessionId, currentText, currentRecordsText)
      void adapters.getSessionState().then((state) => {
        if (state.kind !== 'ok' || state.data.current === null || state.data.current.session_id !== sessionId) return
        if (currentSessionId !== sessionId) return
        setRunning(sessionId, `${cfg.runningText}: ${directionText(state.data.current.direction)}`, state.data.current.log_text)
      })
    }
  })

  return {
    // Only the running session, from GET /session/current: what a page that does not list micros needs to know (it never lists
    // micros or packs). The label "Đang ghi chữ để đo" comes from the log_text of that session (plan U-004 H6).
    async readSession(): Promise<ViewResult<SessionView>> {
      const state = await adapters.getSessionState()
      if (state.kind !== 'ok') return failureOf(state)
      if (state.data.active && state.data.current !== null) {
        setRunning(
          state.data.current.session_id,
          `${cfg.runningText}: ${directionText(state.data.current.direction)}`,
          state.data.current.log_text,
        )
      } else setStopped()
      return { kind: 'ok', view: sessionView() }
    },

    async prepare(): Promise<ViewResult<SetupView>> {
      const listed = await adapters.listDevices()
      if (listed.kind !== 'ok') return failureOf(listed)
      const packs = await adapters.listPacks()
      if (packs.kind !== 'ok') return failureOf(packs)
      const state = await adapters.getSessionState()
      if (state.kind !== 'ok') return failureOf(state)
      const saved = await adapters.loadSavedSelection() // null: not readable, the defaults are used

      devices = listed.data
      directionOptions = directionsOf(packs.data)
      measurementMode = saved?.measurementMode ?? false
      if (state.data.active && state.data.current !== null) {
        currentSessionId = state.data.current.session_id
        currentText = `${cfg.runningText}: ${directionText(state.data.current.direction)}`
        currentRecordsText = state.data.current.log_text
      } else {
        currentSessionId = null
        currentText = null
        currentRecordsText = false
      }
      emitSession()

      const options = deviceOptions()
      const savedDevice = saved === null || saved.deviceName === null ? undefined : devices.find((d) => d.name === saved.deviceName && (saved.hostApi === null || d.host_api === saved.hostApi))
      const selectedDeviceId = savedDevice === undefined ? cfg.defaultDeviceId : deviceId(savedDevice)
      const savedDirection = saved === null ? null : `${saved.sourceLang}>${saved.targetLang}`
      const selectedDirectionId =
        directionOptions.find((o) => o.id === savedDirection)?.id ?? directionOptions[0]?.id ?? null
      return {
        kind: 'ok',
        view: {
          devices: options,
          selectedDeviceId,
          directions: directionOptions,
          selectedDirectionId,
          noDirectionText: directionOptions.length === 0 ? cfg.noDirectionText : null,
          probeReminder: cfg.probeReminder,
          micBlocked: { text: cfg.probeTexts.open_failed.text, guide: messages.guides.micPermission },
          session: sessionView(),
        },
      }
    },

    async refreshDevices(selectedId: string): Promise<ViewResult<DeviceListView>> {
      const listed = await adapters.listDevices()
      if (listed.kind !== 'ok') return failureOf(listed)
      devices = listed.data
      const options = deviceOptions()
      return {
        kind: 'ok',
        view: { devices: options, selectedDeviceId: options.some((o) => o.id === selectedId) ? selectedId : cfg.defaultDeviceId },
      }
    },

    async probe(draft: DeviceDraft): Promise<ViewResult<ProbeView>> {
      const device = resolveDevice(draft.deviceId)
      if (device === null) return rejectInput({ deviceId: 'not_in_list' })
      const r = await adapters.probeDevice({ device_name: device.name, host_api: device.hostApi, duration_ms: cfg.probeDurationMs })
      if (r.kind !== 'ok') return failureOf(r)
      const text = cfg.probeTexts[r.data.status]
      const rms = r.data.rms_dbfs
      const fraction = rms === null ? null : Math.min(1, Math.max(0, (rms - cfg.meterFloorDbfs) / (0 - cfg.meterFloorDbfs)))
      return {
        kind: 'ok',
        view: {
          status: r.data.status,
          severity: text.severity,
          statusText: text.text,
          levelFraction: fraction,
          levelText: rms === null ? null : `${numbers.format(rms)} dBFS`,
          qualityNote: r.data.low_quality_bluetooth_suspected ? cfg.bluetoothNote : null,
          guide: cfg.probeGuides[r.data.status] ? messages.guides.micPermission : null,
        },
      }
    },

    async start(draft: StartDraft): Promise<ViewResult<SessionView>> {
      const device = resolveDevice(draft.deviceId)
      const direction = directionOptions.find((o) => o.id === draft.directionId)
      const errors: Record<string, InputFormatCode> = {}
      if (device === null) errors.deviceId = 'not_in_list'
      if (direction === undefined) errors.directionId = 'not_in_list'
      if (device === null || direction === undefined) return rejectInput(errors)

      await adapters.saveSelection({
        sourceLang: direction.sourceLang,
        targetLang: direction.targetLang,
        deviceName: device.name,
        hostApi: device.hostApi,
      })
      const request: SessionRequest = {
        source: {
          kind: 'microphone',
          device_name: device.name,
          host_api: device.hostApi,
          file_path: null,
          realtime_factor: cfg.microphoneRealtimeFactor,
        },
        direction: { source_lang: direction.sourceLang, target_lang: direction.targetLang },
        log_text: measurementMode,
      }
      let r = await adapters.startSession(request)
      let retries = 0
      while (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_READY' && retries < cfg.notReadyRetries) {
        retries += 1
        if (!(await adapters.ensureMachineProfile())) break
        r = await adapters.startSession(request)
      }
      if (r.kind !== 'ok') return failureOf(r)
      setRunning(r.data.session_id, `${cfg.runningText}: ${directionText(r.data.direction)}`, r.data.log_text)
      return { kind: 'ok', view: sessionView() }
    },

    async stop(): Promise<ViewResult<StopView>> {
      if (currentSessionId === null) return { kind: 'ok', view: { text: cfg.stopTexts.user_stop } }
      const r = await adapters.stopSession({ session_id: currentSessionId })
      if (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_FOUND') setStopped() // it is gone already
      if (r.kind !== 'ok') return failureOf(r)
      setStopped()
      return { kind: 'ok', view: { text: cfg.stopTexts[r.data.ended_reason] } }
    },

    subscribeDirections(listener: (view: DirectionListView) => void): () => void {
      directionListeners.add(listener)
      return () => {
        directionListeners.delete(listener)
      }
    },

    subscribeSession(listener: (view: SessionView) => void): () => void {
      sessionListeners.add(listener)
      listener(sessionView())
      return () => {
        sessionListeners.delete(listener)
      }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput,
  }
}

export type ChooseSessionServices = ReturnType<typeof createChooseSessionServices>
