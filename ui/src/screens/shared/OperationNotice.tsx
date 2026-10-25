import { Button, Notice, Stack } from '../../kit'
import type { ViewResult } from '../../logic/workflows/connect_engine/routers'
import { assertNever } from '../assert_never'

export type OperationNoticeProps<V> = {
  // the last result of one operation; null = it has not run yet (nothing is shown)
  result: ViewResult<V> | null
  // what to say when it succeeded; null = say nothing (the result itself is on screen)
  okMessage: string | null
  // label of the button that repeats the operation after 'unreachable'
  retryLabel: string
  onRetry: () => void
  // true: do not show the sentences of an 'input' rejection here (they are shown at their fields)
  fieldErrorsShownElsewhere?: boolean
}

// Shows every kind of ViewResult of one operation. 'rejected' / 'contract_violation' never look like success;
// 'unreachable' offers to repeat exactly the operation that failed.
export function OperationNotice<V>({ result, okMessage, retryLabel, onRetry, fieldErrorsShownElsewhere = false }: OperationNoticeProps<V>) {
  if (result === null) return null
  switch (result.kind) {
    case 'ok':
      return okMessage === null ? null : <Notice tone="ok" message={okMessage} />
    case 'rejected':
      if (fieldErrorsShownElsewhere && result.origin === 'input') return null
      return <Notice tone="danger" message={result.message} />
    case 'unreachable':
      return (
        <Stack gap="sm">
          <Notice tone="danger" message={result.message} />
          <Stack gap="sm" direction="row">
            <Button label={retryLabel} onPress={onRetry} secondary />
          </Stack>
        </Stack>
      )
    case 'contract_violation':
      return <Notice tone="danger" message={result.message} />
    default:
      return assertNever(result)
  }
}
