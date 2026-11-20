import type { TextKey, TextParams, UiLanguage } from './i18n/translator'

// Two result types of the iWCA interface tier (iwca_theory §6). Shape is fixed by the skill.
// ErrorBody realises api_contract.yaml v2.3.0 clause_a_common.error_body.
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
}

// Messages every Services needs to build a ViewResult. Main makes them from the translator (shared/messages.ts); every sentence is read
// when it is asked for, so it is in the interface language of that moment.
export type ResultMessages = {
  // three sentences of their own (plan U-004 E1): connection lost, waited too long, answer broke the contract
  readonly unreachable: string
  readonly timedOut: string
  readonly contractViolation: string
  // one sentence for each error code of the contract (api_contract error_codes); a call may override one with a more specific one
  readonly errors: Record<ErrorCodeName, string>
  // how-to guides that more than one workflow points to
  readonly guides: { readonly micPermission: GuideContent }
  readonly inputSummary: string
  readonly input: Record<InputFormatCode, string>
  // Any sentence of the dictionary, in the current interface language (U-007a Q2).
  text(key: TextKey, params?: TextParams): string
  // The name of a language code in the current interface language.
  languageName(code: string): string
  // The current interface language (for formatting numbers and dates).
  language(): UiLanguage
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

// The same for overrides that are dictionary keys (U-007a): the sentence is read in the interface language of the moment.
export function sentenceForErrorKey(code: string, overrides: Record<string, TextKey>, messages: ResultMessages): string {
  const own = overrides[code]
  if (own !== undefined) return messages.text(own)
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
export function isTimeoutReason(reason: string): boolean {
  return TIMEOUT_REASONS.includes(reason)
}
export function unreachableMessage(reason: string, messages: ResultMessages): string {
  return TIMEOUT_REASONS.includes(reason) ? messages.timedOut : messages.unreachable
}
