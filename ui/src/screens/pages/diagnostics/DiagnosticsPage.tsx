import { Button, FactList, Heading, Notice, SectionHeading, Stack, Text } from '../../../kit'
import { assertNever } from '../../assert_never'
import { useText } from '../../i18n'
import { OperationNotice } from '../../shared/OperationNotice'
import { useDiagnostics } from './use_diagnostics'

type DiagnosticsPageState = ReturnType<typeof useDiagnostics>

function BundleBlock({ page }: { page: DiagnosticsPageState }) {
  const { t } = useText()
  const bundle = page.bundle
  if (bundle === null) return null
  switch (bundle.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          <Notice tone="ok" message={t('diag.created')} />
          <FactList
            facts={[
              { label: t('diag.fact.file'), value: bundle.view.fileName },
              { label: t('diag.fact.size'), value: bundle.view.sizeText },
              { label: t('diag.fact.files'), value: bundle.view.filesText },
            ]}
          />
          <Stack gap="sm" direction="row">
            <Button label={t('diag.download')} onPress={() => void page.download()} busy={page.busy === 'download'} disabled={page.busy !== null} />
          </Stack>
          <OperationNotice result={page.saved} okMessage={page.saved?.kind === 'ok' ? page.saved.view.text : null} retryLabel={t('diag.retry.download')} onRetry={() => void page.download()} />
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={bundle} okMessage={null} retryLabel={t('diag.retry.create')} onRetry={() => void page.create()} />
    default:
      return assertNever(bundle)
  }
}

export function DiagnosticsPage() {
  const page = useDiagnostics()
  const { t } = useText()
  return (
    <>
      <Heading text={t('diag.page.title')} visuallyHidden />
      <Stack gap="md">
        <SectionHeading text={t('diag.page.what')} />
        {page.explanation.lines.map((line) => (
          <Text key={line} text={line} />
        ))}
      </Stack>
      <Stack gap="md">
        <Stack gap="sm" direction="row">
          <Button label={t('diag.create')} onPress={() => void page.create()} busy={page.busy === 'create'} disabled={page.busy !== null} />
        </Stack>
        <BundleBlock page={page} />
      </Stack>
    </>
  )
}
