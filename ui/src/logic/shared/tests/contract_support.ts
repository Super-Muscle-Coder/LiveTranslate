// Test helpers: compare a workflow's Entities and Configs with the contract files (read-only, via the YAML).
// Used by every interface workflow's tests/contract_conformance.test.ts.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import ts from 'typescript'
import yaml from 'js-yaml'
import { describe, expect, it } from 'vitest'

const contractPath = (name: string) => resolve(import.meta.dirname, '../../../../../.contracts', name)

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Doc = Record<string, any>
export const api = yaml.load(readFileSync(contractPath('api_contract.yaml'), 'utf8')) as Doc
export const schema = yaml.load(readFileSync(contractPath('data_schema.yaml'), 'utf8')) as Doc
const types: Record<string, string> = schema.clause_a_common.types

// Canonical shape both sides are reduced to.
export type Shape =
  | { kind: 'primitive'; name: 'string' | 'number' | 'boolean' }
  | { kind: 'literals'; values: string[] }
  | { kind: 'list'; item: Typed }
  | { kind: 'object'; fields: Record<string, Typed> }
export type Typed = { nullable: boolean; shape: Shape }

function splitTop(text: string, separator: string): string[] {
  const parts: string[] = []
  let depth = 0
  let quote = false
  let current = ''
  for (const ch of text) {
    if (ch === "'") quote = !quote
    if (!quote) {
      if (ch === '{' || ch === '[' || ch === '(') depth++
      if (ch === '}' || ch === ']' || ch === ')') depth--
    }
    if (ch === separator && depth === 0 && !quote) {
      parts.push(current.trim())
      current = ''
    } else current += ch
  }
  if (current.trim() !== '') parts.push(current.trim())
  return parts
}

export function fromSchema(text: string): Typed {
  const members = splitTop(text.trim(), '|')
  const nullable = members.includes('null')
  const rest = members.filter((m) => m !== 'null')
  if (rest.length > 0 && rest.every((m) => /^'[^']+'$/.test(m))) {
    return { nullable, shape: { kind: 'literals', values: rest.map((m) => m.slice(1, -1)).sort() } }
  }
  if (rest.length !== 1 || rest[0] === undefined) throw new Error(`unsupported schema type: ${text}`)
  const one = rest[0]
  if (/^string\b/.test(one)) return { nullable, shape: { kind: 'primitive', name: 'string' } }
  if (/^(integer|number)\b/.test(one)) return { nullable, shape: { kind: 'primitive', name: 'number' } }
  if (/^boolean\b/.test(one)) return { nullable, shape: { kind: 'primitive', name: 'boolean' } }
  const list = /^list\[(.+)\]$/.exec(one)
  if (list?.[1] !== undefined) return { nullable, shape: { kind: 'list', item: fromSchema(list[1]) } }
  const obj = /^object \{([\s\S]*)\}$/.exec(one)
  if (obj?.[1] !== undefined) {
    const fields: Record<string, Typed> = {}
    for (const field of splitTop(obj[1], ',')) {
      const idx = field.indexOf(':')
      fields[field.slice(0, idx).trim()] = fromSchema(field.slice(idx + 1))
    }
    return { nullable, shape: { kind: 'object', fields } }
  }
  const named = types[one]
  if (named === undefined) throw new Error(`unknown schema type: ${one}`)
  const inner = fromSchema(named)
  return { nullable: nullable || inner.nullable, shape: inner.shape }
}

export function fromTypeScript(source: ts.SourceFile, aliases: Map<string, ts.TypeNode>, node: ts.TypeNode): Typed {
  if (ts.isParenthesizedTypeNode(node)) return fromTypeScript(source, aliases, node.type)
  if (ts.isUnionTypeNode(node)) {
    const isNull = (m: ts.TypeNode) => ts.isLiteralTypeNode(m) && m.literal.kind === ts.SyntaxKind.NullKeyword
    const nullable = node.types.some(isNull)
    const rest = node.types.filter((m) => !isNull(m))
    if (rest.every((m) => ts.isLiteralTypeNode(m) && ts.isStringLiteral(m.literal))) {
      const values = rest.map((m) => ((m as ts.LiteralTypeNode).literal as ts.StringLiteral).text).sort()
      return { nullable, shape: { kind: 'literals', values } }
    }
    if (rest.length === 1 && rest[0] !== undefined) {
      const inner = fromTypeScript(source, aliases, rest[0])
      return { nullable: nullable || inner.nullable, shape: inner.shape }
    }
    throw new Error(`unsupported union: ${node.getText(source)}`)
  }
  if (node.kind === ts.SyntaxKind.StringKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'string' } }
  if (node.kind === ts.SyntaxKind.NumberKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'number' } }
  if (node.kind === ts.SyntaxKind.BooleanKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'boolean' } }
  if (ts.isArrayTypeNode(node)) return { nullable: false, shape: { kind: 'list', item: fromTypeScript(source, aliases, node.elementType) } }
  if (ts.isTypeLiteralNode(node)) {
    const fields: Record<string, Typed> = {}
    for (const member of node.members) {
      if (!ts.isPropertySignature(member) || member.type === undefined) throw new Error('unsupported member')
      const name = member.name.getText(source)
      if (member.questionToken !== undefined) throw new Error(`${name} is optional: the contract has no optional fields`)
      fields[name] = fromTypeScript(source, aliases, member.type)
    }
    return { nullable: false, shape: { kind: 'object', fields } }
  }
  if (ts.isTypeReferenceNode(node)) {
    const name = node.typeName.getText(source)
    const target = aliases.get(name)
    if (target === undefined) throw new Error(`type reference ${name} not found in entities`)
    return fromTypeScript(source, aliases, target)
  }
  throw new Error(`unsupported type node: ${node.getText(source)}`)
}

// For each [schema type, entity type name] pair: same field names, nullability, enums and kinds, nested included.
export function describeEntityConformance(entitiesFile: string, mapping: Record<string, string>): void {
  const text = readFileSync(entitiesFile, 'utf8')
  const source = ts.createSourceFile(entitiesFile, text, ts.ScriptTarget.ES2022, true)
  const aliases = new Map<string, ts.TypeNode>()
  for (const stmt of source.statements) if (ts.isTypeAliasDeclaration(stmt)) aliases.set(stmt.name.text, stmt.type)

  describe('Entities match data_schema.yaml', () => {
    for (const [schemaName, entity] of Object.entries(mapping)) {
      it(`${entity} <-> ${schemaName}`, () => {
        const target = aliases.get(entity)
        if (target === undefined) throw new Error(`entity ${entity} not found`)
        expect(fromTypeScript(source, aliases, target)).toEqual(fromSchema(schemaName))
      })
    }
  })
}

export type EndpointRef = { key: string; workflow: string; endpoint: string }

// Address, caller, label table (incl. the implicit 401 / 500 of http forms) and input type of each endpoint in Configs.
export function describeEndpointConformance(
  endpoints: Record<string, Record<string, unknown>>,
  refs: EndpointRef[],
  inputs: Record<string, string[] | 'none'>,
): void {
  describe('Configs match api_contract.yaml', () => {
    it('is the approved 2.0.0 these workflows were written against', () => {
      expect(api.api_version).toBe('2.0.0')
      expect(api.contract_state).toBe('approved')
      expect(schema.schema_version).toBe('2.0.0')
    })

    for (const { key, workflow, endpoint } of refs) {
      it(`${key} <-> ${workflow}.${endpoint}`, () => {
        const decl = api.clause_b_engine[workflow].endpoints[endpoint]
        expect(decl.called_by).toContain('external')
        const ep = endpoints[key]
        if (ep === undefined) throw new Error(`no config for ${key}`)
        expect(`${ep.method as string} ${ep.path as string}`).toBe(decl.address)
        const expected: Record<string, string> = {}
        for (const [label, spec] of Object.entries(decl.output as Record<string, Doc>)) {
          expected[label] = spec.code !== undefined ? (spec.code as string) : 'ok'
        }
        expected['401'] = 'ERR_UNAUTHORIZED'
        expected['500'] = 'ERR_INTERNAL'
        expect(ep.labels).toEqual(expected)
        expect(decl.input).toEqual(inputs[key])
      })
    }
  })
}
