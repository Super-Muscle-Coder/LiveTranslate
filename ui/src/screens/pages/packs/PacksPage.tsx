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
import { useText } from '../../i18n'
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

function PackTable({ page, view, rim }: { page: PacksPageState; view: PackListView; rim: 'strong' | 'soft' }) {
  const { t } = useText()
  if (view.emptyText !== null) return <Notice tone="info" message={view.emptyText} />
  const working = page.busy !== null
  return (
    <Stack gap="sm">
      {view.checkFailed ? <Notice tone="warning" message={t('packs.check_failed.notice')} /> : null}
      <DataTable
      rim={rim}
      caption={t('packs.table.caption')}
      columns={[t('packs.col.pack'), t('packs.col.kind'), t('packs.col.scope'), t('packs.col.size'), t('packs.col.status'), t('packs.col.license'), t('packs.col.origin'), t('packs.col.actions')]}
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
            label={t('packs.remove')}
            ariaLabel={t('packs.remove.aria', { pack: row.packId, version: row.version })}
            onPress={() => page.askRemove(row)}
            disabled={working}
            secondary
          />,
        ],
      }))}
      />
    </Stack>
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

function ListBlock({ page, rim }: { page: PacksPageState; rim: 'strong' | 'soft' }) {
  const { t } = useText()
  const list = page.list
  if (list === null) return <ProgressNote text={t('packs.loading')} />
  switch (list.kind) {
    case 'ok':
      return <PackTable page={page} view={list.view} rim={rim} />
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={list} okMessage={null} retryLabel={t('packs.retry.list')} onRetry={() => void page.reload()} />
    default:
      return assertNever(list)
  }
}

function VerifyBlock({ result, retry }: { result: ViewResult<VerifyView> | null; retry: () => void }) {
  const { t } = useText()
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return (
        <Stack gap="sm">
          <Notice tone={result.view.allOk ? 'ok' : 'warning'} message={result.view.summaryText} />
          {result.view.rows.length === 0 ? null : (
            <DataTable
              caption={t('packs.verify.caption')}
              columns={[t('packs.col.pack'), t('packs.col.result')]}
              rows={result.view.rows.map((row) => ({ key: row.packId, cells: [row.packId, row.text] }))}
            />
          )}
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={result} okMessage={null} retryLabel={t('packs.retry.verify')} onRetry={retry} />
    default:
      return assertNever(result)
  }
}

function LicensesBlock({ page }: { page: PacksPageState }) {
  const { t } = useText()
  const licenses: ViewResult<LicenseListView> | null = page.licenses
  if (licenses === null) return <ProgressNote text={t('packs.licenses.loading')} />
  switch (licenses.kind) {
    case 'ok':
      return licenses.view.entries.length === 0 ? (
        <Text text={t('packs.licenses.none')} muted />
      ) : (
        <Stack gap="sm">
          {licenses.view.entries.map((entry) => (
            <Disclosure key={`${entry.packId}/${entry.componentName}`} summary={t('packs.licenses.summary', { component: entry.componentName, license: entry.licenseName, pack: entry.packId })}>
              <Text text={entry.attributionText} />
              <Text text={t('packs.licenses.source', { url: entry.upstreamUrl })} muted />
              <ScrollText label={t('packs.licenses.full', { component: entry.componentName })} text={entry.licenseText} />
            </Disclosure>
          ))}
        </Stack>
      )
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return <OperationNotice result={licenses} okMessage={null} retryLabel={t('packs.retry.licenses')} onRetry={() => void page.loadLicenses()} />
    default:
      return assertNever(licenses)
  }
}

// `embedded`: the page sits inside another one (Settings > Advanced), which already has the heading of the page.
export function PacksPage({ embedded = false }: { embedded?: boolean }) {
  const { t } = useText()
  const page = usePacks()
  const native = useNativeAvailable()
  const working = page.busy !== null || page.progress.phase !== 'idle'
  const uploadOk = page.uploadResult?.kind === 'ok' ? page.uploadResult.view.text : null
  const removeOk = page.removeResult?.kind === 'ok' ? page.removeResult.view.text : null
  return (
    <>
      {embedded ? null : <Heading text={t('packs.page.title')} visuallyHidden />}
      <Text text={t('packs.page.intro')} muted />
      <Stack gap="sm" direction="row">
        <FilePicker
          label={t('packs.add')}
          accept=".zip"
          onPick={(file) => void page.pickFile(file)}
          onOpen={native ? () => void page.pickWithDialog() : undefined}
          disabled={working}
          busy={page.busy === 'upload'}
        />
        <Button label={t('packs.verify.button')} onPress={() => void page.verify()} busy={page.busy === 'verify'} disabled={working} secondary />
      </Stack>
      {page.progress.phase === 'idle' ? null : (
        <ProgressBar label={t('packs.progress.label')} percent={page.progress.percent} valueText={page.progress.text} />
      )}
      <PlainResult result={page.uploadResult} okMessage={uploadOk} />
      <PlainResult result={page.removeResult} okMessage={removeOk} />
      <VerifyBlock result={page.verifyResult} retry={() => void page.verify()} />
      <ListBlock page={page} rim={embedded ? 'soft' : 'strong'} />
      {page.pendingRemove === null ? null : (
        <ConfirmDialog
          title={t('packs.confirm.title')}
          message={page.pendingRemove.removeConfirmText}
          confirmLabel={t('packs.confirm.yes')}
          cancelLabel={t('packs.confirm.no')}
          onConfirm={() => void page.confirmRemove()}
          onCancel={page.cancelRemove}
        />
      )}
      <SectionHeading text={t('packs.licenses.heading')} />
      <LicensesBlock page={page} />
    </>
  )
}
