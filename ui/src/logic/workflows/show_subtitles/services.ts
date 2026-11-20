// ===WCA-CHECKPOINT-START===
// workflow: show_subtitles
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: show_subtitles-EXP-001
//     content: >
//       Services subscribe to the frame source when they are created (once, at start-up in Main) and never unsubscribe,
//       so frames that arrive while no page is mounted (the user is on the set-up page, or the window is still loading)
//       are not lost. Pages only subscribe to the resulting board.
//   - id: show_subtitles-EXP-002
//     content: >
//       Line key = session_id + segment_id (plan Q2). source_partial replaces the tentative text, but a line that already
//       got source_final is locked: a late partial is ignored. translation attaches to the line with the same
//       segment_id and may arrive first (the line is then created with empty source text). A frame whose seq is not
//       above the last processed one is ignored, so a replay after reconnecting never makes a duplicate line.
//   - id: show_subtitles-EXP-003
//     content: >
//       stable_prefix_chars counts characters of the engine's string (code points), so the text is cut with
//       Array.from, not with String.slice (which counts UTF-16 units). The first ever frames of a page opened in the
//       middle of a session can be subtitles without session_ready: a subtitle frame of a session that has not ended
//       moves the phase to 'running'.
//   - id: show_subtitles-EXP-004
//     content: >
//       The board carries paintTarget (highest seq + its session). The screen acknowledges it only after the browser has
//       painted the view (two animation frames after the commit); this workflow only validates and forwards the report.
//   - id: show_subtitles-EXP-U006e
//     content: >
//       U-006e Q1/Q3 (contract 1.3.0). The board holds EVERY line of the session (maxLinesInMemory 20000 is only a ceiling; no visible-lines
//       cut: the panel scrolls). The window opener is gone. A transcript (session_transcript) from the workflow that holds the socket REPLACES
//       the lines (it carries only source_final and translation, seq-ordered) and sets the seq guard to its last_seq; it never counts as
//       speech and never moves the phase. A frame of ANOTHER session than the board shows empties the board first (a new session starts
//       clean; stopping a session keeps its text). clear() remembers, in the tab's sessionStorage, the highest seq cleared for that session
//       ('<session_id>:<seq>'); a transcript drops what is at or below it. copyAll() builds the text from the SETTLED lines only (source_final;
//       never tentative text) and hands it to the clipboard resource. Each line caches its view object, so a board update rebuilds only the
//       line that changed.
//   - id: show_subtitles-EXP-U006c
//     content: >
//       U-006c S3/S4: the board carries micTrouble ({text, guide} from mic_silent / mic_lost until mic_recovered, a new session or the
//       end of a session; clear() keeps it because the microphone is still silent) and speechCount (source_partial / source_final received:
//       a change means somebody is speaking now). Both are the interface tier's own view data built from frames it already received;
//       the contract has no live sound level, so the bars of the session page are a speech indicator, not a loudness.
//   - id: show_subtitles-EXP-U006b
//     content: >
//       U-006b R6: mic_recovered says "Micro đã hoạt động trở lại." - true for both causes (the sound is back after silence, or the device opened again after a loss). The text is in configs.ts.
//
//   - id: logic-workflows-show_subtitles-services-EXP-U007a
//     content: >
//       U-007a: notices and phases are dictionary keys; lane_ready and lane_switched have no text (text null) and leave the board as it was; U-007b gives them a use.
//   - id: show_subtitles-EXP-U007b
//     content: >
//       U-007b D4-D6. Lines are kept in the order the sentences BEGAN: startMs is the smallest stream_ms among the frames of a segment, then
//       segment_id (the final of the language that stopped listening can arrive after the first words of the next one). A transcript holds only
//       finals and translations, so a sentence there begins at its final: the one place the order may differ from the live board (no
//       partial is kept to say better). A line created by a translation has an unknown spoken language until its source comes. languageLabel is set
//       on every line once two spoken languages share the board.
//   - id: show_subtitles-EXP-U008
//     content: >
//       U-008 (replaces the reading language of U-007b: setReadLanguage and pending are gone). The board holds, for each line, translationRows
//       (every translation that came: language name, tag, text, order) in the order of the languages of the session, and spokenLabel. The screen
//       calls setConversation(languages) with the languages of the running session in lane order: two or more = conversation board (cards, and
//       copyAll in the card format '[hh:mm:ss] <language>: <source>' + '→ <language>: <translation>' lines); fewer = the plain board of v1 and
//       the U-007a copy. The flag stays when the session ends. `order` is the place of the language in that list (a language first seen on the
//       board is appended), so a language keeps its colour for the whole session; clear() keeps the order.
//   - id: show_subtitles-EXP-U010
//     content: >
//       U-010: after a page reload with no running session the screen calls restoreConversation(savedMode, savedLanguages). The board is a
//       conversation board when it holds a spoken language, savedMode is 'conversation' and every spoken language is in savedLanguages;
//       else (one-way, unreadable settings = null, a language outside the list, no text) the plain board. Limit: the saved choice is the
//       LAST one of the set-up page, so changing it after a session ended and then reloading follows the new choice.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [show_subtitles-EV-001]
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: show_subtitles.test 30 (assembly
//       Q2, 11 notice codes, replay, memory limit, ack rules, window), contract conformance 3, shared frames conformance 5
//       (stream_message, display_item, session_notice, notice_code against the YAML). Bite: replay guard, locked line,
//       UTF-16 cut, missing notice code, wrong session id in the ack.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [show_subtitles-EV-002]
//       Real engine: page subtitles_only S1 (opened by the button of subtitle_view S2): the board subscribed on the real
//       connection and showed the empty state and phase "Chưa có phiên"; the reconnecting warning appeared when the engine
//       was stopped. NOT observed: any real display_item, any ui_rendered (no session was possible: no calibration
//       clips). The paint-then-acknowledge order is proved only in jsdom (manual animation-frame clock) and in Main.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//
// NOTES:
//   - content: >
//       U-006e: a new session empties the board (by session_id); the screen offers clear() and copyAll(). The subtitles-only window and its opener are gone.
// ===WCA-CHECKPOINT-END===
import { INPUT_FORMAT_CODE } from '../../shared/results'
import type { InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { FrameItem, FrameNotice, FrameTranscript, StreamFrame } from '../../shared/frames'
import type { ShowSubtitlesAdapters } from './adapters'
import type { ShowSubtitlesConfigs } from './configs'
import type { AckView, CopyView, PaintTarget, PhaseName, SubtitleBoardView, SubtitleLineView, TranslationRowView } from './entities'

type LineState = {
  key: string
  sessionId: string
  segmentId: number
  sourceText: string
  stableChars: number
  sourceFinal: boolean
  sourceLang: string
  translation: string | null
  translationLang: string | null
  // every translation that came, by the language it is in (a sentence can be translated into several)
  translations: Map<string, string>
  // when the sentence began: the smallest stream_ms among its frames (a late final or a translation never moves it later)
  startMs: number
  // the view of this line, built on demand and dropped whenever the line changes
  view: SubtitleLineView | null
}

export function createShowSubtitlesServices(adapters: ShowSubtitlesAdapters, cfg: ShowSubtitlesConfigs, messages: ResultMessages) {
  const clearedPattern = new RegExp(`^(${cfg.sessionIdPattern.replace(/^\^|\$$/g, '')}):([0-9]+)$`)
  let lines: LineState[] = []
  let byKey = new Map<string, LineState>()
  // the session whose text the board shows (null until a frame or a transcript says)
  let boardSessionId: string | null = null
  let lastSeq = 0
  let phase: PhaseName = 'waiting'
  let endedSessionId: string | null = null
  let noticeText: string | null = null
  let noticeSeverity: SubtitleBoardView['noticeSeverity'] = null
  let noticeGuide: SubtitleBoardView['noticeGuide'] = null
  let paintTarget: PaintTarget | null = null
  let micTrouble: SubtitleBoardView['micTrouble'] = null
  let speechCount = 0
  let lowQuality: string | null = null
  // U-008: a conversation board (cards; copy in the card format). `languageOrder` holds the languages in the order of the session
  // (set by the screen when the session runs), then any language first seen on the board; a language keeps its place for the session.
  let conversation = false
  let languageOrder: string[] = []
  // true when sentences in more than one language share the board: then each says which language was spoken
  let mixed = false
  const listeners = new Set<(view: SubtitleBoardView) => void>()

  // The place of a language among the languages of the session; a language not known yet is added at the end.
  function orderOf(code: string): number {
    const known = languageOrder.indexOf(code)
    if (known >= 0) return known
    languageOrder = [...languageOrder, code]
    return languageOrder.length - 1
  }

  function lineViewOf(line: LineState): SubtitleLineView {
    if (line.view !== null) return line.view
    const chars = Array.from(line.sourceText)
    const stable = Math.min(line.stableChars, chars.length)
    const translationRows: TranslationRowView[] = [...line.translations]
      .map(([lang, text]) => ({ lang, label: messages.languageName(lang), tag: lang.toUpperCase(), text, order: orderOf(lang) }))
      .sort((x, y) => x.order - y.order)
    line.view = {
      key: line.key,
      sourceStable: chars.slice(0, stable).join(''),
      sourceTentative: chars.slice(stable).join(''),
      sourceFinal: line.sourceFinal,
      translation: line.translation,
      sourceLang: line.sourceLang,
      translationLang: line.translationLang,
      startMs: line.startMs,
      languageLabel: mixed && line.sourceLang !== '' ? messages.languageName(line.sourceLang) : null,
      spokenLabel: line.sourceLang === '' ? null : messages.languageName(line.sourceLang),
      translationRows,
    }
    return line.view
  }

  function buildView(): SubtitleBoardView {
    return {
      lines: lines.map(lineViewOf),
      conversation,
      phase,
      phaseText: messages.text(cfg.phaseTexts[phase]),
      noticeText,
      noticeSeverity,
      noticeGuide,
      micTrouble,
      speechCount,
      lowQuality,
      paintTarget,
    }
  }

  function emit(): void {
    const view = buildView()
    for (const listener of listeners) listener(view)
  }

  function forgetLines(): void {
    lines = []
    byKey = new Map()
    mixed = false
  }

  // Lines are kept in the order the sentences BEGAN (startMs, then segment_id), not in the order frames came: the final of a
  // sentence of the language that stopped listening can arrive after the first words of the next one.
  const before = (a: LineState, b: LineState): boolean => a.startMs < b.startMs || (a.startMs === b.startMs && a.segmentId < b.segmentId)

  function place(line: LineState): void {
    let i = lines.length
    while (i > 0 && before(line, lines[i - 1] as LineState)) i -= 1
    lines.splice(i, 0, line)
  }

  // A language that was not on the board before makes every line say who spoke, so the views are made again.
  function noteLanguage(code: string): void {
    if (mixed) return
    if (lines.some((l) => l.sourceText !== '' && l.sourceLang !== code)) {
      mixed = true
      for (const l of lines) l.view = null
    }
  }

  function lineFor(item: FrameItem): LineState {
    const key = `${item.session_id}:${item.segment_id}`
    const existing = byKey.get(key)
    if (existing !== undefined) {
      if (item.stream_ms < existing.startMs) {
        existing.startMs = item.stream_ms
        lines.splice(lines.indexOf(existing), 1)
        place(existing)
      }
      return existing
    }
    const created: LineState = {
      key,
      sessionId: item.session_id,
      segmentId: item.segment_id,
      sourceText: '',
      stableChars: 0,
      sourceFinal: false,
      // a translation can come first: the language spoken is then not known yet
      sourceLang: item.kind === 'translation' ? '' : item.language,
      translation: null,
      translationLang: null,
      translations: new Map(),
      startMs: item.stream_ms,
      view: null,
    }
    place(created)
    byKey.set(key, created)
    if (lines.length > cfg.maxLinesInMemory) {
      lines = lines.slice(lines.length - cfg.maxLinesInMemory)
      byKey = new Map(lines.map((l) => [l.key, l]))
    }
    return created
  }

  // `live`: the item came on the stream (it counts as speech and may move the phase); a transcript's item does neither.
  function applyItem(item: FrameItem, live: boolean): void {
    const line = lineFor(item)
    switch (item.kind) {
      case 'source_partial':
        if (line.sourceFinal) return // locked by source_final; a late partial changes nothing
        if (live) speechCount += 1
        line.sourceText = item.text
        line.stableChars = item.stable_prefix_chars ?? 0
        line.sourceLang = item.language
        noteLanguage(item.language)
        break
      case 'source_final':
        if (live) speechCount += 1
        line.sourceText = item.text
        line.stableChars = Array.from(item.text).length
        line.sourceFinal = true
        line.sourceLang = item.language
        noteLanguage(item.language)
        break
      case 'translation':
        line.translation = item.text
        line.translationLang = item.language
        line.translations.set(item.language, item.text)
        break
    }
    line.view = null
    if (live && phase !== 'running' && item.session_id !== endedSessionId) phase = 'running'
  }

  function applyNotice(notice: FrameNotice): void {
    const entry = cfg.notices[notice.code]
    if (entry.text === null) return // a notice that says nothing to the person leaves the board as it is
    const sentence = messages.text(entry.text)
    noticeText = sentence
    noticeSeverity = entry.severity
    noticeGuide = entry.guide === 'mic_permission' ? messages.guides.micPermission : null
    if (notice.code === 'mic_silent' || notice.code === 'mic_lost') micTrouble = { text: sentence, guide: noticeGuide }
    else if (notice.code === 'mic_recovered') micTrouble = null
    if (notice.code === 'low_quality_microphone') lowQuality = sentence
    if (entry.effect === 'running') {
      lowQuality = null
      micTrouble = null
      phase = 'running'
      endedSessionId = null
    } else if (entry.effect === 'ended') {
      phase = 'ended'
      lowQuality = null
      micTrouble = null
      endedSessionId = notice.session_id
    }
  }

  // The highest seq that "Xóa phụ đề" removed for `sessionId` (0 when none).
  function clearedUpTo(sessionId: string): number {
    const stored = adapters.readStored(cfg.clearedStoreKey)
    if (stored === null) return 0
    const match = clearedPattern.exec(stored)
    if (match === null || match[1] !== sessionId) return 0
    const seq = Number(match[2])
    return Number.isSafeInteger(seq) ? seq : 0
  }

  function handleFrame(frame: StreamFrame): void {
    if (frame.seq <= lastSeq) return // a replay after reconnecting
    const item = frame.channel === 'subtitle' ? frame.subtitle : null
    const notice = frame.channel === 'notice' ? frame.notice : null
    const sessionId = item !== null ? item.session_id : notice !== null ? notice.session_id : null
    if (sessionId === null) return // a frame without the part its channel promises: nothing to show
    lastSeq = frame.seq
    if (boardSessionId !== sessionId) {
      // another session than the one on the board: its text starts on a clean board
      forgetLines()
      boardSessionId = sessionId
    }
    if (item !== null) applyItem(item, true)
    else if (notice !== null) applyNotice(notice)
    paintTarget = { seq: frame.seq, sessionId }
    emit()
  }

  // The whole text of the session from its start, read when the page opened or the stream came back (see EXP-U006e).
  function handleTranscript(transcript: FrameTranscript): void {
    forgetLines()
    boardSessionId = transcript.session_id
    if (transcript.session_id !== null) {
      const cleared = clearedUpTo(transcript.session_id)
      for (const message of transcript.messages) {
        const item = message.channel === 'subtitle' ? message.subtitle : null
        if (message.seq <= cleared || item === null) continue
        if (item.kind === 'source_partial' || item.session_id !== transcript.session_id) continue
        applyItem(item, false)
      }
    }
    lastSeq = transcript.last_seq
    emit()
  }

  const twoDigits = (n: number): string => String(n).padStart(cfg.copyTimeDigits, '0')

  // 83000 ms -> '00:01:23'
  function clockOf(ms: number): string {
    const total = Math.max(0, Math.floor(ms / cfg.msPerSecond))
    const seconds = total % cfg.secondsPerMinute
    const minutes = Math.floor(total / cfg.secondsPerMinute) % cfg.minutesPerHour
    const hours = Math.floor(total / (cfg.secondsPerMinute * cfg.minutesPerHour))
    return `${twoDigits(hours)}:${twoDigits(minutes)}:${twoDigits(seconds)}`
  }

  // The settled sentences as text. A conversation (plan U-008 3.1): in order of beginning, one block each, blocks apart by a blank line:
  //   [hh:mm:ss] <language spoken>: <source>
  //   → <language>: <translation>      (one line for each translation that came; none = the first line alone)
  // One way (U-007a): the source line, then its translation (a sentence without one is its source line alone).
  function settledText(): string {
    const settled = lines.filter((l) => l.sourceFinal && l.sourceText !== '')
    if (conversation) {
      const blocks = settled.map((l) => {
        const head = `[${clockOf(l.startMs)}]${l.sourceLang === '' ? '' : ` ${messages.languageName(l.sourceLang)}`}${cfg.copyLanguageSeparator}${l.sourceText}`
        const rows = lineViewOf(l).translationRows.map((r) => `${cfg.copyTranslationMark}${r.label}${cfg.copyLanguageSeparator}${r.text}`)
        return [head, ...rows].join(cfg.copyLineBreak)
      })
      return blocks.join(cfg.copyTurnSeparator)
    }
    const translated = settled.some((l) => l.translation !== null)
    const blocks = settled.map((l) => (l.translation === null ? l.sourceText : `${l.sourceText}${cfg.copyLineBreak}${l.translation}`))
    return blocks.join(translated ? cfg.copyBlockSeparatorTranslated : cfg.copyBlockSeparatorPlain)
  }

  // Sets the kind of the board from a list of languages (two or more = conversation); nothing changes when it is already so.
  function applyConversation(languages: readonly string[]): ViewResult<SubtitleBoardView> {
    const next = languages.length >= cfg.minConversationLanguages
    const same = next === conversation && languages.length === languageOrder.length && languages.every((c, i) => languageOrder[i] === c)
    if (!same) {
      conversation = next
      languageOrder = next ? [...languages] : []
      for (const l of lines) l.view = null
      emit()
    }
    return { kind: 'ok', view: buildView() }
  }

  // Listening starts here and lasts for the life of the page (see EXP-001).
  adapters.subscribeFrames(handleFrame)
  adapters.subscribeTranscripts(handleTranscript)

  return {
    subscribe(listener: (view: SubtitleBoardView) => void): () => void {
      listeners.add(listener)
      listener(buildView())
      return () => {
        listeners.delete(listener)
      }
    },

    // Forgets the lines and the notice; keeps the phase and the paint target (frames already seen stay "seen"). What was cleared
    // is remembered for this tab, so loading the transcript again (reload, reconnect) does not bring it back.
    clear(): ViewResult<SubtitleBoardView> {
      if (boardSessionId !== null) adapters.writeStored(cfg.clearedStoreKey, `${boardSessionId}:${lastSeq}`)
      forgetLines()
      noticeText = null
      noticeSeverity = null
      noticeGuide = null
      emit()
      return { kind: 'ok', view: buildView() }
    },

    // The languages of the running session, in the order of its lanes: two or more make the board a conversation board; fewer (a one-way
    // session) make it a plain one. It stays as it is when the session ends, so the text of a conversation keeps its cards.
    setConversation(languages: readonly string[]): ViewResult<SubtitleBoardView> {
      return applyConversation(languages)
    },

    // U-010: no session runs (the page was loaded again after one ended). The board is a conversation board when it holds text, the saved
    // choice of the set-up page says 'conversation', and every language spoken on the board is among the saved conversation languages.
    // Anything else (no text, one-way, a language outside the list) = the plain board. `savedMode` null = the settings could not be read.
    restoreConversation(savedMode: 'one_way' | 'conversation' | null, savedLanguages: readonly string[]): ViewResult<SubtitleBoardView> {
      const spoken = new Set(lines.map((l) => l.sourceLang).filter((code) => code !== ''))
      const isConversation = savedMode === 'conversation' && spoken.size > 0 && [...spoken].every((code) => savedLanguages.includes(code))
      return applyConversation(isConversation ? savedLanguages : [])
    },

    // The screen reports that it painted everything up to `seq`.
    acknowledgeRendered(seq: number, sessionId: string): ViewResult<AckView> {
      return { kind: 'ok', view: { sent: adapters.acknowledgeRender(seq, sessionId) } }
    },

    async copyAll(): Promise<ViewResult<CopyView>> {
      const text = settledText()
      if (text === '') return { kind: 'ok', view: { copied: false, message: null } }
      const copied = await adapters.copyText(text)
      return { kind: 'ok', view: { copied, message: messages.text(copied ? cfg.copyTexts.done : cfg.copyTexts.failed) } }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type ShowSubtitlesServices = ReturnType<typeof createShowSubtitlesServices>
