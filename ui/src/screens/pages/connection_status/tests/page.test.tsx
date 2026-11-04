import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ConnectionView, ConnectEngineRouters, ViewResult } from '../../../../logic/workflows/connect_engine/routers'
import { createTranslator } from '../../../../logic/shared/i18n/translator'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { ConnectionStatusPage } from '../ConnectionStatusPage'

afterEach(cleanup)

const view = (over: Partial<ConnectionView> = {}): ConnectionView => ({
  phase: 'open',
  severity: 'ok',
  phaseLabel: 'Đã kết nối',
  statusMessage: null,
  clientIdText: 'client-xyz',
  framesReceivedText: '3',
  lastSeqText: '12',
  clockOffsetText: '5 ms',
  roundTripText: '2 ms',
  sessionText: 'Chưa có phiên',
  violationsText: '0',
  canConnect: false,
  canDisconnect: true,
  ...over,
})

function mount(connectResult: ViewResult<ConnectionView>, initial: ConnectionView = view()) {
  let push: (v: ConnectionView) => void = () => undefined
  const unsubscribe = vi.fn()
  const routers = {
    connect: vi.fn(async () => connectResult),
    disconnect: vi.fn(() => ({ kind: 'ok' as const, view: view({ phase: 'idle', severity: 'idle', phaseLabel: 'Chưa kết nối', canConnect: true, canDisconnect: false }) })),
    subscribeState: vi.fn((listener: (v: ConnectionView) => void) => {
      push = listener
      listener(initial)
      return unsubscribe
    }),
    onFrame: vi.fn(() => () => undefined),
    acknowledgeRender: vi.fn(),
  } as unknown as ConnectEngineRouters
  const utils = render(
    <LogicContext.Provider value={{ connectEngine: routers, interfaceText: createTranslator('vi') } as unknown as LogicRouters}>
      <ConnectionStatusPage />
    </LogicContext.Provider>,
  )
  return { routers, unsubscribe, push: (v: ConnectionView) => act(() => push(v)), ...utils }
}

// The app root connects; the page shows the result of a call the user asks for with the retry button.
async function pressRetry() {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Kết nối lại' }))
  })
}

describe('ConnectionStatusPage', () => {
  it('shows every fact of the view model', async () => {
    mount({ kind: 'ok', view: view() })
    await screen.findByText('Đã kết nối')
    for (const text of ['client-xyz', '3', '12', '5 ms', '2 ms', 'Chưa có phiên', '0']) {
      expect(screen.getAllByText(text).length, text).toBeGreaterThan(0)
    }
    expect(screen.getByText('Mã giao diện (client_id)')).toBeTruthy()
  })

  it('ok: no error notice is shown', async () => {
    mount({ kind: 'ok', view: view() })
    await screen.findByText('Đã kết nối')
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('rejected: shows the message in an alert', async () => {
    mount(
      { kind: 'rejected', origin: 'system', code: 'ERR_UNAUTHORIZED', message: 'Engine từ chối mã phiên.', fieldErrors: {} },
      view({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', canConnect: true, canDisconnect: true }),
    )
    await screen.findByText('Kết nối thất bại')
    await pressRetry()
    expect((await screen.findByRole('alert')).textContent).toBe('Engine từ chối mã phiên.')
  })

  it('unreachable: shows the message and lets the user try again without re-entering anything', async () => {
    const t = mount(
      { kind: 'unreachable', message: 'Không kết nối được tới engine.' },
      view({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', canConnect: true }),
    )
    await screen.findByText('Kết nối thất bại')
    await pressRetry()
    expect((await screen.findByRole('alert')).textContent).toBe('Không kết nối được tới engine.')
    const retry = screen.getByRole('button', { name: 'Kết nối lại' })
    expect((retry as HTMLButtonElement).disabled).toBe(false)
    await act(async () => {
      fireEvent.click(retry)
    })
    expect(t.routers.connect).toHaveBeenCalledTimes(2) // the first press above, and this one: the app root does the first connect
  })

  it('contract_violation: shows the message and never presents the connection as fine', async () => {
    mount(
      { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' },
      view({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', canConnect: true }),
    )
    await screen.findByText('Kết nối thất bại')
    await pressRetry()
    expect((await screen.findByRole('alert')).textContent).toBe('Engine trả về dữ liệu không đúng hợp đồng.')
    expect(screen.queryByText('Đã kết nối')).toBeNull()
  })

  it('status is not carried by colour alone: each severity has its own glyph beside the label', async () => {
    const t = mount({ kind: 'ok', view: view() })
    const glyphs = new Set<string>()
    for (const [severity, label] of [
      ['idle', 'Chưa kết nối'],
      ['working', 'Đang kết nối'],
      ['ok', 'Đã kết nối'],
      ['problem', 'Kết nối thất bại'],
    ] as const) {
      t.push(view({ severity, phaseLabel: label }))
      const badge = await screen.findByRole('status')
      expect(badge.textContent).toContain(label)
      glyphs.add((badge.textContent ?? '').replace(label, '').trim())
    }
    expect(glyphs.size).toBe(4)
  })

  it('buttons follow canConnect / canDisconnect and a busy retry cannot be pressed twice', async () => {
    const t = mount({ kind: 'ok', view: view() }, view({ canConnect: false, canDisconnect: true }))
    await screen.findByText('Đã kết nối')
    expect((screen.getByRole('button', { name: 'Kết nối lại' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('button', { name: 'Ngắt kết nối' }) as HTMLButtonElement).disabled).toBe(false)
    t.push(view({ canConnect: true, canDisconnect: false }))
    expect((screen.getByRole('button', { name: 'Kết nối lại' }) as HTMLButtonElement).disabled).toBe(false)
    expect((screen.getByRole('button', { name: 'Ngắt kết nối' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('pressing "Ngắt kết nối" calls Routers.disconnect', async () => {
    const t = mount({ kind: 'ok', view: view() })
    await screen.findByText('Đã kết nối')
    fireEvent.click(screen.getByRole('button', { name: 'Ngắt kết nối' }))
    expect(t.routers.disconnect).toHaveBeenCalled()
  })

  it('updates when the view changes and unsubscribes on unmount, leaving the connection to the app root', async () => {
    const t = mount({ kind: 'ok', view: view() })
    await screen.findByText('Đã kết nối')
    t.push(view({ framesReceivedText: '99' }))
    expect(screen.getByText('99')).toBeTruthy()
    t.unmount()
    expect(t.unsubscribe).toHaveBeenCalledOnce()
    expect(t.routers.disconnect).not.toHaveBeenCalled()
    expect(t.routers.connect).not.toHaveBeenCalled()
  })

  it('shows the failure explanation next to the badge', async () => {
    mount(
      { kind: 'ok', view: view() },
      view({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', statusMessage: 'Kết nối này đã bị thay thế.', canConnect: true }),
    )
    expect(await screen.findByText('Kết nối này đã bị thay thế.')).toBeTruthy()
  })
})
