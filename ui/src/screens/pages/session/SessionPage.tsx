import { useEffect, useRef, useState } from 'react'
import { Alert, Button, Heading, HintLine, IconButton, LevelMeter, Notice, Panel, ProgressNote, RecordButton, Select, Stack, StatusLive } from '../../../kit'
import type { IconName } from '../../../kit'
import type { MachineView } from '../../../logic/workflows/check_machine_ui/routers'
import type { GuideContent, ProbeView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import type { OpenWindowView, ViewResult as WindowViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../../assert_never'
import { useScreenSettings } from '../../layer_settings'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS } from '../../page_keys'
import { MicBlockedAlert } from '../../shared/MicBlockedAlert'
import { OperationNotice } from '../../shared/OperationNotice'
import { SettingsNotice, SubtitleBoard, displayOf, noticeTone } from '../../shared/SubtitleBoard'
import type { SubtitleBoardView } from '../../../logic/workflows/show_subtitles/routers'
import type { MicIssue } from './mic_access'
import { recordStateOf } from './record_state'
import { useSession } from './use_session'
import { useSpeechActivity } from './use_speech_activity'

type Setup = ReturnType<typeof useSession>['setup']

// Said to assistive technology only (nothing is drawn): the state of the session in words.
const ANNOUNCE = {
  starting: 'Đang khởi động',
  stopped: 'Đã dừng',
} as const

const RECORD_NAMES = {
  starting: 'Bắt đầu (đang khởi động)',
  nosound: 'Dừng (không có tiếng)',
} as const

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

function probeIcon(status: ProbeView['status']): IconName {
  switch (status) {
    case 'ok':
      return 'check'
    case 'digital_silence':
      return 'mic-off'
    case 'too_quiet':
      return 'mic-low'
    case 'open_failed':
      return 'warning'
    default:
      return assertNever(status)
  }
}

// What the probe found, in words, only when somebody has to act on it (the findings of the microphone card are not here); "all is well" is told by the check mark and the bars.
// The ONE card for a microphone that cannot be used, whichever of "Thử micro" and "Bắt đầu" found it (plan U-006d T2).
function MicIssueCard({ issue }: { issue: MicIssue | null }) {
  if (issue === null) return null
  return <MicNotice message={issue.text} tone="warning" guide={issue.guide} />
}

function ProbeBlock({ result, retry }: { result: ViewResult<ProbeView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          {result.view.status === 'ok' ? null : <MicNotice message={result.view.statusText} tone={probeTone(result.view.severity)} guide={result.view.guide} />}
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

// A running session whose microphone gives no sound, or one that ended with a problem: one short sentence with the way out.
// Ordinary notices (ready, stopped, recovered...) are not drawn.
function BoardNotices({ board, probeNote }: { board: SubtitleBoardView | null; probeNote: string | null }) {
  // one line at a time, the most important first: an error, no sound, then a poor microphone (from the session, else from the probe)
  if (board === null) return probeNote === null ? null : <HintLine message={probeNote} />
  if (board.noticeSeverity === 'problem' && board.noticeText !== null) return <MicNotice message={board.noticeText} tone={noticeTone(board.noticeSeverity)} guide={board.noticeGuide} />
  if (board.micTrouble !== null) return <MicNotice message={board.micTrouble.text} tone="warning" guide={board.micTrouble.guide} />
  const hint = board.lowQuality ?? probeNote
  return hint === null ? null : <HintLine message={hint} />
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

// What the session says in words to assistive technology: the progress of Start, the running session, the stop, the probe.
function useAnnouncement(setup: Setup, board: SubtitleBoardView | null): string {
  const running = setup.session?.running === true
  const [stopped, setStopped] = useState(false)
  const wasRunning = useRef(false)
  useEffect(() => {
    if (wasRunning.current && !running) setStopped(true)
    if (running) setStopped(false)
    wasRunning.current = running
  }, [running])
  if (setup.busy === 'start') return ANNOUNCE.starting
  if (running) return board?.micTrouble?.text ?? setup.session?.runningText ?? ''
  if (stopped) return ANNOUNCE.stopped
  if (setup.micIssue !== null) return setup.micIssue.text
  if (setup.probeResult !== null && setup.probeResult.kind === 'ok') return setup.probeResult.view.statusText
  return ''
}

// The bars: while a session runs they show that speech is being recognised (the contract has no live sound level); after
// "Thử micro" they fill to the level that was measured and stay.
function Meter({ setup, speaking }: { setup: Setup; speaking: boolean }) {
  const running = setup.session?.running === true
  const probe = setup.probeFact !== null && setup.probeFact.kind === 'ok' ? setup.probeFact.view : null
  if (!running && probe !== null && probe.levelFraction !== null) {
    return <LevelMeter mode="fill" label="Mức âm của micro" fraction={probe.levelFraction} tone={probe.status === 'ok' ? 'normal' : 'warn'} icon={probeIcon(probe.status)} />
  }
  return <LevelMeter mode="activity" label="Có tiếng nói" active={speaking} />
}

function ControlStrip({ page, board, speaking }: { page: Setup; board: SubtitleBoardView | null; speaking: boolean }) {
  const { isEnabled } = useNavigation()
  const setup = page.setup
  if (setup === null) return <ProgressNote text="Đang đọc danh sách micro và gói ngôn ngữ…" />
  switch (setup.kind) {
    case 'ok': {
      const running = page.session?.running === true
      const working = page.busy !== null
      const fieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
      const noDirection = setup.view.noDirectionText
      const canStart = noDirection === null && page.directionId !== ''
      const state = recordStateOf({ starting: page.busy === 'start', session: page.session, startResult: page.startResult, board })
      return (
        <Stack gap="md">
          <Stack gap="md" direction="row">
            <Select
              id="deviceId"
              label="Chọn micro"
              hideLabel
              grow
              icon="mic"
              options={page.devices.map((d) => ({ value: d.id, label: d.label }))}
              value={page.deviceId}
              onChange={page.setDeviceId}
              disabled={running || working}
              error={fieldErrors.deviceId ?? null}
            />
            <IconButton label="Làm mới danh sách micro" icon="refresh" onPress={() => void page.refreshDevices()} busy={page.busy === 'refresh'} disabled={running || working} />
            <Button label="Thử micro" onPress={() => void page.probe()} busy={page.busy === 'probe'} disabled={running || working} variant="ghost" />
            <Meter setup={page} speaking={speaking} />
            {noDirection === null ? (
              <Select
                id="directionId"
                label="Chọn chiều dịch"
                hideLabel
                grow
                options={setup.view.directions.map((d) => ({ value: d.id, label: d.label }))}
                value={page.directionId}
                onChange={page.setDirectionId}
                disabled={running || working}
                error={fieldErrors.directionId ?? null}
              />
            ) : null}
            <RecordButton
              state={state}
              label={running ? 'Dừng' : 'Bắt đầu'}
              ariaLabel={state === 'starting' || state === 'nosound' ? RECORD_NAMES[state] : undefined}
              onPress={() => void (running ? page.stop() : page.start())}
              disabled={running ? false : !canStart || working}
              busy={page.busy === 'stop'}
            />
          </Stack>
          {noDirection === null ? null : (
            <Stack gap="sm">
              <Notice tone="warning" message={noDirection} />
              {isEnabled(PAGE_KEYS.packs) ? (
                <Stack gap="sm" direction="row">
                  <Button label="Mở trang Gói ngôn ngữ" onPress={page.openPacks} variant="ghost" />
                </Stack>
              ) : null}
            </Stack>
          )}
          <OperationNotice result={page.refreshResult} okMessage={null} retryLabel="Làm mới lại" onRetry={() => void page.refreshDevices()} />
          <MicIssueCard issue={page.micIssue} />
          <ProbeBlock result={page.probeResult} retry={() => void page.probe()} />
          <BoardNotices board={board} probeNote={page.probeFact !== null && page.probeFact.kind === 'ok' ? page.probeFact.view.qualityNote : null} />
          <OperationNotice result={page.startRefusal} okMessage={null} retryLabel="Thử bắt đầu lại" onRetry={() => void page.start()} fieldErrorsShownElsewhere />
          <OperationNotice result={page.stopResult} okMessage={null} retryLabel="Thử dừng lại" onRetry={() => void page.stop()} />
        </Stack>
      )
    }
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
  const { board, settings, recordsText, windowResult, openWindow, clear, reloadSettings } = subtitles
  const { speechActivityHoldMs } = useScreenSettings()
  const running = setup.session?.running === true
  const speaking = useSpeechActivity(board === null ? null : board.speechCount, running, speechActivityHoldMs)
  const announcement = useAnnouncement(setup, board)
  return (
    <>
      <Heading text="Mở phiên" visuallyHidden />
      <MachineWarning machine={setup.machine} retry={() => void setup.retryMachine()} />
      <ControlStrip page={setup} board={board} speaking={speaking} />
      <StatusLive text={announcement} hidden />
      <WindowNotice result={windowResult} retry={openWindow} />
      <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
      <Panel
        id="subtitles"
        title="Phụ đề"
        note={recordsText ? 'Đang ghi chữ để đo' : null}
        actions={
          <>
            <IconButton label="Xóa phụ đề" icon="trash" onPress={clear} disabled={board === null || board.lines.length === 0} />
            <IconButton label="Mở cửa sổ phụ đề lớn" icon="window" onPress={openWindow} />
          </>
        }
      >
        <SubtitleBoard board={board} display={displayOf(settings)} variant="panel" />
      </Panel>
    </>
  )
}
