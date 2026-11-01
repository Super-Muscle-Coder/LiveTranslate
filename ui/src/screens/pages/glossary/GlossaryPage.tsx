import { Button, ConfirmDialog, EditableTable, Heading, Notice, ProgressNote, Select, Stack, Text } from '../../../kit'
import type { GlossarySavedView, GlossarySetupView, ViewResult } from '../../../logic/workflows/manage_glossary_ui/routers'
import { assertNever } from '../../assert_never'
import { OperationNotice } from '../../shared/OperationNotice'
import { useGlossary } from './use_glossary'

type GlossaryPageState = ReturnType<typeof useGlossary>

function SaveNotice({ result, retry }: { result: ViewResult<GlossarySavedView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return <Notice tone="ok" message={result.view.text} />
    case 'rejected':
      // the cells that failed carry their own sentence; this is the summary above the table
      return <Notice tone="danger" message={result.message} />
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Lưu lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

function fieldErrorsOf(result: ViewResult<GlossarySavedView> | null): Record<string, string> {
  return result !== null && result.kind === 'rejected' && result.origin === 'input' ? result.fieldErrors : {}
}

function Editor({ page, view }: { page: GlossaryPageState; view: GlossarySetupView }) {
  const working = page.busy !== null
  const errors = fieldErrorsOf(page.saveResult)
  const loaded = page.loadResult !== null && page.loadResult.kind === 'ok'
  return (
    <Stack gap="md">
      <Select
        id="glossaryDirection"
        label="Chiều dịch"
        options={view.directions.map((d) => ({ value: d.id, label: d.label }))}
        value={page.directionId}
        onChange={page.chooseDirection}
        disabled={working}
      />
      {page.loadResult !== null && page.loadResult.kind !== 'ok' ? (
        <OperationNotice result={page.loadResult} okMessage={null} retryLabel="Đọc bảng lại" onRetry={() => void page.loadTable(page.directionId)} />
      ) : null}
      {page.busy === 'load' ? <ProgressNote text="Đang đọc bảng thuật ngữ…" /> : null}
      {loaded ? (
        <>
          <EditableTable
            caption="Bảng thuật ngữ của chiều dịch đã chọn"
            sourceHeader="Thuật ngữ gốc"
            targetHeader="Cách dịch"
            actionHeader="Xóa dòng"
            removeText="Xóa"
            emptyText="Bảng chưa có dòng nào. Bấm “Thêm dòng”."
            rows={page.rows.map((row, i) => ({
              key: String(row.key),
              source: row.source,
              target: row.target,
              sourceLabel: `Thuật ngữ gốc, dòng ${i + 1}`,
              targetLabel: `Cách dịch, dòng ${i + 1}`,
              removeLabel: `Xóa dòng ${i + 1}`,
              sourceError: errors[`row${i}.source`] ?? null,
              targetError: errors[`row${i}.target`] ?? null,
            }))}
            onChange={page.edit}
            onRemove={page.removeRow}
            disabled={working}
            focusRequest={page.focusRequest}
          />
          <Stack gap="sm" direction="row">
            <Button label="Thêm dòng" onPress={page.addRow} disabled={working} secondary />
            <Button label="Lưu" onPress={() => void page.save()} busy={page.busy === 'save'} disabled={working} />
            <Button label="Hoàn tác thay đổi chưa lưu" onPress={page.revert} disabled={working || !page.dirty} secondary />
          </Stack>
          {page.dirty ? <Notice tone="info" message="Có thay đổi chưa lưu." /> : null}
          <SaveNotice result={page.saveResult} retry={() => void page.save()} />
        </>
      ) : null}
      {page.pendingDirection === null ? null : (
        <ConfirmDialog
          title="Đổi chiều dịch?"
          message="Bảng thuật ngữ hiện tại có thay đổi chưa lưu. Đổi chiều dịch thì các thay đổi đó sẽ mất."
          confirmLabel="Đổi chiều, bỏ thay đổi"
          cancelLabel="Ở lại bảng này"
          onConfirm={page.confirmDirection}
          onCancel={page.cancelDirection}
        />
      )}
    </Stack>
  )
}

function SetupBlock({ page }: { page: GlossaryPageState }) {
  const setup = page.setup
  if (setup === null) return <ProgressNote text="Đang đọc danh sách chiều dịch…" />
  switch (setup.kind) {
    case 'ok':
      return setup.view.noDirectionText === null ? (
        <Editor page={page} view={setup.view} />
      ) : (
        <Notice tone="warning" message={setup.view.noDirectionText} />
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={setup} okMessage={null} retryLabel="Thử lại" onRetry={() => void page.prepare()} />
    default:
      return assertNever(setup)
  }
}

export function GlossaryPage() {
  const page = useGlossary()
  return (
    <>
      <Heading text="Thuật ngữ" visuallyHidden />
      <Text text="Mỗi dòng cho engine biết một thuật ngữ gốc cần được dịch theo một cách cố định trong chiều dịch đã chọn. Bảng nằm trên máy này; bạn lưu cả bảng một lần." muted />
      {page.glossaryOff ? (
        <Notice tone="info" message="Bảng thuật ngữ đang tắt nên chưa được dùng khi dịch. Bật lại ở trang Cài đặt (áp dụng từ phiên dịch sau)." />
      ) : null}
      <SetupBlock page={page} />
    </>
  )
}
