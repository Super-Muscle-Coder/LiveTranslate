import { Button, FactList, Heading, Notice, Stack, StatusBadge, Text } from '../../../kit'
import type { Tone } from '../../../kit'
import type { ConnectionSeverity, ConnectionView, ViewResult } from '../../../logic/workflows/connect_engine/routers'
import { assertNever } from '../../assert_never'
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

  return (
    <>
      <Heading text="Kết nối tới engine" visuallyHidden />
      {view === null ? (
        <Text text="Đang khởi tạo…" muted />
      ) : (
        <Stack gap="md">
          <Stack gap="sm" direction="row">
            <StatusBadge label={view.phaseLabel} tone={toneOf(view.severity)} />
            {view.statusMessage === null ? null : <Text text={view.statusMessage} />}
          </Stack>
          <FactList
            facts={[
              { label: 'Mã giao diện (client_id)', value: view.clientIdText },
              { label: 'Số khung đã nhận', value: view.framesReceivedText },
              { label: 'Số thứ tự cuối (seq)', value: view.lastSeqText },
              { label: 'Độ lệch đồng hồ (giao diện trừ engine)', value: view.clockOffsetText },
              { label: 'Độ trễ khứ hồi', value: view.roundTripText },
              { label: 'Phiên dịch', value: view.sessionText },
              { label: 'Khung sai hợp đồng', value: view.violationsText },
            ]}
          />
          <Stack gap="sm" direction="row">
            <Button label="Kết nối lại" onPress={() => void connect()} busy={busy} disabled={!view.canConnect} />
            <Button label="Ngắt kết nối" onPress={disconnect} disabled={!view.canDisconnect} secondary />
          </Stack>
        </Stack>
      )}
      <ResultNotice result={lastResult} />
    </>
  )
}
