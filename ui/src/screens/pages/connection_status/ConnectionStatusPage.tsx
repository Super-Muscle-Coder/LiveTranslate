import { Button, FactList, Heading, Notice, Stack, StatusBadge, Text } from '../../../kit'
import type { Tone } from '../../../kit'
import type { ConnectionSeverity, ConnectionView, ViewResult } from '../../../logic/workflows/connect_engine/routers'
import { assertNever } from '../../assert_never'
import { useText } from '../../i18n'
import { useConnectionStatus } from './use_connection_status'

function toneOf(severity: ConnectionSeverity): Tone {
  switch (severity) {
    case 'idle':
      return 'neutral'
    case 'working':
      return 'warning'
    case 'ok':
      return 'positive'
    case 'problem':
      return 'danger'
    default:
      return assertNever(severity)
  }
}

// What the last Routers call said. 'ok' needs no extra notice: the status panel below is its result.
function ResultNotice({ result }: { result: ViewResult<ConnectionView> | null }) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return null
    case 'rejected':
      return <Notice tone="danger" message={result.message} />
    case 'unreachable':
      return <Notice tone="danger" message={result.message} />
    case 'contract_violation':
      return <Notice tone="danger" message={result.message} />
    default:
      return assertNever(result)
  }
}

export function ConnectionStatusPage() {
  const { view, lastResult, busy, connect, disconnect } = useConnectionStatus()
  const { t } = useText()

  return (
    <>
      <Heading text={t('conn.page.title')} visuallyHidden />
      {view === null ? (
        <Text text={t('conn.page.starting')} muted />
      ) : (
        <Stack gap="md">
          <Stack gap="sm" direction="row">
            <StatusBadge label={view.phaseLabel} tone={toneOf(view.severity)} />
            {view.statusMessage === null ? null : <Text text={view.statusMessage} />}
          </Stack>
          <FactList
            facts={[
              { label: t('conn.fact.client_id'), value: view.clientIdText },
              { label: t('conn.fact.frames'), value: view.framesReceivedText },
              { label: t('conn.fact.last_seq'), value: view.lastSeqText },
              { label: t('conn.fact.clock_offset'), value: view.clockOffsetText },
              { label: t('conn.fact.round_trip'), value: view.roundTripText },
              { label: t('conn.fact.session'), value: view.sessionText },
              { label: t('conn.fact.violations'), value: view.violationsText },
            ]}
          />
          <Stack gap="sm" direction="row">
            <Button label={t('conn.action.connect')} onPress={() => void connect()} busy={busy} disabled={!view.canConnect} />
            <Button label={t('conn.action.disconnect')} onPress={disconnect} disabled={!view.canDisconnect} secondary />
          </Stack>
        </Stack>
      )}
      <ResultNotice result={lastResult} />
    </>
  )
}
