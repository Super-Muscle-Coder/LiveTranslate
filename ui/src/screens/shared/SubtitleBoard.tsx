import { Notice, Stack, StatusBadge, SubtitleLine, SubtitleStage, Text, ThemeScope } from '../../kit'
import type { Tone } from '../../kit'
import type { ConnectionView } from '../../logic/workflows/connect_engine/routers'
import type { SettingsView } from '../../logic/workflows/manage_settings_ui/routers'
import type { NoticeSeverity, PhaseName, SubtitleBoardView, ViewResult } from '../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../assert_never'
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

function noticeTone(severity: NoticeSeverity): 'info' | 'warning' | 'danger' {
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

// The status line: phase badge and the latest notice sentence.
export function BoardStatus({ board }: { board: SubtitleBoardView }) {
  return (
    <Stack gap="sm">
      <Stack gap="sm" direction="row">
        <StatusBadge label={board.phaseText} tone={phaseTone(board.phase)} />
      </Stack>
      {board.noticeText === null || board.noticeSeverity === null ? null : (
        <Notice tone={noticeTone(board.noticeSeverity)} message={board.noticeText} />
      )}
      {board.noticeGuide === null ? null : <GuideBlock guide={board.noticeGuide} />}
    </Stack>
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

export function SubtitleBoard({ board, display }: { board: SubtitleBoardView | null; display: Display }) {
  const lines = board === null ? [] : board.lines
  return (
    <Stack gap="sm">
      {lines.length === 0 ? <Text text="Chưa có phụ đề. Hãy bắt đầu một phiên ở trang Chuẩn bị phiên." muted /> : null}
      <ThemeScope theme={display.theme}>
        <SubtitleStage label="Phụ đề" scale={display.fontScale}>
          {lines.map((line) => (
            <SubtitleLine
              key={line.key}
              sourceStable={line.sourceStable}
              sourceTentative={line.sourceTentative}
              translation={line.translation}
              showSource={display.showSourceLine}
              settled={line.sourceFinal}
              sourceLang={line.sourceLang}
              translationLang={line.translationLang}
            />
          ))}
        </SubtitleStage>
      </ThemeScope>
    </Stack>
  )
}
