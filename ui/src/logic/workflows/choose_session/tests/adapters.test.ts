import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, SESSION_ID, errorBody, labelled, ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { FakeHttp } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import { createChooseSessionAdapters } from '../adapters'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import { MT, VAD, VI_ASR, device } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const make = (t: Transport) => {
  const http = new FakeHttp(() => t)
  const adapters = createChooseSessionAdapters(
    {
      http,
      frames: { subscribe: () => () => undefined },
      settings: { load: () => Promise.resolve(null), saveSelection: () => Promise.resolve(true) },
      machine: { ensureProfile: () => Promise.resolve(true) },
      packsChanged: { subscribe: () => () => undefined },
    },
    CFG,
  )
  return { http, adapters }
}

const summary = (over: Record<string, unknown> = {}) => ({
  session_id: SESSION_ID,
  ended_reason: 'user_stop',
  error_code: null,
  audio_duration_ms: 5000,
  final_segment_count: 3,
  translated_segment_count: 3,
  chunks_dropped: 0,
  log_path: 'logs/x.jsonl',
  ...over,
})
const probeBody = (over: Record<string, unknown> = {}) => ({
  status: 'ok',
  rms_dbfs: -21.5,
  native_sample_rate: 48000,
  low_quality_bluetooth_suspected: false,
  ...over,
})
const request = {
  source: { kind: 'microphone' as const, device_name: null, host_api: null, file_path: null, realtime_factor: 1 },
  direction: { source_lang: 'vi', target_lang: 'en' },
  log_text: false,
}

describe('every declared label of every endpoint', () => {
  const cases: Array<[string, (a: ReturnType<typeof make>['adapters']) => Promise<{ kind: string }>, Array<[number, unknown]>]> = [
    ['listDevices', (a) => a.listDevices(), [[200, [device('A')]]]],
    ['probeDevice', (a) => a.probeDevice({ device_name: null, host_api: null, duration_ms: 1500 }), [[200, probeBody()], [400, errorBody('ERR_VALIDATION')], [424, errorBody('ERR_DEVICE_UNAVAILABLE')]]],
    ['listPacks', (a) => a.listPacks(), [[200, [VAD, VI_ASR, MT]]]],
    ['getSessionState', (a) => a.getSessionState(), [[200, { active: true, current: sessionStarted() }]]],
    ['startSession', (a) => a.startSession(request), [
      [200, sessionStarted()], [400, errorBody('ERR_VALIDATION')], [404, errorBody('ERR_PACK_MISSING')], [409, errorBody('ERR_CONFLICT')],
      [422, errorBody('ERR_PACK_INVALID')], [424, errorBody('ERR_DEVICE_UNAVAILABLE')], [503, errorBody('ERR_NOT_READY')],
    ]],
    ['stopSession', (a) => a.stopSession({ session_id: SESSION_ID }), [[200, summary()], [400, errorBody('ERR_VALIDATION')], [404, errorBody('ERR_NOT_FOUND')]]],
  ]
  for (const [name, call, labels] of cases) {
    for (const [label, body] of labels) {
      it(`${name} ${label} -> ${label === 200 ? 'ok' : 'declared_error'}`, async () => {
        const r = await call(make(labelled(label, body)).adapters)
        expect(r.kind).toBe(label === 200 ? 'ok' : 'declared_error')
      })
    }
    it(`${name}: implicit 401 and 500 are declared errors`, async () => {
      expect((await call(make(labelled(401, errorBody('ERR_UNAUTHORIZED'))).adapters)).kind).toBe('declared_error')
      expect((await call(make(labelled(500, errorBody('ERR_INTERNAL'))).adapters)).kind).toBe('declared_error')
    })
    it(`${name}: unreachable`, async () => {
      expect((await call(make(unreachable).adapters)).kind).toBe('unreachable')
    })
    it(`${name}: a label that is not declared (418) is a contract violation`, async () => {
      expect((await call(make(labelled(418, errorBody('ERR_INTERNAL'))).adapters)).kind).toBe('contract_violation')
    })
    it(`${name}: an error code that does not match its label is a contract violation`, async () => {
      expect((await call(make(labelled(401, errorBody('ERR_CONFLICT'))).adapters)).kind).toBe('contract_violation')
    })
    it(`${name}: an error body with the wrong shape is a contract violation`, async () => {
      expect((await call(make(labelled(500, { code: 5 })).adapters)).kind).toBe('contract_violation')
    })
  }
})

describe('bodies', () => {
  it('device list: one malformed element makes the whole answer a contract violation', async () => {
    const bad = [device('A'), { ...device('B'), host_api: 7 }]
    expect((await make(ok(bad)).adapters.listDevices()).kind).toBe('contract_violation')
    expect((await make(ok({ name: 'A' })).adapters.listDevices()).kind).toBe('contract_violation')
  })

  it('pack list: one element with a kind outside the list, or a bad integrity, is a contract violation', async () => {
    expect((await make(ok([VI_ASR, { ...MT, kind: 'tts' }])).adapters.listPacks()).kind).toBe('contract_violation')
    expect((await make(ok([{ ...VI_ASR, integrity: 'maybe' }])).adapters.listPacks()).kind).toBe('contract_violation')
    expect((await make(ok([{ ...MT, directions: [{ source_lang: 'vie', target_lang: 'en' }] }])).adapters.listPacks()).kind).toBe('contract_violation')
  })

  it('numbers must be safe integers', async () => {
    expect((await make(ok([{ ...VI_ASR, size_bytes: 2 ** 60 }])).adapters.listPacks()).kind).toBe('contract_violation')
    expect((await make(ok([{ ...device('A'), default_sample_rate: 44100.5 }])).adapters.listDevices()).kind).toBe('contract_violation')
    expect((await make(ok(summary({ audio_duration_ms: -1 }))).adapters.stopSession({ session_id: SESSION_ID })).kind).toBe('contract_violation')
    expect((await make(ok(probeBody({ native_sample_rate: 2 ** 60 }))).adapters.probeDevice({ device_name: null, host_api: null, duration_ms: 1500 })).kind).toBe('contract_violation')
  })

  it('probe result: null rms and null rate are allowed; an unknown status is not', async () => {
    const a = (b: unknown) => make(ok(b)).adapters.probeDevice({ device_name: null, host_api: null, duration_ms: 1500 })
    expect((await a(probeBody({ status: 'open_failed', rms_dbfs: null, native_sample_rate: null }))).kind).toBe('ok')
    expect((await a(probeBody({ status: 'broken' }))).kind).toBe('contract_violation')
  })

  it('session state: active with current null is accepted as the contract allows; a malformed current is not', async () => {
    expect((await make(ok({ active: false, current: null })).adapters.getSessionState()).kind).toBe('ok')
    expect((await make(ok({ active: true, current: { ...sessionStarted(), session_id: 'bad' } })).adapters.getSessionState()).kind).toBe('contract_violation')
    expect((await make(ok({ active: 'yes', current: null })).adapters.getSessionState()).kind).toBe('contract_violation')
  })

  it('summary: ended_reason outside the list is a violation; extra fields are dropped', async () => {
    expect((await make(ok(summary({ ended_reason: 'crash' }))).adapters.stopSession({ session_id: SESSION_ID })).kind).toBe('contract_violation')
    const r = await make(ok({ ...summary(), extra: 1 })).adapters.stopSession({ session_id: SESSION_ID })
    expect(r).toEqual({ kind: 'ok', label: 200, data: summary() })
  })

  it('extra fields are dropped from the pack list, device list and session', async () => {
    const r = await make(ok([{ ...device('A'), color: 'red' }])).adapters.listDevices()
    expect(r.kind === 'ok' && Object.keys(r.data[0] ?? {}).sort()).toEqual(['default_sample_rate', 'host_api', 'is_default', 'max_input_channels', 'name'])
    const s = await make(ok({ active: true, current: { ...sessionStarted(), extra: 1 }, more: 2 })).adapters.getSessionState()
    expect(s.kind === 'ok' && Object.keys(s.data.current ?? {}).sort()).toEqual(['direction', 'log_path', 'log_text', 'partials_enabled', 'pivot_used', 'session_id', 'tier'])
  })
})

describe('what is sent has exactly the contract fields', () => {
  it('probe_request', async () => {
    const t = make(ok(probeBody()))
    await t.adapters.probeDevice({ device_name: 'A', host_api: 'MME', duration_ms: 1500, extra: 1 } as never)
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/audio/probe', body: { device_name: 'A', host_api: 'MME', duration_ms: 1500 }, timeoutMs: 10000 })
    expect(Object.keys(t.http.calls[0]?.body as object).sort()).toEqual(['device_name', 'duration_ms', 'host_api'])
  })

  it('session_request (nested audio_source and direction) with the long start timeout', async () => {
    const t = make(ok(sessionStarted()))
    await t.adapters.startSession({ ...request, extra: 1 } as never)
    const body = t.http.calls[0]?.body as Record<string, unknown>
    expect(Object.keys(body).sort()).toEqual(['direction', 'log_text', 'source'])
    expect(Object.keys(body.source as object).sort()).toEqual(['device_name', 'file_path', 'host_api', 'kind', 'realtime_factor'])
    expect(Object.keys(body.direction as object).sort()).toEqual(['source_lang', 'target_lang'])
    expect(t.http.calls[0]?.timeoutMs).toBe(60000)
  })

  it('session_ref', async () => {
    const t = make(ok(summary()))
    await t.adapters.stopSession({ session_id: SESSION_ID, extra: 1 } as never)
    expect(t.http.calls[0]?.body).toEqual({ session_id: SESSION_ID })
  })

  it('MESSAGES sanity: the fakes carry distinct sentences', () => {
    expect(new Set([MESSAGES.unreachable, MESSAGES.contractViolation]).size).toBe(2)
  })
})
