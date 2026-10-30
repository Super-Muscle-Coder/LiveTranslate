import { Page, Stack, StatusBadge, ThemeScope } from '../../../kit'
import { BoardStatus, ConnectionWarning, SettingsNotice, SubtitleBoard, displayOf } from '../../shared/SubtitleBoard'
import { useSubtitleView } from '../subtitle_view/use_subtitle_view'

// The subtitles-only window: nothing but the subtitles (and a status line), for a second screen or screen sharing.
export function SubtitlesOnlyPage() {
  const { board, connection, settings, recordsText, reloadSettings } = useSubtitleView()
  const display = displayOf(settings)
  return (
    <ThemeScope theme={display.theme} fill>
      <Page wide>
        <Stack gap="md">
          <ConnectionWarning connection={connection} />
          {board === null ? null : <BoardStatus board={board} />}
          {recordsText ? (
            <Stack gap="sm" direction="row">
              <StatusBadge label="Đang ghi chữ để đo" tone="warning" />
            </Stack>
          ) : null}
          <SubtitleBoard board={board} display={display} />
          <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
        </Stack>
      </Page>
    </ThemeScope>
  )
}
