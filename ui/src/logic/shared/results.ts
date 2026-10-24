// Two result types of the iWCA interface tier (iwca_theory §6). Shape is fixed by the skill.
// ErrorBody realises api_contract.yaml v1.1.0 clause_a_common.error_body.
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
export type ViewResult<V> =
  | { kind: 'ok'; view: V }
  | { kind: 'rejected'; origin: 'input' | 'system'; code: string; message: string; fieldErrors: Record<string, string> }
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

// Messages every Services needs to build a ViewResult. Layer configs realise this type; Main hands it to each Services.
export type ResultMessages = {
  unreachable: string
  contractViolation: string
  inputSummary: string
  input: Record<InputFormatCode, string>
}

// Last branch of every switch on `kind`: a missed kind becomes a compile error here.
export function assertNever(x: never): never {
  throw new Error(`Unhandled result kind: ${JSON.stringify(x)}`)
}
