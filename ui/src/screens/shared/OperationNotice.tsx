import { Button, Disclosure, Notice, Stack, Text } from '../../kit'
import type { ViewResult } from '../../logic/workflows/connect_engine/routers'
import { assertNever } from '../assert_never'
import { useText } from '../i18n'

// The code and the engine's own text, closed at first: the sentence above is for people, this is for whoever helps them.
export function TechnicalDetails({ code, details }: { code: string; details: string | null }) {
  const { t } = useText()
  return (
    <Disclosure summary={t('notice.details')}>
      <Text text={t('notice.error_code', { code })} muted />
      {details === null ? null : <Text text={details} muted />}
    </Disclosure>
  )
}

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
      return (
        <Stack gap="sm">
          <Notice tone="danger" message={result.message} />
          {result.origin === 'system' ? <TechnicalDetails code={result.code} details={result.details ?? null} /> : null}
        </Stack>
      )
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
