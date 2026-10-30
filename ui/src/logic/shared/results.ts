// Two result types of the iWCA interface tier (iwca_theory §6). Shape is fixed by the skill.
// ErrorBody realises api_contract.yaml v1.2.0 clause_a_common.error_body.
export type ErrorBody = {
  code: string
  message: string
  details: string | null
}

// Adapters -> Services
export type CallResult<T> =
  | { kind: 'ok'; label: number; data: T }
  | { kind: 'declared_error'; label: number; error: ErrorBody }
  | { kind: 'unreachable'; reason: string }
  | { kind: 'contract_violation'; reason: string }

// Services -> Routers -> screens
// U-004: a 'rejected' result of origin 'system' also carries the engine's `details` (when it sent some) so the screen can
// show it under "Chi tiết kỹ thuật". It is never parsed to choose a sentence (it has no structure).
export type RejectedResult = {
  kind: 'rejected'
  origin: 'input' | 'system'
  code: string
  message: string
  fieldErrors: Record<string, string>
  details?: string
}

export type ViewResult<V> =
  | { kind: 'ok'; view: V }
  | RejectedResult
  | { kind: 'unreachable'; message: string }
  | { kind: 'contract_violation'; message: string }

// Code of a 'rejected' result when origin = 'input'.
export const INPUT_FORMAT_CODE = 'INPUT_FORMAT'

// Why an input field failed the format check in Routers - closed list.
export type InputFormatCode =
  | 'required'
  | 'not_integer'
  | 'not_number'
  | 'not_date'
  | 'not_timestamp'
  | 'not_in_list'
  | 'violates_type_constraint'

// api_contract.yaml clause_a_common.error_codes (compared with the YAML by shared/tests/error_messages.test.ts).
export type ErrorCodeName =
  | 'ERR_VALIDATION'
  | 'ERR_UNAUTHORIZED'
  | 'ERR_NOT_FOUND'
  | 'ERR_CONFLICT'
  | 'ERR_NOT_READY'
  | 'ERR_PACK_MISSING'
  | 'ERR_PACK_INVALID'
  | 'ERR_DEVICE_UNAVAILABLE'
  | 'ERR_DATASET_INVALID'
  | 'ERR_ENGINE_FAILED'
  | 'ERR_INTERNAL'

// A short how-to the screen shows beside a problem (plan U-004 L2): a title, numbered steps and one link.
export type GuideContent = {
  title: string
  steps: string[]
  linkLabel: string
  linkHref: string
  note: string
}

// Messages every Services needs to build a ViewResult. Layer configs realise this type; Main hands it to each Services.
export type ResultMessages = {
  // three sentences of their own (plan U-004 E1): connection lost, waited too long, answer broke the contract
  unreachable: string
  timedOut: string
  contractViolation: string
  // one sentence for each error code of the contract (api_contract error_codes); a call may override one with a more specific one
  errors: Record<ErrorCodeName, string>
  // how-to guides that more than one workflow points to
  guides: { micPermission: GuideContent }
  inputSummary: string
  input: Record<InputFormatCode, string>
}

// Last branch of every switch on `kind`: a missed kind becomes a compile error here.
export function assertNever(x: never): never {
  throw new Error(`Unhandled result kind: ${JSON.stringify(x)}`)
}

// The sentence for a declared error: the call's own override first, then the layer's table, then the contract-violation text
// (a code that is in neither is one the contract does not list).
export function sentenceForError(code: string, overrides: Record<string, string>, messages: ResultMessages): string {
  const own = overrides[code]
  if (own !== undefined) return own
  const common = (messages.errors as Record<string, string>)[code]
  return common ?? messages.contractViolation
}

// A declared error as a rejected result. `details` is passed on as written, only when the engine sent some.
export function systemRejection(error: ErrorBody, message: string): RejectedResult {
  const base: RejectedResult = { kind: 'rejected', origin: 'system', code: error.code, message, fieldErrors: {} }
  return error.details === null || error.details === '' ? base : { ...base, details: error.details }
}

// 'unreachable' has one reason string (an error class name, never a URL): waiting too long has its own sentence.
const TIMEOUT_REASONS: readonly string[] = ['AbortError', 'TimeoutError']
export function unreachableMessage(reason: string, messages: ResultMessages): string {
  return TIMEOUT_REASONS.includes(reason) ? messages.timedOut : messages.unreachable
}
