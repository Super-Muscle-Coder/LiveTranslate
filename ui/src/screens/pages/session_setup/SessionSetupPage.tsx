import { Button, Heading, LevelMeter, Notice, ProgressNote, Select, Stack, StatusBadge, Text } from '../../../kit'
import type { Tone } from '../../../kit'
import type { MachineSeverity, MachineView } from '../../../logic/workflows/check_machine_ui/routers'
import type { ProbeSeverity, ProbeView, SetupView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import { assertNever } from '../../assert_never'
import { GuideBlock } from '../../shared/GuideBlock'
import { OperationNotice } from '../../shared/OperationNotice'
import { useSessionSetup } from './use_session_setup'

function machineTone(severity: MachineSeverity): Tone {
  switch (severity) {
    case 'idle':
      return 'neutral'
    case 'ok':
      return 'positive'
    case 'caution':
      return 'warning'
    case 'problem':
      return 'danger'
    default:
      return assertNever(severity)
  }
}

function probeTone(severity: ProbeSeverity): 'ok' | 'warning' | 'danger' {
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

function MachineBlock({ machine, retry }: { machine: MachineView | null; retry: () => void }) {
  if (machine === null) return null
  switch (machine.status) {
    case 'idle':
      return null
    case 'checking':
      return <ProgressNote text={machine.progressText ?? ''} />
    case 'ready':
      return (
        <Stack gap="sm">
          <Stack gap="sm" direction="row">
            <StatusBadge label={machine.tierText ?? ''} tone={machineTone(machine.severity)} />
            <Text text={machine.sourceText ?? ''} muted />
          </Stack>
          {machine.adviceTexts.map((advice) => (
            <Notice key={advice} tone="info" message={advice} />
          ))}
        </Stack>
      )
    case 'failed':
      return (
        <Stack gap="sm">
          <Notice tone="danger" message={machine.failureText ?? ''} />
          <Stack gap="sm" direction="row">
            <Button label="Kiểm tra máy lại" onPress={retry} secondary />
          </Stack>
        </Stack>
      )
    default:
      return assertNever(machine.status)
  }
}

function ProbeBlock({ result, retry }: { result: ViewResult<ProbeView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          <LevelMeter label="Mức âm của micro" fraction={result.view.levelFraction} valueText={result.view.levelText} />
          <Notice tone={probeTone(result.view.severity)} message={result.view.statusText} />
          {result.view.qualityNote === null ? null : <Notice tone="warning" message={result.view.qualityNote} />}
          {result.view.guide === null ? null : <GuideBlock guide={result.view.guide} />}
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

function SetupForm(props: {
  view: SetupView
  page: ReturnType<typeof useSessionSetup>
}) {
  const { view, page } = props
  const starting = page.busy === 'start'
  const running = page.session?.running === true
  const startFieldErrors = page.startResult !== null && page.startResult.kind === 'rejected' ? page.startResult.fieldErrors : {}
  const working = page.busy !== null
  return (
    <Stack gap="lg">
      <Stack gap="sm">
        <Select
          id="deviceId"
          label="Micro"
          options={page.devices.map((d) => ({ value: d.id, label: d.label }))}
          value={page.deviceId}
          onChange={page.setDeviceId}
          disabled={running || working}
          error={startFieldErrors.deviceId ?? null}
        />
        <Stack gap="sm" direction="row">
          <Button label="Thử micro" onPress={() => void page.probe()} busy={page.busy === 'probe'} disabled={running || working} secondary />
          <Button label="Làm mới danh sách micro" onPress={() => void page.refreshDevices()} busy={page.busy === 'refresh'} disabled={running || working} secondary />
        </Stack>
        <Text text={view.probeReminder} muted />
        <OperationNotice result={page.refreshResult} okMessage={null} retryLabel="Làm mới lại" onRetry={() => void page.refreshDevices()} />
        <ProbeBlock result={page.probeResult} retry={() => void page.probe()} />
      </Stack>

      <Stack gap="sm">
        {view.noDirectionText === null ? (
          <Select
            id="directionId"
            label="Chiều dịch"
            options={view.directions.map((d) => ({ value: d.id, label: d.label }))}
            value={page.directionId}
            onChange={page.setDirectionId}
            disabled={running || working}
            error={startFieldErrors.directionId ?? null}
          />
        ) : (
          <Stack gap="sm">
            <Notice tone="warning" message={view.noDirectionText} />
            <Stack gap="sm" direction="row">
              <Button label="Mở trang Gói ngôn ngữ" onPress={page.openPacks} secondary />
            </Stack>
          </Stack>
        )}
      </Stack>

      <Stack gap="sm">
        <Stack gap="sm" direction="row">
          <Button
            label="Bắt đầu"
            onPress={() => void page.start()}
            busy={starting}
            disabled={running || working || view.noDirectionText !== null || page.directionId === ''}
          />
          <Button label="Dừng" onPress={() => void page.stop()} busy={page.busy === 'stop'} disabled={!running || working} secondary />
        </Stack>
        {page.session?.runningText == null ? null : <StatusBadge label={page.session.runningText} tone="positive" />}
        {starting ? <ProgressNote text="Đang nạp mô hình và mở micro…" /> : null}
        <OperationNotice
          result={page.startResult}
          okMessage="Phiên đã bắt đầu. Phụ đề hiện ở trang Phụ đề."
          retryLabel="Thử bắt đầu lại"
          onRetry={() => void page.start()}
          fieldErrorsShownElsewhere
        />
        <StopNotice result={page.stopResult} retry={() => void page.stop()} />
      </Stack>
    </Stack>
  )
}

function StopNotice({ result, retry }: { result: ReturnType<typeof useSessionSetup>['stopResult']; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return <Notice tone="ok" message={result.view.text} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Thử dừng lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

function SetupBlock({ page }: { page: ReturnType<typeof useSessionSetup> }) {
  const setup = page.setup
  if (setup === null) return <ProgressNote text="Đang đọc danh sách micro và gói ngôn ngữ…" />
  switch (setup.kind) {
    case 'ok':
      return <SetupForm view={setup.view} page={page} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={setup} okMessage={null} retryLabel="Thử lại" onRetry={() => void page.prepare()} />
    default:
      return assertNever(setup)
  }
}

export function SessionSetupPage() {
  const page = useSessionSetup()
  return (
    <>
      <Heading text="Chuẩn bị phiên" />
      <MachineBlock machine={page.machine} retry={() => void page.retryMachine()} />
      <SetupBlock page={page} />
    </>
  )
}
