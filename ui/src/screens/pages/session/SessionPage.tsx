import { useEffect, useRef, useState } from 'react'
import { Button, ChoiceToggles, CompactBar, CompactSlot, DropdownChecklist, Heading, PageKeys, HintLine, IconButton, LevelMeter, Notice, Panel, ProgressNote, RecordButton, SegmentedControl, Select, Stack, StatusLive, Text } from '../../../kit'
import type { IconName } from '../../../kit'
import type { GuideContent, ProbeView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import type { CopyView, ViewResult as BoardViewResult } from '../../../logic/workflows/show_subtitles/routers'
import { assertNever } from '../../assert_never'
import { useText } from '../../i18n'
import type { Translate } from '../../i18n'
import { useScreenSettings } from '../../layer_settings'
import { useNavigation } from '../../navigation_context'
import { PAGE_KEYS } from '../../page_keys'
import { MicBlockedAlert } from '../../shared/MicBlockedAlert'
import { OperationNotice } from '../../shared/OperationNotice'
import { SettingsNotice, SubtitleBoard, displayOf, noticeTone } from '../../shared/SubtitleBoard'
import type { SubtitleBoardView } from '../../../logic/workflows/show_subtitles/routers'
import type { MicIssue } from './mic_access'
import { MIN_CONVERSATION_LANGUAGES, languageSummary, pairSummary } from './language_summary'
import { recordStateOf } from './record_state'
import { SessionClockChip } from './SessionClockChip'
import { useListen } from './use_listen'
import { useStopFocus } from './use_stop_focus'
import { useBoardMode } from './use_board_mode'
import { useSession } from './use_session'
import { useSpeechActivity } from './use_speech_activity'

const MIN_HINT_ID = 'conversation-min-hint'
// [UI-ONLY] a session of more languages than this is written as a list ("VI, EN, RU"), not as one arrow
const MAX_PAIR_CODES = 2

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
  const { t } = useText()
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
      return <OperationNotice result={result} okMessage={null} retryLabel={t('session.retry.probe')} onRetry={retry} />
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
  // a session that ended without Stop being pressed (source ended, microphone lost...): the reason stays beside the settings that opened again
  if (board.phase === 'ended' && board.noticeSeverity === 'warning' && board.noticeText !== null) return <MicNotice message={board.noticeText} tone="warning" guide={board.noticeGuide} />
  const hint = board.lowQuality ?? probeNote
  return hint === null ? null : <HintLine message={hint} />
}

// What the session says in words to assistive technology: the progress of Start, the running session, the stop, the probe.
function useAnnouncement(setup: Setup, board: SubtitleBoardView | null, t: Translate): string {
  const running = setup.session?.running === true
  const [stopped, setStopped] = useState(false)
  const wasRunning = useRef(false)
  useEffect(() => {
    if (wasRunning.current && !running) setStopped(true)
    if (running) setStopped(false)
    wasRunning.current = running
  }, [running])
  if (setup.session?.stopping === true) return t('session.stopping')
  if (setup.waiting) return t('session.announce.preparing')
  if (setup.busy === 'start') return t('session.announce.starting')
  if (running) return board?.micTrouble?.text ?? setup.session?.runningText ?? ''
  if (stopped) return t('session.announce.stopped')
  if (setup.micIssue !== null) return setup.micIssue.text
  if (setup.probeResult !== null && setup.probeResult.kind === 'ok') return setup.probeResult.view.statusText
  return ''
}

// The bars: while a session runs they show that speech is being recognised (the contract has no live sound level); after
// "Thử micro" they fill to the level that was measured and stay.
function Meter({ setup, speaking }: { setup: Setup; speaking: boolean }) {
  const { t } = useText()
  const running = setup.session?.running === true
  const probe = setup.probeFact !== null && setup.probeFact.kind === 'ok' ? setup.probeFact.view : null
  if (!running && probe !== null && probe.levelFraction !== null) {
    return <LevelMeter mode="fill" label={t('session.meter.level')} fraction={probe.levelFraction} tone={probe.status === 'ok' ? 'normal' : 'warn'} icon={probeIcon(probe.status)} />
  }
  return <LevelMeter mode="activity" label={t('session.meter.speech')} active={speaking} />
}

// The languages of the session: the mode (one way or conversation) and what depends on it. The person only chooses languages.
function LanguageChoice({ page, disabled }: { page: Setup; disabled: boolean }) {
  const { t } = useText()
  const fieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
  const targets = page.oneWay.targets[page.sourceLang] ?? []
  const chosenCodes = page.conversation.options.filter((o) => o.selected).map((o) => o.code)
  return (
    <Stack gap="md">
      <SegmentedControl
        label={t('session.mode.aria')}
        options={[
          { value: 'one_way', label: t('session.mode.one_way') },
          { value: 'conversation', label: t('session.mode.conversation') },
        ]}
        hideLabel
        value={page.mode}
        onChange={page.setMode}
        disabled={disabled}
      />
      {page.mode === 'one_way' ? (
        <Stack gap="md" direction="row">
          <Select
            id="sourceLang"
            label={t('session.language.from')}
            hideLabel
            grow
            options={page.oneWay.sources.map((o) => ({ value: o.code, label: o.label }))}
            value={page.sourceLang}
            onChange={page.setSourceLang}
            disabled={disabled}
            error={fieldErrors.sourceLang ?? null}
          />
          <Select
            id="targetLang"
            label={t('session.language.to')}
            hideLabel
            grow
            options={targets.map((o) => ({ value: o.code, label: o.label }))}
            value={page.targetLang}
            onChange={page.setTargetLang}
            disabled={disabled}
            error={fieldErrors.targetLang ?? null}
          />
        </Stack>
      ) : (
        <Stack gap="sm">
          <DropdownChecklist
            label={t('session.conversation.label')}
            summary={chosenCodes.length === 0 ? t('session.conversation.none') : languageSummary(chosenCodes)}
            items={page.conversation.options.map((o) => ({ value: o.code, label: o.label, description: o.lockedReason, checked: o.selected, locked: o.locked }))}
            onToggle={page.toggleConversationLanguage}
            disabled={disabled}
          />
          {fieldErrors.conversationLanguages === undefined ? null : <Notice tone="warning" message={fieldErrors.conversationLanguages} />}
        </Stack>
      )}
    </Stack>
  )
}

// The languages that can be heard while a conversation runs: a button for each, by name; the one heard is lit; one still loading is
// locked with a turning marker. Space = the next, 1-9 = the N-th (use_listen.ts). The state is told by aria-pressed and the name of each
// button (no sentence); a refusal is drawn under the row by the caller.
function ListenStrip({ session, listen }: { session: NonNullable<Setup['session']>; listen: ReturnType<typeof useListen> }) {
  const { t } = useText()
  const { pressLane, keysActive, onKeyDown, onKeyUp } = listen
  const byValue = new Map(session.listenOptions.map((o) => [String(o.laneId), o.laneId]))
  return (
    <>
      <PageKeys active={keysActive} onKeyDown={onKeyDown} onKeyUp={onKeyUp} />
      <ChoiceToggles
        label={t('session.lane.group_aria')}
        options={session.listenOptions.map((o, i) => ({
          value: String(o.laneId),
          // the strip is short: the button shows the code of the language (from the data, in capitals); the full name stays in the name and the title
          label: o.language.toUpperCase(),
          ariaLabel: t('session.lane.listen_aria', { language: o.label }),
          title: o.label,
          keyHint: String(i + 1),
          pressed: o.listening,
          waiting: !o.ready,
          waitingTitle: t('session.lane.waiting'),
        }))}
        onToggle={(value) => {
          const laneId = byValue.get(value)
          if (laneId !== undefined) pressLane(laneId)
        }}
      />
    </>
  )
}

function ControlStrip({ page, board, speaking }: { page: Setup; board: SubtitleBoardView | null; speaking: boolean }) {
  const { isEnabled } = useNavigation()
  const { t } = useText()
  const setup = page.setup
  const sessionRunning = page.session?.running === true
  const stopRef = useStopFocus(sessionRunning)
  const listen = useListen(page.session)
  if (setup === null) return <ProgressNote text={t('session.loading')} />
  switch (setup.kind) {
    case 'ok': {
      const running = page.session?.running === true
      const working = page.busy !== null
      const waiting = page.waiting
      const fieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
      const noLanguage = setup.view.noLanguageText
      const packMissing = page.startResult !== null && page.startResult.kind === 'rejected' && (page.startResult.code === 'ERR_PACK_MISSING' || page.startResult.code === 'ERR_PACK_INVALID')
      const chosen = page.mode === 'one_way' ? page.sourceLang !== '' && page.targetLang !== '' : page.conversation.startable
      const canStart = noLanguage === null && chosen
      const needsMore = noLanguage === null && page.mode === 'conversation' && page.conversation.options.filter((o) => o.selected).length < MIN_CONVERSATION_LANGUAGES
      const state = recordStateOf({ starting: page.busy === 'start' || waiting, session: page.session, startResult: page.startResult, board })
      const recordAria = waiting ? t('session.record.start_preparing') : state === 'starting' ? t('session.record.start_starting') : state === 'nosound' ? t('session.record.stop_nosound') : undefined
      const deviceSelect = (
        <Select
          id="deviceId"
          label={t('session.device.label')}
          hideLabel
          icon="mic"
          options={page.devices.map((d) => ({ value: d.id, label: d.label }))}
          value={page.deviceId}
          onChange={page.setDeviceId}
          disabled={running || working}
          error={fieldErrors.deviceId ?? null}
        />
      )
      const refreshButton = <IconButton label={t('session.device.refresh')} icon="refresh" onPress={() => void page.refreshDevices()} busy={page.busy === 'refresh'} disabled={running || working || waiting} />
      const probeButton = <Button label={t('session.probe.button')} onPress={() => void page.probe()} busy={page.busy === 'probe'} disabled={running || working || waiting} variant="ghost" />
      const recordButton = (
        <RecordButton
          state={state}
          label={running || waiting ? t('session.record.stop') : t('session.record.start')}
          ariaLabel={recordAria}
          describedBy={needsMore ? MIN_HINT_ID : undefined}
          onPress={() => (waiting ? page.cancelStart() : void (running ? page.stop() : page.start()))}
          disabled={running || waiting ? false : !canStart || working}
          busy={page.busy === 'stop'}
          interruptible={waiting}
          buttonRef={stopRef}
        />
      )
      // ONE block for both states (U-015): the microphone, the bars and the Start / Stop button are the same elements whether the block is
      // the form or the one-row strip of a running session; the rest comes and goes around them.
      const languages = page.session?.sessionLanguages ?? []
      const sessionLanguageText =
        languages.length > MAX_PAIR_CODES
          ? languageSummary(languages)
          : pairSummary(languages.length > 0 ? languages : [page.sourceLang, page.targetLang].filter((c, i, all) => c !== '' && all.indexOf(c) === i))
      const refusal = listen.refusal === null || listen.refusal.kind === 'ok' ? null : <Notice tone="warning" message={listen.refusal.message} />
      return (
        <Stack gap="md">
          <CompactBar
            compact={running}
            label={t('session.config.bar_aria')}
            main={
              <>
                <CompactSlot slot="device">{deviceSelect}</CompactSlot>
                <CompactSlot slot="extra">{refreshButton}</CompactSlot>
                <CompactSlot slot="extra">{probeButton}</CompactSlot>
                <CompactSlot slot="meter">
                  <Meter setup={page} speaking={speaking} />
                </CompactSlot>
              </>
            }
            trail={
              running ? (
                <>
                  <CompactSlot slot="enter">
                    {page.session !== null && page.session.listenOptions.length >= 2 ? <ListenStrip session={page.session} listen={listen} /> : <Text text={sessionLanguageText} />}
                  </CompactSlot>
                  {page.session !== null && page.session.sessionId !== null ? (
                    <CompactSlot slot="enter">
                      <SessionClockChip sessionId={page.session.sessionId} />
                    </CompactSlot>
                  ) : null}
                </>
              ) : null
            }
            end={recordButton}
            fold={noLanguage === null ? <LanguageChoice page={page} disabled={running || working} /> : null}
            after={
              <>
                {refusal}
                <BoardNotices board={board} probeNote={page.probeFact !== null && page.probeFact.kind === 'ok' ? page.probeFact.view.qualityNote : null} />
              </>
            }
          />
          {needsMore ? <HintLine id={MIN_HINT_ID} message={t('session.conversation.hint_min')} /> : null}
          {noLanguage === null ? null : <Notice tone="warning" message={noLanguage} />}
          {/* U-014 item 7: the way to the packs is offered whenever a pack is missing for what is chosen: no recognition pack at all, or a
              Start the engine refused with ERR_PACK_MISSING (before, only the first case drew it, and a normal engine never has it) */}
          {(noLanguage !== null || packMissing) && isEnabled(PAGE_KEYS.settings) ? (
            <Stack gap="sm" direction="row">
              <Button label={t('session.open_packs')} onPress={page.openPacks} variant="ghost" />
            </Stack>
          ) : null}
          <OperationNotice result={page.refreshResult} okMessage={null} retryLabel={t('session.retry.refresh')} onRetry={() => void page.refreshDevices()} />
          <MicIssueCard issue={page.micIssue} />
          <ProbeBlock result={page.probeResult} retry={() => void page.probe()} />
          <OperationNotice result={page.startRefusal} okMessage={null} retryLabel={t('session.retry.start')} onRetry={() => void page.start()} fieldErrorsShownElsewhere />
          {page.session !== null && page.session.stopping ? <ProgressNote text={t('session.stopping')} /> : null}
          <OperationNotice result={page.stopResult} okMessage={null} retryLabel={t('session.retry.stop')} onRetry={() => void page.stop()} />
        </Stack>
      )
    }
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={setup} okMessage={null} retryLabel={t('session.retry.prepare')} onRetry={() => void page.prepare()} />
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
  const { t } = useText()
  const { setup, subtitles } = useSession()
  const { board, settings, recordsText, copyResult, copyAll, clear, reloadSettings } = subtitles
  useBoardMode(setup.session, settings, board === null ? 0 : board.lines.length)
  const { speechActivityHoldMs } = useScreenSettings()
  const running = setup.session?.running === true
  const speaking = useSpeechActivity(board === null ? null : board.speechCount, running, speechActivityHoldMs)
  const announced = useAnnouncement(setup, board, t)
  const copied = copyFeedbackOf(copyResult)
  // "Đã sao chép" is said for the moment it is true, then the state of the session again
  const announcement = copied.doneText === '' ? announced : copied.doneText
  const empty = board === null || board.lines.length === 0
  return (
    <>
      <Heading text={t('session.heading')} visuallyHidden />
      <ControlStrip page={setup} board={board} speaking={speaking} />
      <StatusLive text={announcement} hidden />
      <SettingsNotice settings={settings} onRetry={() => void reloadSettings()} />
      {copied.failure === null ? null : <Notice tone="warning" message={copied.failure} />}
      <Panel
        id="subtitles"
        title={t('subtitles.title')}
        note={recordsText ? t('subtitles.recording') : null}
        actions={
          <>
            <IconButton label={t('subtitles.copy')} icon={copied.done ? 'check' : 'copy'} onPress={() => void copyAll()} disabled={empty} />
            <IconButton label={t('subtitles.clear')} icon="trash" onPress={clear} disabled={empty} />
          </>
        }
      >
        <SubtitleBoard board={board} display={displayOf(settings)} />
      </Panel>
    </>
  )
}
