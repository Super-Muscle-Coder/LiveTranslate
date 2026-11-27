// Test helper: the real pure rules of choose_session (mic facts, session clock) for fakes of its Routers and for tests of the screens.
// Lives outside screens/ because the screens zone may import only types from Routers (R8).
export { NO_MIC_FACTS, formatElapsed, micFactsReducer, micIssueOf, probeNoticeOf, sessionStartMs, startNoticeOf } from '../logic/workflows/choose_session/services'
export type { MicEvent, MicFacts } from '../logic/workflows/choose_session/entities'
