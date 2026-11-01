// ===WCA-CHECKPOINT-START===
// workflow: show_subtitles
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-01#U006c
// last_updated_at: 2026-10-25T09:00:00+07:00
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
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: show_subtitles-EV-001
//     content: >
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: show_subtitles.test 30 (assembly
//       Q2, 11 notice codes, replay, memory limit, ack rules, window), contract conformance 3, shared frames conformance 5
//       (stream_message, display_item, session_notice, notice_code against the YAML). Bite: replay guard, locked line,
//       UTF-16 cut, missing notice code, wrong session id in the ack.
//   - id: show_subtitles-EV-002
//     content: >
//       Real engine: page subtitles_only S1 (opened by the button of subtitle_view S2): the board subscribed on the real
//       connection and showed the empty state and phase "Chưa có phiên"; the reconnecting warning appeared when the engine
//       was stopped. NOT observed: any real display_item, any ui_rendered (no session was possible: no calibration
//       clips). The paint-then-acknowledge order is proved only in jsdom (manual animation-frame clock) and in Main.
//
// NOTES:
//   - A new session does not clear earlier lines (they scroll away by max_lines); the screen offers clear().
//   - The pop-up is opened without "noopener" (see scaffold_ui createWindowOpener) so that a blocked pop-up is detected.
// ===WCA-CHECKPOINT-END===
import { INPUT_FORMAT_CODE } from '../../shared/results'
import type { InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { FrameItem, FrameNotice, StreamFrame } from '../../shared/frames'
import type { ShowSubtitlesAdapters } from './adapters'
import type { ShowSubtitlesConfigs } from './configs'
import type { AckView, OpenWindowView, PaintTarget, PhaseName, SubtitleBoardView, SubtitleLineView } from './entities'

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
}

export function createShowSubtitlesServices(adapters: ShowSubtitlesAdapters, cfg: ShowSubtitlesConfigs, messages: ResultMessages) {
  let lines: LineState[] = []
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
  const listeners = new Set<(view: SubtitleBoardView) => void>()

  function lineViewOf(line: LineState): SubtitleLineView {
    const chars = Array.from(line.sourceText)
    const stable = Math.min(line.stableChars, chars.length)
    return {
      key: line.key,
      sourceStable: chars.slice(0, stable).join(''),
      sourceTentative: chars.slice(stable).join(''),
      sourceFinal: line.sourceFinal,
      translation: line.translation,
      sourceLang: line.sourceLang,
      translationLang: line.translationLang,
    }
  }

  function buildView(): SubtitleBoardView {
    return {
      lines: lines.slice(-cfg.visibleLines).map(lineViewOf),
      phase,
      phaseText: cfg.phaseTexts[phase],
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

  function lineFor(item: FrameItem): LineState {
    const key = `${item.session_id}:${item.segment_id}`
    const existing = lines.find((l) => l.key === key)
    if (existing !== undefined) return existing
    const created: LineState = {
      key,
      sessionId: item.session_id,
      segmentId: item.segment_id,
      sourceText: '',
      stableChars: 0,
      sourceFinal: false,
      sourceLang: item.language,
      translation: null,
      translationLang: null,
    }
    lines.push(created)
    if (lines.length > cfg.maxLinesInMemory) lines = lines.slice(lines.length - cfg.maxLinesInMemory)
    return created
  }

  function applyItem(item: FrameItem): void {
    const line = lineFor(item)
    switch (item.kind) {
      case 'source_partial':
        if (line.sourceFinal) return // locked by source_final; a late partial changes nothing
        speechCount += 1
        line.sourceText = item.text
        line.stableChars = item.stable_prefix_chars ?? 0
        line.sourceLang = item.language
        break
      case 'source_final':
        speechCount += 1
        line.sourceText = item.text
        line.stableChars = Array.from(item.text).length
        line.sourceFinal = true
        line.sourceLang = item.language
        break
      case 'translation':
        line.translation = item.text
        line.translationLang = item.language
        break
    }
    if (phase !== 'running' && item.session_id !== endedSessionId) phase = 'running'
  }

  function applyNotice(notice: FrameNotice): void {
    const entry = cfg.notices[notice.code]
    noticeText = entry.text
    noticeSeverity = entry.severity
    noticeGuide = entry.guide === 'mic_permission' ? messages.guides.micPermission : null
    if (notice.code === 'mic_silent' || notice.code === 'mic_lost') micTrouble = { text: entry.text, guide: noticeGuide }
    else if (notice.code === 'mic_recovered') micTrouble = null
    if (notice.code === 'low_quality_microphone') lowQuality = entry.text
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

  function handleFrame(frame: StreamFrame): void {
    if (frame.seq <= lastSeq) return // a replay after reconnecting
    lastSeq = frame.seq
    if (frame.channel === 'subtitle' && frame.subtitle !== null) {
      applyItem(frame.subtitle)
      paintTarget = { seq: frame.seq, sessionId: frame.subtitle.session_id }
    } else if (frame.channel === 'notice' && frame.notice !== null) {
      applyNotice(frame.notice)
      paintTarget = { seq: frame.seq, sessionId: frame.notice.session_id }
    } else {
      return // a frame without the part its channel promises: nothing to show
    }
    emit()
  }

  // Listening starts here and lasts for the life of the page (see EXP-001).
  adapters.subscribeFrames(handleFrame)

  return {
    subscribe(listener: (view: SubtitleBoardView) => void): () => void {
      listeners.add(listener)
      listener(buildView())
      return () => {
        listeners.delete(listener)
      }
    },

    // Forgets the lines and the notice; keeps the phase and the paint target (frames already seen stay "seen").
    clear(): ViewResult<SubtitleBoardView> {
      lines = []
      noticeText = null
      noticeSeverity = null
      noticeGuide = null
      emit()
      return { kind: 'ok', view: buildView() }
    },

    // The screen reports that it painted everything up to `seq`.
    acknowledgeRendered(seq: number, sessionId: string): ViewResult<AckView> {
      return { kind: 'ok', view: { sent: adapters.acknowledgeRender(seq, sessionId) } }
    },

    openSubtitlesOnlyWindow(): ViewResult<OpenWindowView> {
      const opened = adapters.openSubtitlesOnlyWindow()
      return { kind: 'ok', view: { opened, message: opened ? null : cfg.windowBlockedText } }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type ShowSubtitlesServices = ReturnType<typeof createShowSubtitlesServices>
