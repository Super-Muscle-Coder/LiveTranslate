import { Button, Heading, Notice, Stack, StatusBadge } from '../../../kit'
import type { OpenWindowView, ViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../../assert_never'
import { OperationNotice } from '../../shared/OperationNotice'
import { BoardStatus, ConnectionWarning, SettingsNotice, SubtitleBoard, displayOf } from '../../shared/SubtitleBoard'
import { useSubtitleView } from './use_subtitle_view'

// The browser may refuse a new window; an opened one needs no message.
function WindowNotice({ result, retry }: { result: ViewResult<OpenWindowView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return result.view.opened || result.view.message === null ? null : <Notice tone="warning" message={result.view.message} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Mở lại cửa sổ" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

export function SubtitleViewPage() {
  const { board, connection, settings, recordsText, windowResult, openWindow, clear, reloadSettings } = useSubtitleView()
  return (
    <>
      <Heading text="Phụ đề" />
      <ConnectionWarning connection={connection} />
      {board === null ? null : <BoardStatus board={board} />}
      {recordsText ? (
        <Stack gap="sm" direction="row">
          <StatusBadge label="Đang ghi chữ để đo" tone="warning" />
        </Stack>
      ) : null}
      <SubtitleBoard board={board} display={displayOf(settings)} />
      <Stack gap="sm" direction="row">
        <Button label="Mở cửa sổ chỉ phụ đề" onPress={openWindow} secondary />
        <Button label="Xóa phụ đề" onPress={clear} secondary disabled={board === null || board.lines.length === 0} />
      </Stack>
      <WindowNotice result={windowResult} retry={openWindow} />
      <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
    </>
  )
}
