import { Button, ConfirmDialog, DataTable, Heading, Notice, ProgressNote, SectionHeading, Select, Stack, StatusLive, Text } from '../../../kit'
import type { MachineDetailView, ProfileDetailView } from '../../../logic/workflows/check_machine_ui/routers'
import { OperationNotice } from '../../shared/OperationNotice'
import { useMachineCheck } from './use_machine_check'

type MachinePageState = ReturnType<typeof useMachineCheck>

const RUNNING_HINT = 'Đang có phiên dịch: hãy dừng phiên rồi mới đo lại máy hoặc đổi mức được.'

function ProfileBlock({ profile }: { profile: ProfileDetailView }) {
  return (
    <Stack gap="md">
      <Stack gap="sm">
        <Text text={profile.tierText} />
        <Text text={profile.sourceText} muted />
      </Stack>
      {profile.measurements === null ? (
        <Text text={profile.noMeasurementsText ?? ''} muted />
      ) : (
        <DataTable
          caption="Số đo của lần đo máy"
          columns={['Số đo', 'Giá trị', 'Ý nghĩa']}
          rows={profile.measurements.map((row) => ({ key: row.label, cells: [row.label, row.value, row.explanation] }))}
        />
      )}
      {profile.adviceTexts.map((advice) => (
        <Notice key={advice} tone="info" message={advice} />
      ))}
    </Stack>
  )
}

function Content({ page, detail }: { page: MachinePageState; detail: MachineDetailView }) {
  const working = page.busy !== null
  const locked = page.sessionRunning
  return (
    <Stack gap="lg">
      <Stack gap="md">
        <SectionHeading text="Mức máy" />
        {detail.profile === null ? <Text text={detail.noProfileText ?? ''} /> : <ProfileBlock profile={detail.profile} />}
        <Stack gap="sm" direction="row">
          <Button
            label={detail.profile === null ? 'Đo máy' : 'Đo lại máy'}
            onPress={page.askRemeasure}
            busy={page.busy === 'remeasure'}
            disabled={working || locked}
            secondary
          />
        </Stack>
        {locked ? <Text text={RUNNING_HINT} muted /> : null}
        <StatusLive text={page.progressText ?? page.doneText} />
        <OperationNotice result={page.actionResult} okMessage={null} retryLabel="Thử lại" onRetry={() => void page.load()} />
        {page.appliesLater && page.actionResult?.kind === 'ok' ? <Notice tone="info" message={detail.appliesLaterText} /> : null}
      </Stack>

      <Stack gap="md">
        <SectionHeading text="Chọn mức máy" />
        <Select
          id="tierChoice"
          label="Mức máy dùng cho phiên dịch"
          options={detail.tierChoices.map((c) => ({ value: c.id, label: c.label }))}
          value={detail.profile?.tierChoiceId ?? 'auto'}
          onChange={(value) => void page.chooseTier(value)}
          disabled={working || locked || detail.profile === null}
        />
      </Stack>

      <Stack gap="md">
        <SectionHeading text="Phần cứng" />
        <DataTable
          caption="Phần cứng của máy"
          columns={['Mục', 'Giá trị']}
          rows={detail.hardware.map((row) => ({ key: row.label, cells: [row.label, row.value] }))}
        />
      </Stack>

      {page.asking ? (
        <ConfirmDialog
          title="Đo lại máy?"
          message={detail.remeasureWarningText}
          confirmLabel="Đo lại máy"
          cancelLabel="Không đo"
          onConfirm={() => void page.confirmRemeasure()}
          onCancel={page.cancelRemeasure}
        />
      ) : null}
    </Stack>
  )
}

export function MachineCheckPage() {
  const page = useMachineCheck()
  const content =
    page.detail !== null ? (
      <Content page={page} detail={page.detail} />
    ) : page.loadResult === null ? (
      <ProgressNote text="Đang đọc thông tin máy…" />
    ) : (
      <OperationNotice result={page.loadResult} okMessage={null} retryLabel="Đọc lại" onRetry={() => void page.load()} />
    )
  return (
    <>
      <Heading text="Kiểm tra máy" visuallyHidden />
      <Text text="Trang này chỉ cho biết máy đang ở mức nào và vì sao; các con số là của engine đo trên chính máy này." muted />
      {content}
    </>
  )
}
