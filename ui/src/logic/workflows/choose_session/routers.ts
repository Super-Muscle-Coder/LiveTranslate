import type { InputFormatCode, ViewResult } from '../../shared/results'
import type {
  ConversationView,
  DeviceDraft,
  DeviceListView,
  LanguageListView,
  ListenView,
  MicBlocked,
  MicEvent,
  MicFacts,
  MicIssue,
  ProbeFact,
  ProbeView,
  StartFact,
  SessionView,
  SetupView,
  StartDraft,
  StopView,
} from './entities'
import type { ChooseSessionServices } from './services'

const MODES = ['one_way', 'conversation'] as const

export function createChooseSessionRouters(services: ChooseSessionServices, languagePattern: RegExp, maxLanes: number) {
  return {
    // Reads micros, the languages, the running session and the saved choice; gives the whole set-up view.
    prepare(): Promise<ViewResult<SetupView>> {
      return services.prepare()
    },

    // Reads only the running session (used by a page that never lists micros).
    readSession(): Promise<ViewResult<SessionView>> {
      return services.readSession()
    },

    // `selectedDeviceId` is the micro now selected; the answer says which stays selected.
    refreshDevices(selectedDeviceId: string): Promise<ViewResult<DeviceListView>> {
      return services.refreshDevices(selectedDeviceId)
    },

    probe(draft: DeviceDraft): Promise<ViewResult<ProbeView>> {
      return services.probe(draft)
    },

    // The conversation mode for the set of languages being built: which can still be added, and whether the session can start.
    // A code that is not a language code is left out (no call, no error: this only answers a question).
    evaluateConversation(selected: readonly string[]): ConversationView {
      return services.evaluateConversation(selected.filter((code) => languagePattern.test(code)))
    },

    start(draft: StartDraft): Promise<ViewResult<SessionView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (!MODES.some((m) => m === draft.mode)) errors.mode = 'not_in_list'
      if (draft.mode === 'one_way') {
        if (draft.sourceLang === '') errors.sourceLang = 'required'
        else if (!languagePattern.test(draft.sourceLang)) errors.sourceLang = 'violates_type_constraint'
        if (draft.targetLang === '') errors.targetLang = 'required'
        else if (!languagePattern.test(draft.targetLang)) errors.targetLang = 'violates_type_constraint'
      }
      if (draft.mode === 'conversation') {
        if (draft.conversationLanguages.length === 0) errors.conversationLanguages = 'required'
        else if (draft.conversationLanguages.length > maxLanes || draft.conversationLanguages.some((c) => !languagePattern.test(c))) {
          errors.conversationLanguages = 'violates_type_constraint'
        }
      }
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.start(draft)
    },

    // The language to hear (the id the session view gave it), or null for none.
    setActiveLane(laneId: number | null): Promise<ViewResult<ListenView>> {
      if (laneId !== null && (!Number.isInteger(laneId) || laneId < 1)) return Promise.resolve(services.rejectInput({ laneId: 'violates_type_constraint' }))
      return services.setActiveLane(laneId)
    },

    // The button of a language was pressed: hear it, or stop hearing it when it is the one heard. Not ready = nothing happens.
    pressLane(laneId: number): Promise<ViewResult<ListenView>> {
      if (!Number.isInteger(laneId) || laneId < 1) return Promise.resolve(services.rejectInput({ laneId: 'violates_type_constraint' }))
      return services.pressLane(laneId)
    },

    // The number key N (1..9) was pressed.
    pressPosition(position: number): Promise<ViewResult<ListenView>> {
      if (!Number.isInteger(position) || position < 1) return Promise.resolve(services.rejectInput({ position: 'violates_type_constraint' }))
      return services.pressPosition(position)
    },

    // The Space key was pressed: the next language that is ready.
    pressNext(): Promise<ViewResult<ListenView>> {
      return services.pressNext()
    },

    stop(): Promise<ViewResult<StopView>> {
      return services.stop()
    },

    // Pure rules of the set-up page, no call to the engine.
    initialMicFacts(): MicFacts {
      return services.initialMicFacts()
    },
    micFactsReducer(facts: MicFacts, event: MicEvent): MicFacts {
      return services.micFactsReducer(facts, event)
    },
    micIssueOf(facts: MicFacts, blocked: MicBlocked | null): MicIssue | null {
      return services.micIssueOf(facts, blocked)
    },
    probeNoticeOf(facts: MicFacts): ProbeFact {
      return services.probeNoticeOf(facts)
    },
    startNoticeOf(facts: MicFacts): StartFact {
      return services.startNoticeOf(facts)
    },
    sessionStartMs(sessionId: string): number | null {
      return services.sessionStartMs(sessionId)
    },
    formatElapsed(elapsedMs: number): string {
      return services.formatElapsed(elapsedMs)
    },

    // The listener hears the languages again whenever the set of installed packs changed. Returns the unsubscribe function.
    subscribeLanguages(listener: (view: LanguageListView) => void): () => void {
      return services.subscribeLanguages(listener)
    },

    // The listener is called at once with the current view, then on every change. Returns the unsubscribe function.
    subscribeSession(listener: (view: SessionView) => void): () => void {
      return services.subscribeSession(listener)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ChooseSessionRouters = ReturnType<typeof createChooseSessionRouters>
export type { GuideContent, ViewResult } from '../../shared/results'
export type {
  ConversationOptionView,
  ConversationView,
  DeviceDraft,
  DeviceListView,
  DeviceOptionView,
  LanguageListView,
  LanguageOptionView,
  ListenOptionView,
  ListenView,
  MicBlocked,
  MicEvent,
  MicFacts,
  MicIssue,
  OneWayView,
  ProbeFact,
  ProbeSeverity,
  ProbeView,
  SessionMode,
  SessionView,
  SetupView,
  StartDraft,
  StartFact,
  StopView,
  TargetOptionView,
} from './entities'
