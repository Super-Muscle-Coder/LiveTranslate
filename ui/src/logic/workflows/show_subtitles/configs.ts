// Configs of `show_subtitles`: static data only. Main imports the values (R14).
import type { NoticeCodeName } from '../../shared/frames'
import type { TextKey } from '../../shared/i18n/translator'
import type { NoticeEffect, NoticeSeverity, PhaseName } from './entities'

type NoticeGuideKey = 'mic_permission' | null

export const SHOW_SUBTITLES_CONFIGS = {
  // [CONTRACT] data_schema.yaml v2.8.0 formats.id: 's' + yyyymmddThhmmss + '-' + 4 lowercase hex
  sessionIdPattern: '^s[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$',

  // [UI-ONLY] plan U-006e Việc 3.1: every line of the session is kept in memory (and drawn; the panel scrolls). This limit only stops
  // an endless session from growing without bound; it matches the limit of the engine's transcript (not less than 20000 messages).
  maxLinesInMemory: 20000,
  // [UI-ONLY] plan U-006e Việc 3.3: the highest frame seq that "Xóa phụ đề" removed, for one session (sessionStorage of this tab),
  // as '<session_id>:<seq>'. A reloaded page does not bring back what was cleared.
  clearedStoreKey: 'lt.cleared_upto',
  // [UI-ONLY] plan U-006e Việc 3.5: the text copied. Sentences are separated by a blank line when they have a translation (source line,
  // then translation line), and by a line break in subtitles-only direction.
  copyLineBreak: '\n',
  copyBlockSeparatorTranslated: '\n\n',
  copyBlockSeparatorPlain: '\n',
  // [UI-ONLY] plan U-008 3.1: in a conversation each settled sentence is copied as '[hh:mm:ss] <language spoken>: <source>' and, under it,
  // one '→ <language>: <translation>' for each translation; the cards are separated by a blank line. The time is counted from the start
  // of the stream (stream_ms); hours have at least two digits.
  copyTurnSeparator: '\n\n',
  copyTranslationMark: '→ ',
  // [UI-ONLY] a conversation needs at least this many languages in the session
  minConversationLanguages: 2,
  copyTimeDigits: 2,
  copyLanguageSeparator: ': ',
  msPerSecond: 1000,
  secondsPerMinute: 60,
  minutesPerHour: 60,
  // [CONTRACT] data_schema.yaml v2.8.0 formats.language_code
  languageCodePattern: '^[a-z]{2}$',
  copyTexts: { done: 'copy.done', failed: 'copy.failed' } as Record<'done' | 'failed', TextKey>,

  // [UI-ONLY] one entry for each notice_code (plan U-002 Q7). `effect` is what the notice says about the session.
  // lane_ready and lane_switched say nothing yet (text null): the screen of a conversation session (U-007b) uses them.
  // `text` is a dictionary key.
  notices: {
    lane_ready: { text: null, severity: 'info', effect: 'none', guide: null },
    lane_switched: { text: null, severity: 'info', effect: 'none', guide: null },
    session_ready: { text: 'notice.session_ready', severity: 'info', effect: 'running', guide: null },
    source_ended: { text: 'notice.source_ended', severity: 'info', effect: 'ended', guide: null },
    session_stopped: { text: 'notice.session_stopped', severity: 'info', effect: 'ended', guide: null },
    mic_silent: { text: 'notice.mic_silent', severity: 'warning', effect: 'none', guide: 'mic_permission' },
    mic_lost: { text: 'notice.mic_lost', severity: 'warning', effect: 'none', guide: null },
    mic_recovered: { text: 'notice.mic_recovered', severity: 'info', effect: 'none', guide: null },
    audio_dropped: { text: 'notice.audio_dropped', severity: 'warning', effect: 'none', guide: null },
    low_quality_microphone: { text: 'notice.low_quality_microphone', severity: 'warning', effect: 'none', guide: null },
    partials_paused_overload: { text: 'notice.partials_paused_overload', severity: 'warning', effect: 'none', guide: null },
    mt_fallback_active: { text: 'notice.mt_fallback_active', severity: 'warning', effect: 'none', guide: null },
    recognition_failed: { text: 'notice.recognition_failed', severity: 'problem', effect: 'ended', guide: null },
    translation_failed: { text: 'notice.translation_failed', severity: 'problem', effect: 'ended', guide: null },
  } as Record<NoticeCodeName, { text: TextKey | null; severity: NoticeSeverity; effect: NoticeEffect; guide: NoticeGuideKey }>,

  phaseTexts: { waiting: 'phase.waiting', running: 'phase.running', ended: 'phase.ended' } as Record<PhaseName, TextKey>,
} as const

export type ShowSubtitlesConfigs = typeof SHOW_SUBTITLES_CONFIGS
