import {
  Alert,
  Button,
  Card,
  CardRow,
  Disclosure,
  Heading,
  PreviewFrame,
  ProgressNote,
  SectionHeading,
  SegmentedControl,
  Slider,
  Stack,
  StatusLive,
  SubtitleLine,
  SubtitleStage,
  Switch,
  ThemeScope,
} from '../../../kit'
import type { SettingsView, ViewResult } from '../../../logic/workflows/manage_settings_ui/routers'
import { assertNever } from '../../assert_never'
import { useText } from '../../i18n'
import { useNavigation } from '../../navigation_context'
import { PAGE_SECTIONS } from '../../page_keys'
import { OperationNotice } from '../../shared/OperationNotice'
import { PacksPage } from '../packs/PacksPage'
import { SupportCard } from './SupportCard'
import { useSettings } from './use_settings'

// The names of the two interface languages are written in their own language, so they read the same in both.
const LANGUAGE_OPTIONS = [
  { value: 'en', labelKey: 'settings.language.en' },
  { value: 'vi', labelKey: 'settings.language.vi' },
] as const

type SettingsPageState = ReturnType<typeof useSettings>

// A refused change keeps the old value on screen and says why. (Success is said in words, politely, by the status region.)
function ChangeProblem({ result, retry }: { result: ViewResult<SettingsView> | null; retry: () => void }) {
  const { t } = useText()
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return null
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel={t('subtitles.reload_settings')} onRetry={retry} />
    default:
      return assertNever(result)
  }
}

// The settings could not be read: a warning card with the sentence and one way to read them again; no controls.
function LoadProblem({ result, retry }: { result: ViewResult<SettingsView>; retry: () => void }) {
  const { t } = useText()
  if (result.kind === 'ok') return null
  return <Alert title={t('settings.load_failed')} message={result.message} action={<Button label={t('settings.read_again')} variant="warning" onPress={retry} />} />
}

function Form({ page, view }: { page: SettingsPageState; view: SettingsView }) {
  const { t, language } = useText()
  const { requestedSection } = useNavigation()
  const themeOptions = [
    { value: 'system', label: t('settings.theme.system'), icon: 'monitor' },
    { value: 'dark', label: t('settings.theme.dark'), icon: 'moon' },
    { value: 'light', label: t('settings.theme.light'), icon: 'sun' },
  ] as const
  const languageOptions = LANGUAGE_OPTIONS.map((o) => ({ value: o.value, label: t(o.labelKey) }))
  // the sample sentence is in the interface language, translated into the other one
  const sampleVi = language === 'vi'
  const working = page.busy
  const control = view.fontControl
  const percent = page.previewPercent ?? control.percent
  return (
    <Stack gap="md">
      {view.measurementMode ? (
        <Alert
          title={t('settings.recording_title')}
          message={t('settings.recording_warning')}
          action={
            <Switch
              label={t('settings.recording_switch')}
              checked
              onChange={() => void page.stopRecordingText()}
              disabled={working}
            />
          }
        />
      ) : null}
      <CardRow>
        <Card id="language" title={t('settings.language')} rim="strong">
          <SegmentedControl
            label={t('settings.language')}
            options={languageOptions}
            hideLabel
            value={language}
            onChange={(value) => void page.setUiLanguage(value)}
            disabled={working}
          />
        </Card>
      </CardRow>
      <CardRow>
        <Card id="subtitles" title={t('settings.subtitles')}>
          <Stack gap="lg">
            <Slider
              id="subtitleSize"
              label={t('settings.font_size')}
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
              label={t('settings.panel_color')}
              options={themeOptions}
              hideLabel
              value={view.theme}
              onChange={(value) => void page.setTheme(value)}
              disabled={working}
            />
            <Switch
              label={t('settings.show_source')}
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
        <Card id="preview" title={t('settings.preview')} rim="soft">
          <PreviewFrame>
            <ThemeScope theme={view.theme}>
              <SubtitleStage label={t('settings.preview_label')} scale={percent / control.percentScale} fit>
                <SubtitleLine
                  sourceStable={sampleVi ? t('settings.preview_vi') : t('settings.preview_en')}
                  sourceTentative=""
                  translation={sampleVi ? t('settings.preview_en') : t('settings.preview_vi')}
                  showSource={view.showSourceLine}
                  settled
                  sourceLang={sampleVi ? 'vi' : 'en'}
                  translationLang={sampleVi ? 'en' : 'vi'}
                />
              </SubtitleStage>
            </ThemeScope>
          </PreviewFrame>
        </Card>
      </CardRow>
      {/* U-007b: language packs live here, closed until somebody opens them (plan 5.1); the menu stays at two pages */}
      <Disclosure summary={t('settings.advanced')} lazy defaultOpen={requestedSection === PAGE_SECTIONS.settingsAdvanced}>
        <SectionHeading text={t('packs.page.title')} />
        <PacksPage embedded />
      </Disclosure>
      <StatusLive text={page.savedShown ? t('settings.saved') : ''} hidden />
      <ChangeProblem result={page.changeResult} retry={() => void page.load()} />
    </Stack>
  )
}

export function SettingsPage() {
  const page = useSettings()
  const { t } = useText()
  const content =
    page.settings !== null ? (
      <Form page={page} view={page.settings} />
    ) : page.loadResult === null ? (
      <ProgressNote text={t('settings.loading')} />
    ) : (
      <LoadProblem result={page.loadResult} retry={() => void page.load()} />
    )
  return (
    <>
      <Heading text={t('settings.heading')} visuallyHidden />
      {content}
    </>
  )
}
