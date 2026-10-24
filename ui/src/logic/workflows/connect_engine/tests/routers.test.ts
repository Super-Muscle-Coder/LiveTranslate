import { describe, expect, it, vi } from 'vitest'
import { CONNECT_ENGINE_CONFIGS } from '../configs'
import { createConnectEngineRouters } from '../routers'
import type { ConnectEngineServices } from '../services'
import { SESSION_ID } from './support'

function build() {
  const services = {
    connect: vi.fn(),
    disconnect: vi.fn(),
    subscribeState: vi.fn(),
    onFrame: vi.fn(),
    acknowledgeRender: vi.fn(() => ({ kind: 'ok' as const, view: { sent: true } })),
    rejectInput: vi.fn(() => ({
      kind: 'rejected' as const,
      origin: 'input' as const,
      code: 'INPUT_FORMAT',
      message: 'summary',
      fieldErrors: {},
    })),
  }
  const routers = createConnectEngineRouters(services as unknown as ConnectEngineServices, new RegExp(CONNECT_ENGINE_CONFIGS.sessionIdPattern))
  return { routers, services }
}

describe('acknowledgeRender', () => {
  it('valid input goes to Services unchanged', () => {
    const { routers, services } = build()
    expect(routers.acknowledgeRender({ seq: 4, sessionId: SESSION_ID })).toEqual({ kind: 'ok', view: { sent: true } })
    expect(services.acknowledgeRender).toHaveBeenCalledWith(4, SESSION_ID)
    expect(services.rejectInput).not.toHaveBeenCalled()
  })

  it.each([
    ['fractional seq', { seq: 1.5, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    ['negative seq', { seq: -1, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    ['unsafe seq', { seq: 2 ** 60, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    ['NaN seq', { seq: Number.NaN, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    ['empty session id', { seq: 1, sessionId: '' }, { sessionId: 'required' }],
    ['malformed session id', { seq: 1, sessionId: 'abc' }, { sessionId: 'violates_type_constraint' }],
    ['both wrong', { seq: -3, sessionId: '' }, { seq: 'not_integer', sessionId: 'required' }],
  ])('%s -> rejectInput with per-field codes; Services.acknowledgeRender is not called', (_name, draft, fields) => {
    const { routers, services } = build()
    const result = routers.acknowledgeRender(draft)
    expect(result.kind).toBe('rejected')
    expect(services.rejectInput).toHaveBeenCalledWith(fields)
    expect(services.acknowledgeRender).not.toHaveBeenCalled()
  })
})

describe('pass-through entries', () => {
  it('connect, disconnect, subscribeState and onFrame call the matching Services function', () => {
    const { routers, services } = build()
    void routers.connect()
    routers.disconnect()
    const l = () => undefined
    routers.subscribeState(l)
    routers.onFrame(l)
    expect(services.connect).toHaveBeenCalledOnce()
    expect(services.disconnect).toHaveBeenCalledOnce()
    expect(services.subscribeState).toHaveBeenCalledWith(l)
    expect(services.onFrame).toHaveBeenCalledWith(l)
  })
})
