// Reading helpers shared by the Adapters of the interface workflows (iWCA I3.3): check a parsed JSON body field by
// field and keep only the fields the contract promises (extra fields are dropped, never passed on).
// Reasons name the field and the kind of mistake, never the value: values may be subtitle text or device names.
import type { CallResult, ErrorBody } from './results'
import type { Transport } from './resources'

export type Read<T> = { ok: true; value: T } | { ok: false; reason: string }

export const fail = (reason: string): { ok: false; reason: string } => ({ ok: false, reason })

export function isRecord(x: unknown): x is Record<string, unknown> {
  return typeof x === 'object' && x !== null && !Array.isArray(x)
}

export function readObject(x: unknown, path: string): Read<Record<string, unknown>> {
  return isRecord(x) ? { ok: true, value: x } : fail(`${path}: expected object`)
}

export function readString(o: Record<string, unknown>, key: string, path: string): Read<string> {
  const v = o[key]
  return typeof v === 'string' ? { ok: true, value: v } : fail(`${path}.${key}: expected string`)
}

export function readNullableString(o: Record<string, unknown>, key: string, path: string): Read<string | null> {
  const v = o[key]
  if (v === null) return { ok: true, value: null }
  return typeof v === 'string' ? { ok: true, value: v } : fail(`${path}.${key}: expected string or null`)
}

export function readBoolean(o: Record<string, unknown>, key: string, path: string): Read<boolean> {
  const v = o[key]
  return typeof v === 'boolean' ? { ok: true, value: v } : fail(`${path}.${key}: expected boolean`)
}

// Every integer in a body must be a safe integer (a JSON parser may silently round large ones).
export function readInteger(o: Record<string, unknown>, key: string, path: string, min: number | null): Read<number> {
  const v = o[key]
  if (typeof v !== 'number' || !Number.isSafeInteger(v)) return fail(`${path}.${key}: expected safe integer`)
  if (min !== null && v < min) return fail(`${path}.${key}: below minimum`)
  return { ok: true, value: v }
}

export function readNullableInteger(o: Record<string, unknown>, key: string, path: string, min: number | null): Read<number | null> {
  if (o[key] === null) return { ok: true, value: null }
  return readInteger(o, key, path, min)
}

export function readNumber(o: Record<string, unknown>, key: string, path: string): Read<number> {
  const v = o[key]
  return typeof v === 'number' && Number.isFinite(v) ? { ok: true, value: v } : fail(`${path}.${key}: expected finite number`)
}

export function readNullableNumber(o: Record<string, unknown>, key: string, path: string): Read<number | null> {
  if (o[key] === null) return { ok: true, value: null }
  return readNumber(o, key, path)
}

export function readEnum<T extends string>(o: Record<string, unknown>, key: string, path: string, allowed: readonly T[]): Read<T> {
  const v = o[key]
  const hit = allowed.find((a) => a === v)
  return hit !== undefined ? { ok: true, value: hit } : fail(`${path}.${key}: not an allowed value`)
}

export function readPattern(o: Record<string, unknown>, key: string, path: string, pattern: RegExp): Read<string> {
  const v = o[key]
  return typeof v === 'string' && pattern.test(v) ? { ok: true, value: v } : fail(`${path}.${key}: wrong format`)
}

// A JSON array whose every element passes `readItem`.
export function readList<T>(x: unknown, path: string, readItem: (item: unknown, itemPath: string) => Read<T>): Read<T[]> {
  if (!Array.isArray(x)) return fail(`${path}: expected list`)
  const out: T[] = []
  for (let i = 0; i < x.length; i += 1) {
    const r = readItem(x[i], `${path}[${i}]`)
    if (!r.ok) return r
    out.push(r.value)
  }
  return { ok: true, value: out }
}

export function readErrorBody(x: unknown): Read<ErrorBody> {
  const o = readObject(x, 'error_body')
  if (!o.ok) return o
  const code = readString(o.value, 'code', 'error_body')
  if (!code.ok) return code
  const message = readString(o.value, 'message', 'error_body')
  if (!message.ok) return message
  const details = readNullableString(o.value, 'details', 'error_body')
  if (!details.ok) return details
  return { ok: true, value: { code: code.value, message: message.value, details: details.value } }
}

// The four-step classification of iWCA I3.3, in this order. `tag` is the workflow name, `name` the endpoint.
export function classifyResponse<T>(
  tag: string,
  name: string,
  labels: Record<string, string>,
  t: Transport,
  reader: (body: unknown) => Read<T>,
): CallResult<T> {
  const violation = (reason: string): CallResult<T> => {
    console.error(`[${tag}] contract violation: ${name}: ${reason}`)
    return { kind: 'contract_violation', reason: `${name}: ${reason}` }
  }
  // 1. not reachable
  if (t.kind === 'unreachable') {
    console.error(`[${tag}] unreachable: ${name}: ${t.reason}`)
    return { kind: 'unreachable', reason: t.reason }
  }
  // 2. label not declared
  const declared = labels[String(t.label)]
  if (declared === undefined) return violation(`label ${t.label} is not declared`)
  // 3. label that carries data
  if (declared === 'ok') {
    const r = reader(t.body)
    return r.ok ? { kind: 'ok', label: t.label, data: r.value } : violation(r.reason)
  }
  // 4. label that carries a declared error
  const err = readErrorBody(t.body)
  if (!err.ok) return violation(err.reason)
  if (err.value.code !== declared) return violation(`code does not match label ${t.label}`)
  return { kind: 'declared_error', label: t.label, error: err.value }
}

// A body that must be empty / ignored (`ref: none`): nothing to check, the data is null.
export const readNothing = (): Read<null> => ({ ok: true, value: null })
