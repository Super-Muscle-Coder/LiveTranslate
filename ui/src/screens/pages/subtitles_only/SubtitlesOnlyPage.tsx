import { Page, Stack, ThemeScope } from '../../../kit'
import { BoardStatus, ConnectionWarning, SettingsNotice, SubtitleBoard, displayOf } from '../../shared/SubtitleBoard'
import { useSubtitleView } from '../subtitle_view/use_subtitle_view'

// The subtitles-only window: nothing but the subtitles (and a status line), for a second screen or screen sharing.
export function SubtitlesOnlyPage() {
  const { board, connection, settings, reloadSettings } = useSubtitleView()
  const display = displayOf(settings)
  return (
    <ThemeScope theme={display.theme} fill>
      <Page wide>
        <Stack gap="md">
          <ConnectionWarning connection={connection} />
          {board === null ? null : <BoardStatus board={board} />}
          <SubtitleBoard board={board} display={display} />
          <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
        </Stack>
      </Page>
    </ThemeScope>
  )
}
