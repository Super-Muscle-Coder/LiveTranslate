// Compares this workflow's Configs, Entities and outgoing messages with the contract files (read-only).
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import ts from 'typescript'
import yaml from 'js-yaml'
import { describe, expect, it } from 'vitest'
import { createConnectEngineAdapters } from '../adapters'
import { CONNECT_ENGINE_CONFIGS } from '../configs'
import { FakeHttp, FakeIds, FakeSockets, FakeStore, FakeTimers, SESSION_ID, ok, sessionState } from './support'

const contractPath = (name: string) => resolve(import.meta.dirname, '../../../../../../.contracts', name)
const entitiesPath = resolve(import.meta.dirname, '../entities.ts')

type Doc = Record<string, any>
const api = yaml.load(readFileSync(contractPath('api_contract.yaml'), 'utf8')) as Doc
const schema = yaml.load(readFileSync(contractPath('data_schema.yaml'), 'utf8')) as Doc
const types: Record<string, string> = schema.clause_a_common.types

// ---------------------------------------------------------------- data_schema type strings

function splitTopLevel(text: string): string[] {
  const parts: string[] = []
  let depth = 0
  let current = ''
  for (const ch of text) {
    if (ch === '{' || ch === '[' || ch === '(' || ch === '<') depth++
    if (ch === '}' || ch === ']' || ch === ')' || ch === '>') depth--
    if (ch === ',' && depth === 0) {
      parts.push(current.trim())
      current = ''
    } else current += ch
  }
  if (current.trim() !== '') parts.push(current.trim())
  return parts
}

function schemaFields(typeName: string): Record<string, string> {
  const raw = types[typeName]
  if (raw === undefined) throw new Error(`type ${typeName} is not in data_schema`)
  const m = /^object \{([\s\S]*)\}$/.exec(raw.trim())
  if (m === null || m[1] === undefined) throw new Error(`type ${typeName} is not an object type: ${raw}`)
  const out: Record<string, string> = {}
  for (const field of splitTopLevel(m[1])) {
    const idx = field.indexOf(':')
    out[field.slice(0, idx).trim()] = field.slice(idx + 1).trim()
  }
  return out
}

type Shape =
  | { kind: 'primitive'; name: 'string' | 'number' | 'boolean' }
  | { kind: 'literals'; values: string[] }
  | { kind: 'object'; schemaType: string }
  | { kind: 'list'; of: Shape }

function resolveSchemaType(typeText: string): { nullable: boolean; shape: Shape } {
  const nullable = /\|\s*null$/.test(typeText.trim())
  const base = typeText.trim().replace(/\s*\|\s*null$/, '')
  if (/^'[^']+'(\s*\|\s*'[^']+')*$/.test(base)) {
    return { nullable, shape: { kind: 'literals', values: [...base.matchAll(/'([^']+)'/g)].map((x) => x[1] as string).sort() } }
  }
  const list = /^list\[(.+)\]$/.exec(base)
  if (list !== null && list[1] !== undefined) return { nullable, shape: { kind: 'list', of: resolveSchemaType(list[1]).shape } }
  if (base === 'string') return { nullable, shape: { kind: 'primitive', name: 'string' } }
  if (base === 'integer') return { nullable, shape: { kind: 'primitive', name: 'number' } }
  if (base === 'boolean') return { nullable, shape: { kind: 'primitive', name: 'boolean' } }
  const named = types[base]
  if (named === undefined) throw new Error(`unknown schema type ${base}`)
  if (named.trim().startsWith('object')) return { nullable, shape: { kind: 'object', schemaType: base } }
  const inner = resolveSchemaType(named.replace(/\s*\(.*$/, ''))
  return { nullable: nullable || inner.nullable, shape: inner.shape }
}

// ---------------------------------------------------------------- Entities (TypeScript source)

const source = ts.createSourceFile(entitiesPath, readFileSync(entitiesPath, 'utf8'), ts.ScriptTarget.ES2022, true)
const aliases = new Map<string, ts.TypeNode>()
for (const stmt of source.statements) {
  if (ts.isTypeAliasDeclaration(stmt)) aliases.set(stmt.name.text, stmt.type)
}

const ENTITY_FOR_SCHEMA: Record<string, string> = {
  direction: 'Direction',
  lane_info: 'LaneInfo',
  session_started: 'SessionStarted',
  session_state: 'SessionState',
  display_item: 'DisplayItem',
  session_notice: 'SessionNotice',
  stream_message: 'StreamMessage',
  clock_probe_reply: 'ClockProbeReply',
  subscribe_request: 'SubscribeRequest',
  render_ack: 'RenderAck',
  clock_probe: 'ClockProbe',
  session_transcript: 'SessionTranscript',
}

function tsShape(node: ts.TypeNode): { nullable: boolean; shape: Shape } {
  if (ts.isUnionTypeNode(node)) {
    const members = node.types
    const nullable = members.some((m) => ts.isLiteralTypeNode(m) && m.literal.kind === ts.SyntaxKind.NullKeyword)
    const rest = members.filter((m) => !(ts.isLiteralTypeNode(m) && m.literal.kind === ts.SyntaxKind.NullKeyword))
    if (rest.every((m) => ts.isLiteralTypeNode(m) && ts.isStringLiteral(m.literal))) {
      const values = rest.map((m) => ((m as ts.LiteralTypeNode).literal as ts.StringLiteral).text).sort()
      return { nullable, shape: { kind: 'literals', values } }
    }
    if (rest.length === 1 && rest[0] !== undefined) return { nullable, shape: tsShape(rest[0]).shape }
    throw new Error(`unsupported union: ${node.getText(source)}`)
  }
  if (ts.isArrayTypeNode(node)) return { nullable: false, shape: { kind: 'list', of: tsShape(node.elementType).shape } }
  if (node.kind === ts.SyntaxKind.StringKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'string' } }
  if (node.kind === ts.SyntaxKind.NumberKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'number' } }
  if (node.kind === ts.SyntaxKind.BooleanKeyword) return { nullable: false, shape: { kind: 'primitive', name: 'boolean' } }
  if (ts.isTypeReferenceNode(node)) {
    const name = node.typeName.getText(source)
    const target = aliases.get(name)
    if (target === undefined) throw new Error(`type reference ${name} not found in entities.ts`)
    if (ts.isTypeLiteralNode(target)) {
      const schemaType = Object.entries(ENTITY_FOR_SCHEMA).find(([, entity]) => entity === name)?.[0]
      if (schemaType === undefined) throw new Error(`entity ${name} has no schema mapping`)
      return { nullable: false, shape: { kind: 'object', schemaType } }
    }
    return tsShape(target)
  }
  throw new Error(`unsupported type node: ${node.getText(source)}`)
}

function entityFields(entity: string): Record<string, ts.TypeNode> {
  const node = aliases.get(entity)
  if (node === undefined || !ts.isTypeLiteralNode(node)) throw new Error(`entity ${entity} is not an object type`)
  const out: Record<string, ts.TypeNode> = {}
  for (const member of node.members) {
    if (!ts.isPropertySignature(member) || member.type === undefined) throw new Error('unsupported member')
    if (member.questionToken !== undefined) throw new Error(`${entity}.${member.name.getText(source)} is optional: the contract has no optional fields`)
    out[member.name.getText(source)] = member.type
  }
  return out
}

describe('contract version', () => {
  it('is the approved 2.1.0 this workflow was written against', () => {
    expect(api.api_version).toBe('2.1.0')
    expect(api.contract_state).toBe('approved')
    expect(schema.schema_version).toBe('2.1.0')
  })
})

describe('Entities match data_schema.yaml', () => {
  for (const [schemaType, entity] of Object.entries(ENTITY_FOR_SCHEMA)) {
    it(`${entity} <-> ${schemaType}: same field names, nullability, enums and kinds`, () => {
      const wanted = schemaFields(schemaType)
      const have = entityFields(entity)
      expect(Object.keys(have).sort()).toEqual(Object.keys(wanted).sort())
      for (const [field, typeText] of Object.entries(wanted)) {
        const expected = resolveSchemaType(typeText)
        const actual = tsShape(have[field] as ts.TypeNode)
        expect({ field, ...actual }).toEqual({ field, ...expected })
      }
    })
  }
})

describe('Configs match api_contract.yaml', () => {
  const entries: Array<[keyof typeof CONNECT_ENGINE_CONFIGS.endpoints, string, string]> = [
    ['getSessionState', 'translate_live', 'get_session_state'],
    ['probeClock', 'publish_subtitles', 'probe_clock'],
    ['subtitleStream', 'publish_subtitles', 'subtitle_stream'],
    ['acknowledgeRender', 'publish_subtitles', 'acknowledge_render'],
    ['getTranscript', 'publish_subtitles', 'get_transcript'],
  ]

  for (const [key, workflow, endpoint] of entries) {
    it(`${key} <-> ${workflow}.${endpoint}: address, caller and label table`, () => {
      const decl = api.clause_b_engine[workflow].endpoints[endpoint]
      expect(decl.called_by).toContain('external')
      const ep = CONNECT_ENGINE_CONFIGS.endpoints[key] as Record<string, unknown>

      if (decl.form === 'http') {
        expect(`${ep.method as string} ${ep.path as string}`).toBe(decl.address)
      } else if (decl.form === 'websocket') {
        expect(`WS ${ep.path as string}`).toBe(decl.address)
      } else {
        expect(ep.address).toBe(decl.address)
      }

      const expectedLabels: Record<string, string> = {}
      for (const [label, spec] of Object.entries(decl.output as Record<string, Doc>)) {
        expectedLabels[label] = spec.code !== undefined ? (spec.code as string) : 'ok'
      }
      if (decl.form === 'http') {
        // data_schema mandatory_rules: 401 ERR_UNAUTHORIZED and 500 ERR_INTERNAL apply to every http endpoint.
        expectedLabels['401'] = 'ERR_UNAUTHORIZED'
        expectedLabels['500'] = 'ERR_INTERNAL'
      }
      expect(ep.labels).toEqual(expectedLabels)
    })
  }

  it('the implicit-label rule still says what Configs assume', () => {
    const rules: string[] = schema.clause_a_common.mandatory_rules
    expect(rules.some((r) => r.includes('401') && r.includes('500') && r.includes('ngầm'))).toBe(true)
  })

  it('the contract inputs of these endpoints are the types the Entities realise', () => {
    expect(api.clause_b_engine.publish_subtitles.endpoints.subtitle_stream.input).toEqual(['subscribe_request'])
    expect(api.clause_b_engine.publish_subtitles.endpoints.acknowledge_render.input).toEqual(['render_ack'])
    expect(api.clause_b_engine.publish_subtitles.endpoints.probe_clock.input).toEqual(['clock_probe'])
    expect(api.clause_b_engine.translate_live.endpoints.get_session_state.input).toBe('none')
    expect(api.clause_b_engine.publish_subtitles.endpoints.get_transcript.input).toBe('none')
    expect(api.clause_b_engine.publish_subtitles.endpoints.get_transcript.output['200'].ref).toBe('session_transcript')
  })

  it('patterns in Configs accept the contract examples', () => {
    expect(new RegExp(CONNECT_ENGINE_CONFIGS.sessionIdPattern).test('s20261020T095300-a1b2')).toBe(true)
    expect(new RegExp(CONNECT_ENGINE_CONFIGS.sessionIdPattern).test('s20261020T095300-A1B2')).toBe(false)
    expect(new RegExp(CONNECT_ENGINE_CONFIGS.clientIdPattern).test('a'.repeat(64))).toBe(true)
    expect(new RegExp(CONNECT_ENGINE_CONFIGS.clientIdPattern).test('a'.repeat(65))).toBe(false)
  })
})

describe('values copied from shared_values', () => {
  it('the WebSocket close codes are the contract subtitle_stream_close_codes', () => {
    expect(CONNECT_ENGINE_CONFIGS.subtitleStreamCloseCodes).toEqual(schema.clause_a_common.shared_values.subtitle_stream_close_codes.value)
  })
})

describe('what Adapters send has exactly the contract fields', () => {
  function build() {
    const http = new FakeHttp((call) => (call.path === '/clock/probe' ? ok({ client_wall_ms: 1, engine_wall_ms: 2 }) : ok(sessionState(false))))
    const sockets = new FakeSockets()
    const timers = new FakeTimers()
    const adapters = createConnectEngineAdapters(
      { http, sockets, store: new FakeStore(), timers, clock: timers, ids: new FakeIds(), freshClientId: false },
      CONNECT_ENGINE_CONFIGS,
    )
    return { adapters, http, sockets }
  }

  it('clock_probe body', async () => {
    const { adapters, http } = build()
    await adapters.probeClock({ client_id: 'a', client_wall_ms: 1 })
    expect(Object.keys(http.calls[0]?.body as object).sort()).toEqual(Object.keys(schemaFields('clock_probe')).sort())
  })

  it('subscribe_request query', () => {
    const { adapters, sockets } = build()
    adapters.openSubscription({ client_id: 'a', last_seq: 0 }, { onOpen: () => undefined, onFrame: () => undefined, onClose: () => undefined })
    expect(Object.keys(sockets.last().query).sort()).toEqual(Object.keys(schemaFields('subscribe_request')).sort())
  })

  it('render_ack message', () => {
    const { adapters, sockets } = build()
    const sub = adapters.openSubscription({ client_id: 'a', last_seq: 0 }, { onOpen: () => undefined, onFrame: () => undefined, onClose: () => undefined })
    sockets.last().serverOpens()
    sub.sendRenderAck({ client_id: 'a', session_id: SESSION_ID, seq: 1, rendered_wall_ms: 5 })
    const sent = JSON.parse(sockets.last().sent[0] ?? '{}') as object
    expect(Object.keys(sent).sort()).toEqual(Object.keys(schemaFields('render_ack')).sort())
  })
})
