import {
  Alert,
  Button,
  Card,
  CardRow,
  Heading,
  PreviewFrame,
  ProgressNote,
  SegmentedControl,
  Slider,
  Stack,
  StatusLive,
  SubtitleLine,
  SubtitleStage,
  Switch,
  ThemeScope,
} from '../../../kit'
import type { SegmentOption } from '../../../kit'
import type { SettingsView, ViewResult } from '../../../logic/workflows/manage_settings_ui/routers'
import { assertNever } from '../../assert_never'
import { OperationNotice } from '../../shared/OperationNotice'
import { SupportCard } from './SupportCard'
import { useSettings } from './use_settings'

const THEME_OPTIONS = [
  { value: 'system', label: 'Theo hệ thống', icon: 'monitor' },
  { value: 'dark', label: 'Tối', icon: 'moon' },
  { value: 'light', label: 'Sáng', icon: 'sun' },
] as const satisfies readonly SegmentOption[]

const RECORDING_WARNING =
  'Chữ nhận dạng và bản dịch của phiên đang được ghi vào nhật ký trên máy này (dùng để đo chất lượng). Tắt khi dùng bình thường.'

type SettingsPageState = ReturnType<typeof useSettings>

// A refused change keeps the old value on screen and says why. (Success is said in words, politely, by the status region.)
function ChangeProblem({ result, retry }: { result: ViewResult<SettingsView> | null; retry: () => void }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return null
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel="Đọc cài đặt lại" onRetry={retry} />
    default:
      return assertNever(result)
  }
}

// The settings could not be read: a warning card with the sentence and one way to read them again; no controls.
function LoadProblem({ result, retry }: { result: ViewResult<SettingsView>; retry: () => void }) {
  if (result.kind === 'ok') return null
  return <Alert title="Không đọc được cài đặt" message={result.message} action={<Button label="Đọc lại" variant="warning" onPress={retry} />} />
}

function Form({ page, view }: { page: SettingsPageState; view: SettingsView }) {
  const working = page.busy
  const control = view.fontControl
  const percent = page.previewPercent ?? control.percent
  return (
    <Stack gap="md">
      {view.measurementMode ? (
        <Alert
          title="Đang ghi chữ để đo"
          message={RECORDING_WARNING}
          action={
            <Switch
              label="Ghi chữ để đo"
              checked
              onChange={() => void page.stopRecordingText()}
              disabled={working}
            />
          }
        />
      ) : null}
      <CardRow>
        <Card id="subtitles" title="Phụ đề">
          <Stack gap="lg">
            <Slider
              id="subtitleSize"
              label="Cỡ chữ"
              valueText={`${percent}%`}
              value={percent}
              min={control.min}
              max={control.max}
              step={control.step}
              onPreview={page.previewFontPercent}
              onCommit={(value) => void page.commitFontPercent(value)}
              commitDelayMs={view.timing.sliderCommitMs}
            />
            <SegmentedControl
              label="Màu cửa sổ phụ đề"
              options={THEME_OPTIONS}
              hideLabel
              value={view.theme}
              onChange={(value) => void page.setTheme(value)}
              disabled={working}
            />
            <Switch
              label="Hiện câu gốc"
              checked={view.showSourceLine}
              onChange={(checked) => void page.setShowSourceLine(checked)}
              disabled={working}
            />
          </Stack>
        </Card>
        <SupportCard recordingText={view.measurementMode} />
      </CardRow>
      {/* U-006d T5: the preview has a row of its own, so large type has the whole width and does not squeeze the other cards */}
      <CardRow>
        <Card id="preview" title="Xem trước">
          <PreviewFrame>
            <ThemeScope theme={view.theme}>
              <SubtitleStage label="Xem thử phụ đề" scale={percent / control.percentScale} fit>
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
        </Card>
      </CardRow>
      <StatusLive text={page.savedShown ? 'Đã lưu cài đặt.' : ''} hidden />
      <ChangeProblem result={page.changeResult} retry={() => void page.load()} />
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
      <LoadProblem result={page.loadResult} retry={() => void page.load()} />
    )
  return (
    <>
      <Heading text="Cài đặt" visuallyHidden />
      {content}
    </>
  )
}
