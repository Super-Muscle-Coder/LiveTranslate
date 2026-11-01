import {
  Button,
  ConfirmDialog,
  DataTable,
  Disclosure,
  FilePicker,
  Heading,
  Notice,
  ProgressBar,
  ProgressNote,
  ScrollText,
  SectionHeading,
  Stack,
  StatusBadge,
  Text,
} from '../../../kit'
import type { Tone } from '../../../kit'
import type { LicenseListView, PackListView, VerifyView, ViewResult } from '../../../logic/workflows/manage_packs_ui/routers'
import { assertNever } from '../../assert_never'
import { OperationNotice } from '../../shared/OperationNotice'
import { useNativeAvailable } from '../../shared/use_native_available'
import { usePacks } from './use_packs'

type PacksPageState = ReturnType<typeof usePacks>

function integrityTone(tone: 'ok' | 'neutral' | 'danger'): Tone {
  switch (tone) {
    case 'ok':
      return 'positive'
    case 'neutral':
      return 'neutral'
    case 'danger':
      return 'danger'
    default:
      return assertNever(tone)
  }
}

function PackTable({ page, view }: { page: PacksPageState; view: PackListView }) {
  if (view.emptyText !== null) return <Notice tone="info" message={view.emptyText} />
  const working = page.busy !== null
  return (
    <DataTable
      caption="Các gói ngôn ngữ đã cài"
      columns={['Gói', 'Loại', 'Ngôn ngữ và chiều dịch', 'Dung lượng', 'Tình trạng', 'Giấy phép', 'Nguồn', 'Thao tác']}
      rows={view.rows.map((row) => ({
        key: `${row.packId}@${row.version}`,
        cells: [
          `${row.packId} ${row.version}`,
          row.kindText,
          row.scopeText,
          row.sizeText,
          <StatusBadge key="s" label={row.integrityText} tone={integrityTone(row.integrityTone)} />,
          row.licenseName,
          row.originText,
          <Button
            key="r"
            label="Gỡ"
            ariaLabel={`Gỡ gói ${row.packId} ${row.version}`}
            onPress={() => page.askRemove(row)}
            disabled={working}
            secondary
          />,
        ],
      }))}
    />
  )
}

// The result of an operation that cannot simply be repeated (the file or the confirmation is gone): the sentence, no retry.
function PlainResult<V>({ result, okMessage }: { result: ViewResult<V> | null; okMessage: string | null }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return okMessage === null ? null : <Notice tone="ok" message={okMessage} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <Notice tone="danger" message={result.message} />
    default:
      return assertNever(result)
  }
}

function ListBlock({ page }: { page: PacksPageState }) {
  const list = page.list
  if (list === null) return <ProgressNote text="Đang đọc danh sách gói…" />
  switch (list.kind) {
    case 'ok':
      return <PackTable page={page} view={list.view} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={list} okMessage={null} retryLabel="Đọc danh sách lại" onRetry={() => void page.reload()} />
    default:
      return assertNever(list)
  }
}

function VerifyBlock({ result, retry }: { result: ViewResult<VerifyView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          <Notice tone={result.view.allOk ? 'ok' : 'warning'} message={result.view.summaryText} />
          {result.view.rows.length === 0 ? null : (
            <DataTable
              caption="Kết quả kiểm tra gói"
              columns={['Gói', 'Kết quả']}
              rows={result.view.rows.map((row) => ({ key: row.packId, cells: [row.packId, row.text] }))}
            />
          )}
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Kiểm tra lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

function LicensesBlock({ page }: { page: PacksPageState }) {
  const licenses: ViewResult<LicenseListView> | null = page.licenses
  if (licenses === null) return <ProgressNote text="Đang đọc giấy phép…" />
  switch (licenses.kind) {
    case 'ok':
      return licenses.view.entries.length === 0 ? (
        <Text text="Chưa có giấy phép nào để hiện." muted />
      ) : (
        <Stack gap="sm">
          {licenses.view.entries.map((entry) => (
            <Disclosure key={`${entry.packId}/${entry.componentName}`} summary={`${entry.componentName} (${entry.licenseName}), gói ${entry.packId}`}>
              <Text text={entry.attributionText} />
              <Text text={`Nguồn: ${entry.upstreamUrl}`} muted />
              <ScrollText label={`Toàn văn giấy phép của ${entry.componentName}`} text={entry.licenseText} />
            </Disclosure>
          ))}
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={licenses} okMessage={null} retryLabel="Đọc giấy phép lại" onRetry={() => void page.loadLicenses()} />
    default:
      return assertNever(licenses)
  }
}

export function PacksPage() {
  const page = usePacks()
  const native = useNativeAvailable()
  const working = page.busy !== null || page.progress.phase !== 'idle'
  const uploadOk = page.uploadResult?.kind === 'ok' ? page.uploadResult.view.text : null
  const removeOk = page.removeResult?.kind === 'ok' ? page.removeResult.view.text : null
  return (
    <>
      <Heading text="Gói ngôn ngữ" visuallyHidden />
      <Text text="Mỗi gói là một mô hình chạy trên máy này (nhận dạng giọng nói, dịch). Thêm gói bằng tệp .zip; các chiều dịch ở trang Mở phiên suy ra từ những gói đã cài." muted />
      <Stack gap="sm" direction="row">
        <FilePicker
          label="Thêm gói"
          accept=".zip"
          onPick={(file) => void page.pickFile(file)}
          onOpen={native ? () => void page.pickWithDialog() : undefined}
          disabled={working}
          busy={page.busy === 'upload'}
        />
        <Button label="Kiểm tra gói" onPress={() => void page.verify()} busy={page.busy === 'verify'} disabled={working} secondary />
      </Stack>
      {page.progress.phase === 'idle' ? null : (
        <ProgressBar label="Tiến trình thêm gói" percent={page.progress.percent} valueText={page.progress.text} />
      )}
      <PlainResult result={page.uploadResult} okMessage={uploadOk} />
      <PlainResult result={page.removeResult} okMessage={removeOk} />
      <VerifyBlock result={page.verifyResult} retry={() => void page.verify()} />
      <ListBlock page={page} />
      {page.pendingRemove === null ? null : (
        <ConfirmDialog
          title="Gỡ gói ngôn ngữ?"
          message={page.pendingRemove.removeConfirmText}
          confirmLabel="Gỡ gói"
          cancelLabel="Giữ lại"
          onConfirm={() => void page.confirmRemove()}
          onCancel={page.cancelRemove}
        />
      )}
      <SectionHeading text="Giấy phép" />
      <LicensesBlock page={page} />
    </>
  )
}
