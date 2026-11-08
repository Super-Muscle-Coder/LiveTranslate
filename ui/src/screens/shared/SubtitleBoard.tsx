import { memo } from 'react'
import { EmptyState, FollowScroll, ReadingLog, SubtitleLine, SubtitleStage, ThemeScope, TurnCard } from '../../kit'
import type { SettingsView } from '../../logic/workflows/manage_settings_ui/routers'
import type { NoticeSeverity, SubtitleBoardView, SubtitleLineView, ViewResult } from '../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../assert_never'
import { useText } from '../i18n'
import { useScreenSettings } from '../layer_settings'
import { OperationNotice } from './OperationNotice'

// How the subtitles look when the settings could not be read (the settings result is shown beside them).
export const FALLBACK_DISPLAY = { fontScale: 1, theme: 'system', showSourceLine: true } as const
type Display = { fontScale: number; theme: 'light' | 'dark' | 'system'; showSourceLine: boolean }

export function displayOf(settings: ViewResult<SettingsView> | null): Display {
  if (settings === null) return FALLBACK_DISPLAY
  switch (settings.kind) {
    case 'ok':
      return { fontScale: settings.view.fontScale, theme: settings.view.theme, showSourceLine: settings.view.showSourceLine }
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return FALLBACK_DISPLAY
    default:
      return assertNever(settings)
  }
}

export function noticeTone(severity: NoticeSeverity): 'info' | 'warning' | 'danger' {
  switch (severity) {
    case 'info':
      return 'info'
    case 'warning':
      return 'warning'
    case 'problem':
      return 'danger'
    default:
      return assertNever(severity)
  }
}

export function SettingsNotice({ settings, onRetry }: { settings: ViewResult<SettingsView> | null; onRetry: () => void }) {
  const { t } = useText()
  return <OperationNotice result={settings} okMessage={null} retryLabel={t('subtitles.reload_settings')} onRetry={onRetry} />
}

// Changes whenever the newest line changes (a new line, or more text in it): what the follow-scroll watches.
function newestKey(board: SubtitleBoardView | null): string {
  const last = board === null ? undefined : board.lines[board.lines.length - 1]
  if (last === undefined) return ''
  return `${last.key}:${last.sourceStable.length}:${last.sourceTentative.length}:${last.translation === null ? -1 : last.translation.length}:${last.translationRows.map((r) => r.text.length).join(',')}`
}

// One line of the session. The logic tier keeps the same line object until the line changes, so memo skips every line that did not:
// a session of thousands of sentences redraws only the sentence being spoken (plan U-006e Việc 3.6).
const BoardLine = memo(function BoardLine({ line, showSource, current }: { line: SubtitleLineView; showSource: boolean; current: boolean }) {
  return (
    <SubtitleLine
      sourceStable={line.sourceStable}
      sourceTentative={line.sourceTentative}
      translation={line.translation}
      showSource={showSource}
      settled={line.sourceFinal}
      sourceLang={line.sourceLang}
      translationLang={line.translationLang}
      current={current}
      readable={false}
      languageLabel={line.languageLabel}
    />
  )
})

// One turn of a conversation (plan U-008): what was said and, under it, each translation that has come. It always shows both, whatever
// the one-way setting "show the source line" says.
const BoardTurn = memo(function BoardTurn({ line, current }: { line: SubtitleLineView; current: boolean }) {
  return (
    <TurnCard
      sourceStable={line.sourceStable}
      sourceTentative={line.sourceTentative}
      sourceLang={line.sourceLang}
      spokenLabel={line.spokenLabel}
      translations={line.translationRows.map((r) => ({ key: r.lang, lang: r.lang, tag: r.tag, label: r.label, text: r.text, order: r.order }))}
      current={current}
      readable={false}
      settled={line.sourceFinal}
    />
  )
})

const ReadLine = memo(function ReadLine({ line, showSource, conversation }: { line: SubtitleLineView; showSource: boolean; conversation: boolean }) {
  if (conversation) {
    // said once, when the sentence is settled: who spoke, what, then each translation with its language
    return (
      <p>
        <span lang={line.sourceLang}>{`${line.spokenLabel === null ? '' : `${line.spokenLabel}: `}${line.sourceStable + line.sourceTentative}`}</span>
        {line.translationRows.map((r) => (
          <span key={r.lang} lang={r.lang}>{` ${r.label}: ${r.text}`}</span>
        ))}
      </p>
    )
  }
  return (
    <p>
      {showSource || line.translation === null ? <span lang={line.sourceLang}>{line.sourceStable + line.sourceTentative}</span> : null}{' '}
      {line.translation === null ? null : <span lang={line.translationLang ?? undefined}>{line.translation}</span>}
    </p>
  )
})

// The body of the Phụ đề panel of the main window (the panel supplies the frame, the theme scope is here). It holds every line of the
// session; the user scrolls back to the first sentence.
export function SubtitleBoard({ board, display }: { board: SubtitleBoardView | null; display: Display }) {
  const { followResumeMs } = useScreenSettings()
  const { t } = useText()
  const lines = board === null ? [] : board.lines
  const conversation = board !== null && board.conversation
  return (
    <ThemeScope theme={display.theme} stretch>
      <FollowScroll label={t('subtitles.lines')} jumpLabel={t('subtitles.newest')} itemCount={lines.length} changeKey={newestKey(board)} resumeAfterMs={followResumeMs}>
        {lines.length === 0 ? <EmptyState icon="subtitles" /> : null}
        {/* the lines are decoration for screen readers: the log below speaks the settled sentences, once each */}
        <SubtitleStage label={t('subtitles.stage')} scale={display.fontScale} size="normal" framed={false} live={false}>
          {lines.map((line, i) =>
            conversation ? (
              <BoardTurn key={line.key} line={line} current={i === lines.length - 1} />
            ) : (
              <BoardLine key={line.key} line={line} showSource={display.showSourceLine} current={i === lines.length - 1} />
            ),
          )}
        </SubtitleStage>
        <ReadingLog label={t('subtitles.settled')}>
          {lines.map((line) => (line.sourceFinal ? <ReadLine key={line.key} line={line} showSource={display.showSourceLine} conversation={conversation} /> : null))}
        </ReadingLog>
      </FollowScroll>
    </ThemeScope>
  )
}
