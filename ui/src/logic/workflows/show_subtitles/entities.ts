// Entities of `show_subtitles`: types only. The frames it receives (stream_message, display_item, session_notice)
// are typed in logic/shared/frames.ts, which is compared with data_schema.yaml v2.8.0 by its own conformance test.

import type { GuideContent } from '../../shared/results'

export type NoticeSeverity = 'info' | 'warning' | 'problem'
// What a notice says about the session: it is (now) running, it ended, or nothing.
export type NoticeEffect = 'running' | 'ended' | 'none'
export type PhaseName = 'waiting' | 'running' | 'ended'

// --- View models (the interface tier's own) ---

export type SubtitleLineView = {
  // session_id + segment_id: stable while the line lives, so a screen can keep one element per line
  key: string
  // The part of the source text that will not change any more, and the part that still can (dimmed on screen).
  sourceStable: string
  sourceTentative: string
  // true once source_final arrived: the line is locked
  sourceFinal: boolean
  // null until the translation arrives (and always null in subtitles-only direction)
  translation: string | null
  sourceLang: string
  translationLang: string | null
  // when the sentence began, in ms from the start of the stream (stream_ms of the first frame of it): the board is ordered by it
  startMs: number
  // the name of the language spoken, to tell who spoke when several languages share the board; null when only one is
  languageLabel: string | null
  // the name of the language spoken (null while it is not known: a translation came before the source)
  spokenLabel: string | null
  // every translation of the sentence that came, in the order of the languages of the session (U-008): what a conversation card draws
  translationRows: TranslationRowView[]
}

// One translation of a sentence. `order` is the place of its language among the languages of the session (the screen takes its colour from it).
export type TranslationRowView = {
  lang: string
  // the name of the language, and its short tag ('VI')
  label: string
  tag: string
  text: string
  order: number
}

export type PaintTarget = {
  // the highest frame seq this view reflects, and the session it belongs to
  seq: number
  sessionId: string
}

export type SubtitleBoardView = {
  lines: SubtitleLineView[]
  // true while the board shows a conversation (two or more languages in the session): sentences are drawn as cards, copied in the card format
  conversation: boolean
  phase: PhaseName
  phaseText: string
  // latest notice sentence (null when none yet); cleared by clear()
  noticeText: string | null
  noticeSeverity: NoticeSeverity | null
  // how to fix what the notice says (plan U-004 L1: mic_silent -> the Windows microphone permission); null when there is none
  noticeGuide: GuideContent | null
  // set from mic_silent / mic_lost until mic_recovered (or a new session or its end): the microphone gives no sound.
  // `text` is the sentence of that notice and stays even when a later notice replaces noticeText.
  micTrouble: { text: string; guide: GuideContent | null } | null
  // counts the source texts (partial or final) received so far: a change means somebody is speaking now
  speechCount: number
  // the sentence of low_quality_microphone while the session runs (cleared when a session starts or ends); null otherwise
  lowQuality: string | null
  // what to acknowledge once this view has been painted; null before any frame
  paintTarget: PaintTarget | null
}

// Raw input of Routers.acknowledgeRendered.
export type RenderAckDraft = {
  seq: number
  sessionId: string
}

export type AckView = { sent: boolean }

// Result of copying every settled sentence: `message` is the sentence to say (done / not possible), or null when there was nothing to copy.
export type CopyView = {
  copied: boolean
  message: string | null
}
