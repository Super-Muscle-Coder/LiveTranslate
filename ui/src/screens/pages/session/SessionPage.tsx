import { Alert, Button, Card, CardRow, Heading, LevelMeter, Notice, Panel, ProgressNote, Select, Stack, StatusBadge } from '../../../kit'
import type { MachineView } from '../../../logic/workflows/check_machine_ui/routers'
import type { GuideContent, ProbeView, StopView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import type { OpenWindowView, ViewResult as WindowViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../../assert_never'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS } from '../../page_keys'
import { MicBlockedAlert } from '../../shared/MicBlockedAlert'
import { OperationNotice } from '../../shared/OperationNotice'
import { ConnectionWarning, SettingsNotice, SubtitleBoard, displayOf, noticeTone } from '../../shared/SubtitleBoard'
import type { SubtitleBoardView } from '../../../logic/workflows/show_subtitles/routers'
import { useSession } from './use_session'

type Setup = ReturnType<typeof useSession>['setup']

// A notice about the microphone or the session. With a guide (the Windows permission) it is the warning with the one button.
function MicNotice({ message, tone, guide }: { message: string; tone: 'info' | 'warning' | 'danger' | 'ok'; guide: GuideContent | null }) {
  return guide === null ? <Notice tone={tone} message={message} /> : <MicBlockedAlert guide={guide} message={message} />
}

function probeTone(severity: ProbeView['severity']): 'ok' | 'warning' | 'danger' {
  switch (severity) {
    case 'ok':
      return 'ok'
    case 'warning':
      return 'warning'
    case 'problem':
      return 'danger'
    default:
      return assertNever(severity)
  }
}

function ProbeBlock({ result, retry }: { result: ViewResult<ProbeView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          {result.view.levelFraction === null && result.view.levelText === null ? null : (
            <LevelMeter label="Mức âm của micro" fraction={result.view.levelFraction} valueText={result.view.levelText} />
          )}
          <MicNotice message={result.view.statusText} tone={probeTone(result.view.severity)} guide={result.view.guide} />
          {result.view.qualityNote === null ? null : <Notice tone="warning" message={result.view.qualityNote} />}
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Thử micro lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

// The latest sentence of the running session about the microphone (lost, back, silent...), with its guide when it has one.
function BoardNotices({ board }: { board: SubtitleBoardView | null }) {
  if (board === null || board.noticeText === null || board.noticeSeverity === null) return null
  return <MicNotice message={board.noticeText} tone={noticeTone(board.noticeSeverity)} guide={board.noticeGuide} />
}

function StopNotice({ result, retry }: { result: ViewResult<StopView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return <Notice tone="info" message={result.view.text} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Thử dừng lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

// The browser may refuse a new window; an opened one needs no message.
function WindowNotice({ result, retry }: { result: WindowViewResult<OpenWindowView> | null; retry: () => void }) {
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

// Nothing while the machine is fine (or not yet measured); one warning when it is borderline or below the minimum, or when
// the measurement failed.
function MachineWarning({ machine, retry }: { machine: MachineView | null; retry: () => void }) {
  if (machine === null) return null
  switch (machine.status) {
    case 'idle':
      return null
    case 'checking':
      return <ProgressNote text={machine.progressText ?? ''} />
    case 'ready':
      if (machine.severity !== 'caution' && machine.severity !== 'problem') return null
      return <Alert title={machine.tierText ?? ''} message={machine.adviceTexts.join(' ')} />
    case 'failed':
      return (
        <Alert
          title="Chưa kiểm tra được máy"
          message={machine.failureText ?? ''}
          action={<Button label="Kiểm tra máy lại" onPress={retry} variant="warning" />}
        />
      )
    default:
      return assertNever(machine.status)
  }
}

function MicCard({ page, board }: { page: Setup; board: SubtitleBoardView | null }) {
  const running = page.session?.running === true
  const working = page.busy !== null
  const startFieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
  return (
    <Card id="mic" title="Micro">
      <Stack gap="sm" direction="row">
        <Select
          id="deviceId"
          label="Chọn micro"
          hideLabel
          grow
          options={page.devices.map((d) => ({ value: d.id, label: d.label }))}
          value={page.deviceId}
          onChange={page.setDeviceId}
          disabled={running || working}
          error={startFieldErrors.deviceId ?? null}
        />
        <Button label="Thử micro" onPress={() => void page.probe()} busy={page.busy === 'probe'} disabled={running || working} variant="ghost" />
        <Button
          label="Làm mới danh sách micro"
          icon="refresh"
          iconOnly
          onPress={() => void page.refreshDevices()}
          busy={page.busy === 'refresh'}
          disabled={running || working}
          variant="ghost"
        />
      </Stack>
      <OperationNotice result={page.refreshResult} okMessage={null} retryLabel="Làm mới lại" onRetry={() => void page.refreshDevices()} />
      <ProbeBlock result={page.probeResult} retry={() => void page.probe()} />
      <BoardNotices board={board} />
    </Card>
  )
}

// The one main button, in the same place whatever the state: Start / Starting / Stop.
function MainButton({ page, canStart }: { page: Setup; canStart: boolean }) {
  const running = page.session?.running === true
  if (running) {
    return <Button label="Dừng" icon="stop" onPress={() => void page.stop()} busy={page.busy === 'stop'} variant="stop" />
  }
  return (
    <Button
      label="Bắt đầu"
      busyLabel="Đang khởi động…"
      icon="play"
      onPress={() => void page.start()}
      busy={page.busy === 'start'}
      disabled={!canStart || page.busy !== null}
      variant="primary"
    />
  )
}

function DirectionCard({ page, noDirectionText, directions }: { page: Setup; noDirectionText: string | null; directions: readonly { id: string; label: string }[] }) {
  const { isEnabled } = useNavigation()
  const running = page.session?.running === true
  const working = page.busy !== null
  const startFieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
  const canStart = noDirectionText === null && page.directionId !== ''
  return (
    <Card id="direction" title="Chiều dịch">
      <Stack gap="sm" direction="row">
        {noDirectionText === null ? (
          <Select
            id="directionId"
            label="Chọn chiều dịch"
            hideLabel
            grow
            options={directions.map((d) => ({ value: d.id, label: d.label }))}
            value={page.directionId}
            onChange={page.setDirectionId}
            disabled={running || working}
            error={startFieldErrors.directionId ?? null}
          />
        ) : null}
        <MainButton page={page} canStart={canStart} />
        {running && page.session?.runningText != null ? <StatusBadge label={page.session.runningText} tone="positive" /> : null}
      </Stack>
      {noDirectionText === null ? null : (
        <Stack gap="sm">
          <Notice tone="warning" message={noDirectionText} />
          {isEnabled(PAGE_KEYS.packs) ? (
            <Stack gap="sm" direction="row">
              <Button label="Mở trang Gói ngôn ngữ" onPress={page.openPacks} variant="ghost" />
            </Stack>
          ) : null}
        </Stack>
      )}
      <OperationNotice result={page.startResult} okMessage={null} retryLabel="Thử bắt đầu lại" onRetry={() => void page.start()} fieldErrorsShownElsewhere />
      <StopNotice result={page.stopResult} retry={() => void page.stop()} />
    </Card>
  )
}

function SetupCards({ page, board }: { page: Setup; board: SubtitleBoardView | null }) {
  const setup = page.setup
  if (setup === null) return <ProgressNote text="Đang đọc danh sách micro và gói ngôn ngữ…" />
  switch (setup.kind) {
    case 'ok':
      return (
        <CardRow>
          <MicCard page={page} board={board} />
          <DirectionCard page={page} noDirectionText={setup.view.noDirectionText} directions={setup.view.directions} />
        </CardRow>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={setup} okMessage={null} retryLabel="Thử lại" onRetry={() => void page.prepare()} />
    default:
      return assertNever(setup)
  }
}

export function SessionPage() {
  const { setup, subtitles } = useSession()
  const { board, connection, settings, recordsText, windowResult, openWindow, clear, reloadSettings } = subtitles
  return (
    <>
      <Heading text="Mở phiên" visuallyHidden />
      <ConnectionWarning connection={connection} />
      <MachineWarning machine={setup.machine} retry={() => void setup.retryMachine()} />
      <SetupCards page={setup} board={board} />
      <WindowNotice result={windowResult} retry={openWindow} />
      <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
      <Panel
        id="subtitles"
        title="Phụ đề"
        note={recordsText ? 'Đang ghi chữ để đo' : null}
        actions={
          <>
            <Button label="Xóa phụ đề" onPress={clear} variant="ghost" disabled={board === null || board.lines.length === 0} />
            <Button label="Mở cửa sổ phụ đề lớn" icon="window" iconOnly onPress={openWindow} variant="ghost" />
          </>
        }
      >
        <SubtitleBoard board={board} display={displayOf(settings)} variant="panel" />
      </Panel>
    </>
  )
}
