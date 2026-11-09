import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { AckView, CopyView, RenderAckDraft, SubtitleBoardView } from './entities'
import type { ShowSubtitlesServices } from './services'

export function createShowSubtitlesRouters(services: ShowSubtitlesServices, sessionIdPattern: RegExp, languagePattern: RegExp) {
  return {
    // The listener is called at once with the current board, then on every frame. Returns the unsubscribe function.
    subscribe(listener: (view: SubtitleBoardView) => void): () => void {
      return services.subscribe(listener)
    },

    clear(): ViewResult<SubtitleBoardView> {
      return services.clear()
    },

    // A screen reports that it has PAINTED the board up to frame `seq` of session `sessionId`.
    acknowledgeRendered(draft: RenderAckDraft): ViewResult<AckView> {
      const errors: Record<string, InputFormatCode> = {}
      if (!Number.isSafeInteger(draft.seq) || draft.seq < 0) errors.seq = 'not_integer'
      if (draft.sessionId === '') errors.sessionId = 'required'
      else if (!sessionIdPattern.test(draft.sessionId)) errors.sessionId = 'violates_type_constraint'
      if (Object.keys(errors).length > 0) return services.rejectInput(errors)
      return services.acknowledgeRendered(draft.seq, draft.sessionId)
    },

    // The languages of the running session in the order of its lanes (an empty list or one language = a one-way board). A code that is
    // not a language code is rejected.
    setConversation(languages: readonly string[]): ViewResult<SubtitleBoardView> {
      if (languages.some((code) => !languagePattern.test(code))) return services.rejectInput({ languages: 'violates_type_constraint' })
      return services.setConversation(languages)
    },

    // U-010: with no session running, decides the kind of the board from the saved choice (null = settings unreadable) and the text on it.
    restoreConversation(savedMode: 'one_way' | 'conversation' | null, savedLanguages: readonly string[]): ViewResult<SubtitleBoardView> {
      if (savedLanguages.some((code) => !languagePattern.test(code))) return services.rejectInput({ languages: 'violates_type_constraint' })
      return services.restoreConversation(savedMode, savedLanguages)
    },

    // Copies every settled sentence (and its translation) of the board to the clipboard.
    copyAll(): Promise<ViewResult<CopyView>> {
      return services.copyAll()
    },
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type ShowSubtitlesRouters = ReturnType<typeof createShowSubtitlesRouters>
export type { ViewResult } from '../../shared/results'
export type {
  AckView,
  CopyView,
  NoticeSeverity,
  PaintTarget,
  PhaseName,
  RenderAckDraft,
  SubtitleBoardView,
  SubtitleLineView,
  TranslationRowView,
} from './entities'
