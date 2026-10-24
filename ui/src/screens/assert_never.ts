// The screens zone's own copy (R8 lets it import only types from the logic zone).
export function assertNever(x: never): never {
  throw new Error(`Unhandled kind: ${JSON.stringify(x)}`)
}
