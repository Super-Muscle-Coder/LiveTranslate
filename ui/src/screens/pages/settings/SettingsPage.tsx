import {
  Button,
  ConfirmDialog,
  Heading,
  Notice,
  PreviewFrame,
  ProgressNote,
  SectionHeading,
  Select,
  Stack,
  SubtitleLine,
  SubtitleStage,
  Text,
  ThemeScope,
  Toggle,
} from '../../../kit'
import type { SettingsView, ViewResult } from '../../../logic/workflows/manage_settings_ui/routers'
import { assertNever } from '../../assert_never'
import { OperationNotice } from '../../shared/OperationNotice'
import { useSettings } from './use_settings'

const THEME_OPTIONS = [
  { value: 'system', label: 'Theo hệ thống' },
  { value: 'light', label: 'Sáng' },
  { value: 'dark', label: 'Tối' },
] as const

const MEASUREMENT_WARNING =
  'Khi bật, chữ nhận dạng và bản dịch của phiên được ghi vào nhật ký trên máy này (dùng để đo chất lượng). Tắt khi dùng bình thường.'

type SettingsPageState = ReturnType<typeof useSettings>

// What the last change said. Success is said in words (a polite status), a refusal keeps the old value on screen.
function ChangeNotice({ result, retry }: { result: ViewResult<SettingsView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return <Notice tone="ok" message="Đã lưu cài đặt." />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Đọc cài đặt lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

function Form({ page, view }: { page: SettingsPageState; view: SettingsView }) {
  const working = page.busy
  return (
    <Stack gap="lg">
      <Stack gap="md">
        <SectionHeading text="Phụ đề" />
        <Stack gap="sm">
          <Notice tone="info" message={`Cỡ chữ phụ đề: ${view.fontScaleText}`} />
          <Stack gap="sm" direction="row">
            <Button label="Nhỏ hơn" onPress={() => void page.stepFontScale('smaller')} disabled={working || !view.canSmaller} secondary />
            <Button label="Lớn hơn" onPress={() => void page.stepFontScale('larger')} disabled={working || !view.canLarger} secondary />
            <Button label="Mặc định" onPress={() => void page.stepFontScale('default')} disabled={working} secondary />
          </Stack>
        </Stack>
        <Select
          id="subtitleTheme"
          label="Chủ đề phụ đề"
          options={THEME_OPTIONS}
          value={view.theme}
          onChange={(value) => void page.setTheme(value)}
          disabled={working}
        />
        <Toggle
          id="showSourceLine"
          label="Hiện dòng chữ nguồn"
          description="Tắt thì khi đã có bản dịch chỉ hiện bản dịch. Phiên chỉ phụ đề vẫn hiện chữ nguồn."
          checked={view.showSourceLine}
          onChange={(checked) => void page.setShowSourceLine(checked)}
          disabled={working}
        />
        <Text text="Xem thử:" muted />
        <PreviewFrame>
          <ThemeScope theme={view.theme}>
            <SubtitleStage label="Xem thử phụ đề" scale={view.fontScale}>
              <SubtitleLine
                sourceStable="Xin chào các bạn."
                sourceTentative=""
                translation="Hello, everyone."
                showSource={view.showSourceLine}
                settled
                sourceLang="vi"
                translationLang="en"
              />
            </SubtitleStage>
          </ThemeScope>
        </PreviewFrame>
      </Stack>

      <Stack gap="md">
        <SectionHeading text="Dịch" />
        <Toggle
          id="glossaryEnabled"
          label="Dùng bảng thuật ngữ khi dịch"
          description="Áp dụng từ phiên dịch sau."
          checked={view.glossaryEnabled}
          onChange={(checked) => void page.setGlossaryEnabled(checked)}
          disabled={working}
        />
      </Stack>

      <Stack gap="md">
        <SectionHeading text="Đo chất lượng" />
        <Toggle
          id="measurementMode"
          label="Chế độ đo"
          description={`${MEASUREMENT_WARNING} Có hiệu lực từ phiên sau.`}
          checked={view.measurementMode}
          onChange={(checked) => void page.setMeasurementMode(checked)}
          disabled={working}
        />
      </Stack>

      <ChangeNotice result={page.changeResult} retry={() => void page.load()} />
      {page.askingMeasurement ? (
        <ConfirmDialog
          title="Bật chế độ đo?"
          message={MEASUREMENT_WARNING}
          confirmLabel="Bật chế độ đo"
          cancelLabel="Không bật"
          onConfirm={() => void page.confirmMeasurement()}
          onCancel={page.cancelMeasurement}
        />
      ) : null}
    </Stack>
  )
}

export function SettingsPage() {
  const page = useSettings()
  const content =
    page.settings !== null ? (
      <Form page={page} view={page.settings} />
    ) : page.loadResult === null ? (
      <ProgressNote text="Đang đọc cài đặt…" />
    ) : (
      <OperationNotice result={page.loadResult} okMessage={null} retryLabel="Đọc cài đặt lại" onRetry={() => void page.load()} />
    )
  return (
    <>
      <Heading text="Cài đặt" visuallyHidden />
      {content}
    </>
  )
}
