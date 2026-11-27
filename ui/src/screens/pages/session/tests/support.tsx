// Shared test double for the "Mở phiên" page: every Router the two hooks call, as fakes.
import { act, render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { vi } from 'vitest'
import type { MachineView } from '../../../../logic/workflows/check_machine_ui/routers'
import type { ConnectionView } from '../../../../logic/workflows/connect_engine/routers'
import type { ConversationView, OneWayView, ProbeView, SessionView, SetupView, StopView, ViewResult as ChooseResult } from '../../../../logic/workflows/choose_session/routers'
import type { SettingsView } from '../../../../logic/workflows/manage_settings_ui/routers'
import type { CopyView, SubtitleBoardView, SubtitleLineView, ViewResult } from '../../../../logic/workflows/show_subtitles/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { NO_MIC_FACTS, formatElapsed, micFactsReducer, micIssueOf, probeNoticeOf, sessionStartMs, startNoticeOf } from '../../../../tests/mic_rules_support'
import { ScreenSettingsContext } from '../../../layer_settings'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { NavigationContext } from '../../../navigation_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'

export const SESSION = 's20261025T090000-a1b2'
export const FOLLOW_MS = 10_000
export const GRACE_MS = 3000
export const SPEECH_HOLD_MS = 1200
export const COPY_DONE_MS = 2000
export const COPY_FAILED_MS = 4000
export const SCREEN_SETTINGS = {
  followResumeMs: FOLLOW_MS,
  speechActivityHoldMs: SPEECH_HOLD_MS,
  copyDoneMs: COPY_DONE_MS,
  copyFailedMs: COPY_FAILED_MS,
  connectionLost: { graceMs: GRACE_MS },
}

// A manual animation-frame clock: nothing runs until the test says a frame has passed.
let queue: Map<number, FrameRequestCallback>
let nextId: number
export function stubFrames() {
  queue = new Map()
  nextId = 0
  vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
    nextId += 1
    queue.set(nextId, cb)
    return nextId
  })
  vi.stubGlobal('cancelAnimationFrame', (id: number) => queue.delete(id))
}
export const frame = () =>
  act(() => {
    const due = [...queue.values()]
    queue.clear()
    for (const cb of due) cb(0)
  })
// Applying a board takes one animation frame; acknowledging it takes two more after the commit.
export const paint = async () => {
  await frame()
  await frame()
  await frame()
}

export const idle: SessionView = { running: false, sessionId: null, recordsText: false, runningText: null, stopping: false, listenOptions: [], listeningText: null, sessionLanguages: [], canStart: true, canStop: false }
export const running: SessionView = { running: true, sessionId: 's20261118T090000-a1b2', recordsText: false, runningText: 'Đang chạy: Tiếng Việt → Tiếng Anh', stopping: false, listenOptions: [], listeningText: null, sessionLanguages: [], canStart: false, canStop: true }

// Vietnamese and English both ways (what the packs of the application give).
export const ONE_WAY: OneWayView = {
  sources: [
    { code: 'vi', label: 'Tiếng Việt' },
    { code: 'en', label: 'Tiếng Anh' },
  ],
  targets: {
    vi: [
      { code: 'en', label: 'Tiếng Anh', subtitlesOnly: false },
      { code: 'vi', label: 'Chỉ phụ đề', subtitlesOnly: true },
    ],
    en: [
      { code: 'vi', label: 'Tiếng Việt', subtitlesOnly: false },
      { code: 'en', label: 'Chỉ phụ đề', subtitlesOnly: true },
    ],
  },
}

const NAMES: Record<string, string> = { vi: 'Tiếng Việt', en: 'Tiếng Anh', fr: 'Tiếng Pháp' }
// The conversation view the logic tier would give for a set: vi and en translate both ways, fr translates to nothing.
export function conversationOf(selected: readonly string[], languages: readonly string[] = ['vi', 'en', 'fr']): ConversationView {
  const pairOk = (set: readonly string[]) => set.every((a) => set.every((b) => a === b || (a !== 'fr' && b !== 'fr')))
  return {
    options: languages.map((code) => {
      const isSelected = selected.includes(code)
      const full = !isSelected && selected.length >= 2
      const unreachable = !isSelected && !full && !pairOk([...selected, code])
      return { code, label: NAMES[code] ?? code, selected: isSelected, locked: full || unreachable, lockedReason: unreachable ? 'Chưa có gói dịch giữa các ngôn ngữ này' : null }
    }),
    startable: selected.length === 2 && pairOk(selected),
  }
}

export const setupView = (over: Partial<SetupView> = {}): SetupView => ({
  devices: [
    { id: '', label: 'Micro mặc định của hệ thống' },
    { id: 'WASAPI||USB Mic', label: 'USB Mic (WASAPI)' },
  ],
  selectedDeviceId: '',
  oneWay: ONE_WAY,
  conversation: conversationOf(['vi', 'en']),
  selectedMode: 'one_way',
  selectedSourceLang: 'vi',
  selectedTargetLang: 'en',
  selectedConversationLanguages: ['vi', 'en'],
  noLanguageText: null,
  conversationAvailable: true,
  probeReminder: 'Hãy nói bình thường trong lúc thử.',
  micBlocked: { text: MIC_BLOCKED_TEXT, guide },
  session: idle,
  ...over,
})

export const machineReady: MachineView = { status: 'ready' }
export const machineChecking: MachineView = { status: 'checking' }
export const machineFailed: MachineView = { status: 'failed' }

export const probeView = (over: Partial<ProbeView> = {}): ProbeView => ({
  status: 'ok',
  severity: 'ok',
  statusText: 'Micro thu được tiếng bình thường.',
  levelFraction: 0.66,
  qualityNote: null,
  guide: null,
  ...over,
})

export const guide = {
  title: 'Không mở được micro',
  steps: ['Cài đặt Windows → Quyền riêng tư và bảo mật → Micro.', 'Bật “Cho phép ứng dụng máy tính truy cập micro”.', 'Quay lại đây, bấm Thử micro.', 'Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới.'],
  linkLabel: 'Mở cài đặt quyền micro',
  linkHref: 'ms-settings:privacy-microphone',
}

export const MIC_BLOCKED_TEXT = 'Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra.'

export const sys = (code: string, message: string): ViewResult<never> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })

export const line = (over: Partial<SubtitleLineView> = {}): SubtitleLineView => ({
  key: `${SESSION}:1`,
  sourceStable: 'Xin chào.',
  sourceTentative: '',
  sourceFinal: true,
  translation: 'Hello.',
  sourceLang: 'vi',
  translationLang: 'en',
  startMs: 0,
  languageLabel: null,
  spokenLabel: 'Tiếng Việt',
  translationRows: [{ lang: 'en', label: 'Tiếng Anh', tag: 'EN', text: 'Hello.', order: 1 }],
  ...over,
})

export const board = (over: Partial<SubtitleBoardView> = {}): SubtitleBoardView => ({
  lines: [line()],
  conversation: false,
  phase: 'running',
  phaseText: 'Đang nghe',
  noticeText: null,
  noticeSeverity: null,
  noticeGuide: null,
  micTrouble: null,
  lowQuality: null,
  speechCount: 0,
  paintTarget: { seq: 5, sessionId: SESSION },
  ...over,
})

export const settings = (over: Partial<SettingsView> = {}): SettingsView => ({
  uiLanguage: 'vi',
  readLanguage: null,
  fontScale: 1,
  fontScaleText: '100%',
  theme: 'system',
  showSourceLine: true,
  measurementMode: false,
  canSmaller: true,
  canLarger: true,
  fontControl: { percent: 100, min: 50, max: 300, step: 10, percentScale: 100 },
  timing: { sliderCommitMs: 600, savedNoticeMs: 3000 },
  selection: { sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way', conversationLanguages: [], deviceName: null, hostApi: null, measurementMode: false },
  ...over,
})

export const connection = (over: Partial<ConnectionView> = {}): ConnectionView => ({
  phase: 'open',
  severity: 'ok',
  phaseLabel: 'Đã kết nối',
  statusMessage: null,
  clientIdText: 'x',
  framesReceivedText: '0',
  lastSeqText: '—',
  clockOffsetText: '—',
  roundTripText: '—',
  sessionText: '—',
  violationsText: '0',
  canConnect: false,
  canDisconnect: true,
  ...over,
})

type Fakes = Partial<Record<'prepare' | 'refreshDevices' | 'probe' | 'start' | 'stop', ReturnType<typeof vi.fn>>>

export type MountOptions = {
  fakes?: Fakes
  machine?: MachineView
  session?: SessionView
  ensureProfile?: ReturnType<typeof vi.fn>
  settings?: () => Promise<ViewResult<SettingsView>>
  copy?: () => Promise<ViewResult<CopyView>>
  reassess?: ReturnType<typeof vi.fn>
  connection?: ConnectionView
  native?: Parameters<typeof fakeNativeDialogs>[0]
  settingsEnabled?: boolean
}

// Renders `page` with all Routers of the two screen hooks faked.
export function mountPage(page: ReactElement, opts: MountOptions = {}) {
  const fakes = opts.fakes ?? {}
  let pushBoard: (b: SubtitleBoardView) => void = () => undefined
  const sessionListeners: ((v: SessionView) => void)[] = []
  let pushSettings: (v: SettingsView) => void = () => undefined
  const unsubscribeBoard = vi.fn()
  const chooseSession = {
    prepare: fakes.prepare ?? vi.fn(async () => ({ kind: 'ok', view: setupView() })),
    refreshDevices: fakes.refreshDevices ?? vi.fn(async () => ({ kind: 'ok', view: { devices: setupView().devices, selectedDeviceId: '' } })),
    probe: fakes.probe ?? vi.fn(async () => ({ kind: 'ok', view: probeView() })),
    start: fakes.start ?? vi.fn(async () => ({ kind: 'ok', view: running })),
    stop: fakes.stop ?? vi.fn(async () => ({ kind: 'ok', view: { text: 'Đã dừng phiên. 4 câu đã chốt.' } satisfies StopView })),
    pressLane: vi.fn(async () => ({ kind: 'ok' as const, view: { activeLaneId: null, listeningText: null } })),
    pressPosition: vi.fn(async () => ({ kind: 'ok' as const, view: { activeLaneId: null, listeningText: null } })),
    pressNext: vi.fn(async () => ({ kind: 'ok' as const, view: { activeLaneId: null, listeningText: null } })),
    initialMicFacts: () => NO_MIC_FACTS,
    micFactsReducer,
    micIssueOf,
    probeNoticeOf,
    startNoticeOf,
    sessionStartMs,
    formatElapsed,
    subscribeLanguages: vi.fn(() => () => undefined),
    evaluateConversation: vi.fn((selected: readonly string[]) => conversationOf(selected)),
    subscribeSession: vi.fn((l: (v: SessionView) => void) => {
      sessionListeners.push(l)
      l(opts.session ?? idle)
      return () => undefined
    }),
    readSession: vi.fn(async () => ({ kind: 'ok' as const, view: { running: false, recordsText: false } })),
  }
  const ensureProfile = opts.ensureProfile ?? vi.fn(async () => ({ kind: 'ok', view: machineReady }))
  const machineListeners: ((v: MachineView) => void)[] = []
  const checkMachine = {
    ensureProfile,
    reassess: opts.reassess ?? vi.fn(async () => ({ kind: 'ok', view: machineReady })),
    subscribeState: vi.fn((l: (v: MachineView) => void) => {
      machineListeners.push(l)
      l(opts.machine ?? machineReady)
      return () => undefined
    }),
  }
  const showSubtitles = {
    subscribe: vi.fn((l: (b: SubtitleBoardView) => void) => {
      pushBoard = l
      return unsubscribeBoard
    }),
    acknowledgeRendered: vi.fn(() => ({ kind: 'ok', view: { sent: true } })),
    copyAll: vi.fn(opts.copy ?? (async () => ({ kind: 'ok' as const, view: { copied: true, message: 'Đã sao chép' } }))),
    clear: vi.fn(() => ({ kind: 'ok' as const, view: board({ lines: [] }) })),
    setConversation: vi.fn(() => ({ kind: 'ok' as const, view: board() })),
    restoreConversation: vi.fn(() => ({ kind: 'ok' as const, view: board() })),
  }
  const load = vi.fn(opts.settings ?? (async () => ({ kind: 'ok' as const, view: settings() })))
  const manageSettings = {
    load,
    setReadLanguage: vi.fn(async () => ({ kind: 'ok' as const, view: settings() })),
    subscribe: vi.fn((l: (v: SettingsView) => void) => {
      pushSettings = l
      return () => undefined
    }),
  }
  const connectionListeners: ((c: ConnectionView) => void)[] = []
  const retryNow = vi.fn(async () => ({ kind: 'ok' as const, view: {} }))
  const connectEngine = {
    connect: vi.fn(async () => ({ kind: 'ok' as const, view: {} })),
    retryNow,
    disconnect: vi.fn(),
    subscribeState: vi.fn((l: (c: ConnectionView) => void) => {
      connectionListeners.push(l)
      l(opts.connection ?? connection())
      return () => undefined
    }),
  }
  const native = fakeNativeDialogs(opts.native)
  const goTo = vi.fn()
  const navigation = { goTo, setLeaveGuard: vi.fn(), isEnabled: (key: string) => (key === 'settings' ? (opts.settingsEnabled ?? false) : true), requestedSection: null }
  const exportDiagnostics = {
    exportAndSave: vi.fn(async () => ({ kind: 'ok' as const, view: null })),
    supportText: (recordingText: boolean) => (recordingText ? 'Hỗ trợ: có thể có chữ.' : 'Hỗ trợ: không có chữ.'),
  }
  const managePacks = { autoVerify: vi.fn(async () => undefined) }
  const routers = { chooseSession, checkMachine, managePacks, showSubtitles, manageSettings, connectEngine, exportDiagnostics, nativeDialogs: native.routers, interfaceText: testInterfaceText() } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <ScreenSettingsContext.Provider value={SCREEN_SETTINGS}>
        <NavigationContext.Provider value={navigation}>{page}</NavigationContext.Provider>
      </ScreenSettingsContext.Provider>
    </LogicContext.Provider>,
  )
  return {
    chooseSession: chooseSession as typeof chooseSession & Record<'prepare' | 'refreshDevices' | 'probe' | 'start' | 'stop', ReturnType<typeof vi.fn>>,
    checkMachine,
    managePacks,
    showSubtitles,
    manageSettings,
    load,
    native,
    goTo,
    unsubscribeBoard,
    push: (b: SubtitleBoardView) => act(() => pushBoard(b)),
    pushSession: (v: SessionView) => act(() => sessionListeners.forEach((l) => l(v))),
    pushSettings: (v: SettingsView) => act(() => pushSettings(v)),
    pushConnection: (c: ConnectionView) => act(() => connectionListeners.forEach((l) => l(c))),
    pushMachine: (v: MachineView) => act(() => machineListeners.forEach((l) => l(v))),
    retryNow,
    ...utils,
  }
}

export type { ChooseResult }

