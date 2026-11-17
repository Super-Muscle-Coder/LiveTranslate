import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, SESSION_ID, errorBody, labelled, ok, sessionStarted, unreachable } from '../../../shared/tests/fakes'
import { FakeHttp } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import { createChooseSessionAdapters } from '../adapters'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import { device, support } from './support'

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
  lanes: [{ source_lang: 'vi', target_langs: ['en'] }],
  log_text: false,
}

describe('every declared label of every endpoint', () => {
  const cases: Array<[string, (a: ReturnType<typeof make>['adapters']) => Promise<{ kind: string }>, Array<[number, unknown]>]> = [
    ['listDevices', (a) => a.listDevices(), [[200, [device('A')]]]],
    ['probeDevice', (a) => a.probeDevice({ device_name: null, host_api: null, duration_ms: 1500 }), [[200, probeBody()], [400, errorBody('ERR_VALIDATION')], [424, errorBody('ERR_DEVICE_UNAVAILABLE')]]],
    ['getLanguageSupport', (a) => a.getLanguageSupport(), [[200, support()]]],
    ['getSessionState', (a) => a.getSessionState(), [[200, { active: true, current: sessionStarted() }]]],
    ['startSession', (a) => a.startSession(request), [
      [200, sessionStarted()], [400, errorBody('ERR_VALIDATION')], [404, errorBody('ERR_PACK_MISSING')], [409, errorBody('ERR_CONFLICT')],
      [422, errorBody('ERR_PACK_INVALID')], [424, errorBody('ERR_DEVICE_UNAVAILABLE')], [503, errorBody('ERR_NOT_READY')],
    ]],
    ['stopSession', (a) => a.stopSession({ session_id: SESSION_ID }), [[200, summary()], [400, errorBody('ERR_VALIDATION')], [404, errorBody('ERR_NOT_FOUND')]]],
    ['setActiveLane', (a) => a.setActiveLane({ session_id: SESSION_ID, lane_id: 2 }), [
      [200, { active_lane_id: 2 }], [400, errorBody('ERR_VALIDATION')], [404, errorBody('ERR_NOT_FOUND')], [409, errorBody('ERR_CONFLICT')],
    ]],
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

  it('language support: a code that is not two lowercase letters, or a missing list, is a contract violation', async () => {
    const read = (body: unknown) => make(ok(body)).adapters.getLanguageSupport()
    expect((await read(support())).kind).toBe('ok')
    expect((await read(support({ speech_languages: ['vie'] }))).kind).toBe('contract_violation')
    expect((await read(support({ reachable: [{ source_lang: 'vi', target_lang: 'EN' }] }))).kind).toBe('contract_violation')
    expect((await read({ speech_languages: ['vi'] })).kind).toBe('contract_violation')
  })

  it('language support: extra fields are dropped', async () => {
    const r = await make(ok({ ...support(), extra: 1 })).adapters.getLanguageSupport()
    expect(r.kind === 'ok' && Object.keys(r.data).sort()).toEqual(['reachable', 'speech_languages'])
  })

  it('session_started: lanes are read (1..max_lanes); none, too many, lane_id 0 or a missing ready flag are contract violations', async () => {
    const lane = (n: number) => ({ lane_id: n, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true })
    const read = (over: Record<string, unknown>) => make(ok({ active: true, current: sessionStarted(over) })).adapters.getSessionState()
    expect((await read({ lanes: [lane(1), lane(2)], active_lane_id: null })).kind).toBe('ok')
    expect((await read({ lanes: [] })).kind).toBe('contract_violation')
    expect((await read({ lanes: [lane(1), lane(2), lane(3)], active_lane_id: null })).kind).toBe('ok')
    expect((await read({ lanes: [lane(1), lane(2), lane(3), lane(4)] })).kind).toBe('contract_violation')
    expect((await read({ lanes: [lane(0)] })).kind).toBe('contract_violation')
    expect((await read({ lanes: [{ ...lane(1), ready: undefined }] })).kind).toBe('contract_violation')
    expect((await read({ active_lane_id: 0 })).kind).toBe('contract_violation')
  })

  it('numbers must be safe integers', async () => {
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

  it('extra fields are dropped from the device list and session', async () => {
    const r = await make(ok([{ ...device('A'), color: 'red' }])).adapters.listDevices()
    expect(r.kind === 'ok' && Object.keys(r.data[0] ?? {}).sort()).toEqual(['default_sample_rate', 'host_api', 'is_default', 'max_input_channels', 'name'])
    const s = await make(ok({ active: true, current: { ...sessionStarted(), extra: 1 }, more: 2 })).adapters.getSessionState()
    expect(s.kind === 'ok' && Object.keys(s.data.current ?? {}).sort()).toEqual(['active_lane_id', 'lanes', 'log_path', 'log_text', 'partials_enabled', 'session_id', 'tier'])
  })
})

describe('what is sent has exactly the contract fields', () => {
  it('probe_request', async () => {
    const t = make(ok(probeBody()))
    await t.adapters.probeDevice({ device_name: 'A', host_api: 'MME', duration_ms: 1500, extra: 1 } as never)
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/audio/probe', body: { device_name: 'A', host_api: 'MME', duration_ms: 1500 }, timeoutMs: 10000 })
    expect(Object.keys(t.http.calls[0]?.body as object).sort()).toEqual(['device_name', 'duration_ms', 'host_api'])
  })

  it('session_request (nested audio_source and lanes) with the long start timeout', async () => {
    const t = make(ok(sessionStarted()))
    await t.adapters.startSession({ ...request, extra: 1 } as never)
    const body = t.http.calls[0]?.body as Record<string, unknown>
    expect(Object.keys(body).sort()).toEqual(['lanes', 'log_text', 'source'])
    expect(Object.keys(body.source as object).sort()).toEqual(['device_name', 'file_path', 'host_api', 'kind', 'realtime_factor'])
    expect(Object.keys((body.lanes as object[])[0] as object).sort()).toEqual(['source_lang', 'target_langs'])
    expect(t.http.calls[0]?.timeoutMs).toBe(60000)
  })

  it('session_ref', async () => {
    const t = make(ok(summary()))
    await t.adapters.stopSession({ session_id: SESSION_ID, extra: 1 } as never)
    expect(t.http.calls[0]?.body).toEqual({ session_id: SESSION_ID })
  })

  it('lane_switch_request: exactly session_id and lane_id (a number, or null to pause), the declared timeout, POST /session/lane', async () => {
    const t = make(ok({ active_lane_id: null }))
    await t.adapters.setActiveLane({ session_id: SESSION_ID, lane_id: null, extra: 1 } as never)
    expect(t.http.calls[0]).toMatchObject({ method: 'POST', path: '/session/lane', body: { session_id: SESSION_ID, lane_id: null }, timeoutMs: 10000 })
    expect(Object.keys(t.http.calls[0]?.body as object).sort()).toEqual(['lane_id', 'session_id'])
  })

  it('lane_switch_result: a lane id (1 or more) or null; anything else, or a missing field, is a contract violation; extra fields are dropped', async () => {
    const read = (body: unknown) => make(ok(body)).adapters.setActiveLane({ session_id: SESSION_ID, lane_id: 1 })
    const good = await read({ active_lane_id: 1, extra: 1 })
    expect(good.kind === 'ok' && good.data).toEqual({ active_lane_id: 1 })
    const none = await read({ active_lane_id: null })
    expect(none.kind === 'ok' && none.data).toEqual({ active_lane_id: null })
    expect((await read({ active_lane_id: 0 })).kind).toBe('contract_violation')
    expect((await read({ active_lane_id: '1' })).kind).toBe('contract_violation')
    expect((await read({})).kind).toBe('contract_violation')
  })

  it('MESSAGES sanity: the fakes carry distinct sentences', () => {
    expect(new Set([MESSAGES.unreachable, MESSAGES.contractViolation]).size).toBe(2)
  })
})
