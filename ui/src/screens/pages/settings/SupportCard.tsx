import { Button, Card, Notice, Stack, Text } from '../../../kit'
import type { DownloadView, ViewResult } from '../../../logic/workflows/export_diagnostics_ui/routers'
import { assertNever } from '../../assert_never'
import { useText } from '../../i18n'
import { TechnicalDetails } from '../../shared/OperationNotice'
import { useSupport } from './use_support'

// What came of the last press: nothing when the dialog of Windows was closed; the saved file's name; or the sentence of what
// went wrong with a way to try again. The code of a refusal stays behind the closed "Technical details" (notice.details).
function SaveResult({ result, retry }: { result: ViewResult<DownloadView | null> | null; retry: () => void }) {
  const { t } = useText()
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return result.view === null ? null : <Notice tone="ok" message={result.view.text} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return (
        <Stack gap="sm">
          <Notice tone="danger" message={result.message} />
          {result.kind === 'rejected' && result.origin === 'system' ? <TechnicalDetails code={result.code} details={result.details ?? null} /> : null}
          <Stack gap="sm" direction="row">
            <Button label={t('support.retry')} onPress={retry} variant="ghost" />
          </Stack>
        </Stack>
      )
    default:
      return assertNever(result)
  }
}

// `recordingText`: measurement mode is on, so the file may hold recognised text (the sentence says so).
export function SupportCard({ recordingText }: { recordingText: boolean }) {
  const support = useSupport()
  const { t } = useText()
  return (
    <Card id="support" title={t('support.title')}>
      <Stack gap="sm">
        <Text text={support.describe(recordingText)} muted />
        <Stack gap="sm" direction="row">
          <Button label={t('support.save')} busyLabel={t('support.saving')} icon="download" onPress={() => void support.save()} busy={support.busy} variant="ghost" />
        </Stack>
        <SaveResult result={support.result} retry={() => void support.save()} />
      </Stack>
    </Card>
  )
}
