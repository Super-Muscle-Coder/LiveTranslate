import { EmptyState, FollowScroll, Notice, ReadingLog, Stack, StatusBadge, SubtitleLine, SubtitleStage, ThemeScope } from '../../kit'
import type { Tone } from '../../kit'
import type { ConnectionView } from '../../logic/workflows/connect_engine/routers'
import type { SettingsView } from '../../logic/workflows/manage_settings_ui/routers'
import type { NoticeSeverity, PhaseName, SubtitleBoardView, ViewResult } from '../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../assert_never'
import { useScreenSettings } from '../layer_settings'
import { GuideBlock } from './GuideBlock'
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

function phaseTone(phase: PhaseName): Tone {
  switch (phase) {
    case 'waiting':
      return 'neutral'
    case 'running':
      return 'positive'
    case 'ended':
      return 'warning'
    default:
      return assertNever(phase)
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

// The status line of the subtitles-only window: phase badge and the latest notice sentence.
export function BoardStatus({ board }: { board: SubtitleBoardView }) {
  return (
    <Stack gap="sm">
      <Stack gap="sm" direction="row">
        <StatusBadge label={board.phaseText} tone={phaseTone(board.phase)} />
      </Stack>
      <BoardNotice board={board} />
    </Stack>
  )
}

// The latest notice sentence of the board and, when the logic tier gave one, how to fix what it says.
export function BoardNotice({ board }: { board: SubtitleBoardView }) {
  return (
    <>
      {board.noticeText === null || board.noticeSeverity === null ? null : <Notice tone={noticeTone(board.noticeSeverity)} message={board.noticeText} />}
      {board.noticeGuide === null ? null : <GuideBlock guide={board.noticeGuide} />}
    </>
  )
}

// Shown only when the connection to the engine is not open: subtitles cannot arrive then.
export function ConnectionWarning({ connection }: { connection: ConnectionView | null }) {
  if (connection === null || connection.phase === 'open') return null
  const detail = connection.statusMessage === null ? '' : ` ${connection.statusMessage}`
  return <Notice tone="warning" message={`${connection.phaseLabel}.${detail}`} />
}

export function SettingsNotice({ settings, onRetry }: { settings: ViewResult<SettingsView> | null; onRetry: () => void }) {
  return <OperationNotice result={settings} okMessage={null} retryLabel="Đọc cài đặt lại" onRetry={onRetry} />
}

// Changes whenever the newest line changes (a new line, or more text in it): what the follow-scroll watches.
function newestKey(board: SubtitleBoardView | null): string {
  const last = board === null ? undefined : board.lines[board.lines.length - 1]
  if (last === undefined) return ''
  return `${last.key}:${last.sourceStable.length}:${last.sourceTentative.length}:${last.translation === null ? -1 : last.translation.length}`
}

// panel: the body of the Phụ đề panel of the main window (the panel supplies the frame, the theme scope is here);
// window: the subtitles-only window (the page is already inside the theme scope of the window; big type).
export function SubtitleBoard({ board, display, variant }: { board: SubtitleBoardView | null; display: Display; variant: 'panel' | 'window' }) {
  const { followResumeMs } = useScreenSettings()
  const lines = board === null ? [] : board.lines
  const panel = variant === 'panel'
  const settledLines = lines.filter((line) => line.sourceFinal)
  const follow = (
    <FollowScroll label="Các dòng phụ đề" jumpLabel="Câu mới nhất" itemCount={lines.length} changeKey={newestKey(board)} resumeAfterMs={followResumeMs}>
      {lines.length === 0 ? <EmptyState icon="subtitles" /> : null}
      {/* the lines are decoration for screen readers: the log below speaks the settled sentences, once each */}
      <SubtitleStage label="Dòng phụ đề" scale={display.fontScale} size={panel ? 'normal' : 'large'} framed={false} live={false}>
        {lines.map((line, i) => (
          <SubtitleLine
            key={line.key}
            sourceStable={line.sourceStable}
            sourceTentative={line.sourceTentative}
            translation={line.translation}
            showSource={display.showSourceLine}
            settled={line.sourceFinal}
            sourceLang={line.sourceLang}
            translationLang={line.translationLang}
            current={i === lines.length - 1}
            readable={false}
          />
        ))}
      </SubtitleStage>
      <ReadingLog label="Câu đã chốt">
        {settledLines.map((line) => (
          <p key={line.key}>
            {display.showSourceLine || line.translation === null ? <span lang={line.sourceLang}>{line.sourceStable + line.sourceTentative}</span> : null}{' '}
            {line.translation === null ? null : <span lang={line.translationLang ?? undefined}>{line.translation}</span>}
          </p>
        ))}
      </ReadingLog>
    </FollowScroll>
  )
  return panel ? (
    <ThemeScope theme={display.theme} stretch>
      {follow}
    </ThemeScope>
  ) : (
    follow
  )
}
