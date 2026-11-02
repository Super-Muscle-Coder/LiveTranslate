import { useEffect, useRef, useState } from 'react'
import { Button, Heading, HintLine, IconButton, LevelMeter, Notice, Panel, ProgressNote, RecordButton, Select, Stack, StatusLive } from '../../../kit'
import type { IconName } from '../../../kit'
import type { GuideContent, ProbeView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import type { CopyView, ViewResult as BoardViewResult } from '../../../logic/workflows/show_subtitles/routers'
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
  preparing: 'Đang chuẩn bị',
  starting: 'Đang khởi động',
  stopped: 'Đã dừng',
} as const

const RECORD_NAMES = {
  preparing: 'Bắt đầu (đang chuẩn bị)',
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
  if (setup.waiting) return ANNOUNCE.preparing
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
      const waiting = page.waiting
      const fieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
      const noDirection = setup.view.noDirectionText
      const canStart = noDirection === null && page.directionId !== ''
      const state = recordStateOf({ starting: page.busy === 'start' || waiting, session: page.session, startResult: page.startResult, board })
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
            <IconButton label="Làm mới danh sách micro" icon="refresh" onPress={() => void page.refreshDevices()} busy={page.busy === 'refresh'} disabled={running || working || waiting} />
            <Button label="Thử micro" onPress={() => void page.probe()} busy={page.busy === 'probe'} disabled={running || working || waiting} variant="ghost" />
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
              label={running || waiting ? 'Dừng' : 'Bắt đầu'}
              ariaLabel={waiting ? RECORD_NAMES.preparing : state === 'starting' || state === 'nosound' ? RECORD_NAMES[state] : undefined}
              onPress={() => (waiting ? page.cancelStart() : void (running ? page.stop() : page.start()))}
              disabled={running || waiting ? false : !canStart || working}
              busy={page.busy === 'stop'}
              interruptible={waiting}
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

// The answer to "Sao chép toàn bộ": a check mark in place of the glyph for a moment, said to assistive technology, or the one short
// refusal sentence. Nothing at all for a press with nothing to copy.
function copyFeedbackOf(result: BoardViewResult<CopyView> | null): { done: boolean; doneText: string; failure: string | null } {
  if (result === null) return { done: false, doneText: '', failure: null }
  switch (result.kind) {
    case 'ok':
      return { done: result.view.copied, doneText: result.view.copied ? (result.view.message ?? '') : '', failure: result.view.copied ? null : result.view.message }
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return { done: false, doneText: '', failure: result.message }
    default:
      return assertNever(result)
  }
}

export function SessionPage() {
  const { setup, subtitles } = useSession()
  const { board, settings, recordsText, copyResult, copyAll, clear, reloadSettings } = subtitles
  const { speechActivityHoldMs } = useScreenSettings()
  const running = setup.session?.running === true
  const speaking = useSpeechActivity(board === null ? null : board.speechCount, running, speechActivityHoldMs)
  const announced = useAnnouncement(setup, board)
  const copied = copyFeedbackOf(copyResult)
  // "Đã sao chép" is said for the moment it is true, then the state of the session again
  const announcement = copied.doneText === '' ? announced : copied.doneText
  const empty = board === null || board.lines.length === 0
  return (
    <>
      <Heading text="Mở phiên" visuallyHidden />
      <ControlStrip page={setup} board={board} speaking={speaking} />
      <StatusLive text={announcement} hidden />
      <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
      {copied.failure === null ? null : <Notice tone="warning" message={copied.failure} />}
      <Panel
        id="subtitles"
        title="Phụ đề"
        note={recordsText ? 'Đang ghi chữ để đo' : null}
        actions={
          <>
            <IconButton label="Sao chép toàn bộ" icon={copied.done ? 'check' : 'copy'} onPress={() => void copyAll()} disabled={empty} />
            <IconButton label="Xóa phụ đề" icon="trash" onPress={clear} disabled={empty} />
          </>
        }
      >
        <SubtitleBoard board={board} display={displayOf(settings)} />
      </Panel>
    </>
  )
}
