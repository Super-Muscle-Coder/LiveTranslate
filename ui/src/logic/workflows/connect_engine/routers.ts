import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { AckView, ConnectionView, RenderAckDraft, SessionTranscript, StreamMessage } from './entities'
import type { ConnectEngineServices } from './services'

export function createConnectEngineRouters(services: ConnectEngineServices, sessionIdPattern: RegExp) {
  return {
    connect(): Promise<ViewResult<ConnectionView>> {
      return services.connect()
    },

    // Try again now (skips the wait before the next automatic attempt, or connects again when the connection gave up).
    retryNow(): Promise<ViewResult<ConnectionView>> {
      return services.retryNow()
    },

    disconnect(): ViewResult<ConnectionView> {
      return services.disconnect()
    },

    // The listener is called at once with the current view, then on every change. Returns the unsubscribe function.
    subscribeState(listener: (view: ConnectionView) => void): () => void {
      return services.subscribeState(listener)
    },

    onFrame(listener: (frame: StreamMessage) => void): () => void {
      return services.onFrame(listener)
    },

    // The text of the session from its start, read before every (re)opening of the stream. Returns the unsubscribe function.
    onTranscript(listener: (transcript: SessionTranscript) => void): () => void {
      return services.onTranscript(listener)
    },

    // A screen reports that it has painted frame `seq` of session `sessionId`.
    acknowledgeRender(draft: RenderAckDraft): ViewResult<AckView> {
      const errors: Record<string, InputFormatCode> = {}
      if (!Number.isSafeInteger(draft.seq) || draft.seq < 0) errors.seq = 'not_integer'
      if (draft.sessionId === '') errors.sessionId = 'required'
      else if (!sessionIdPattern.test(draft.sessionId)) errors.sessionId = 'violates_type_constraint'
      if (Object.keys(errors).length > 0) return services.rejectInput(errors)
      return services.acknowledgeRender(draft.seq, draft.sessionId)
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ConnectEngineRouters = ReturnType<typeof createConnectEngineRouters>
export type { ViewResult } from '../../shared/results'
export type {
  AckView,
  ConnectionPhase,
  ConnectionSeverity,
  ConnectionView,
  RenderAckDraft,
  SessionTranscript,
  StreamMessage,
} from './entities'
