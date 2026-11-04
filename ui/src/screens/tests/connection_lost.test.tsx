// U-006b R5: the dialog over the whole window when the connection to the engine is lost.
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AppRoot } from '../app_root'
import { GRACE_MS, SCREEN_SETTINGS, connection, mountPage } from '../pages/session/tests/support'
import { unlisted, visibleStrings } from '../../tests/visible_text_support'

vi.mock('../navigation', async () => {
  return {
    NAVIGATION: [
      { key: 'session', title: 'Mở phiên', layout: 'main', inMenu: true, page: () => <button type="button">trong trang</button> },
    ],
  }
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const PAGES = ['session']
const OPEN = connection()
const CONNECTING = connection({ phase: 'connecting', severity: 'working', phaseLabel: 'Đang kết nối' })
const RECONNECTING = connection({ phase: 'reconnecting', severity: 'working', phaseLabel: 'Đang nối lại' })
const FAILED = connection({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', statusMessage: 'ERR_TECH seq 12 rtf' })

const d2 = () => screen.getByRole('alertdialog')
const dialog = () => screen.queryByRole('alertdialog', { name: 'Ứng dụng đang gặp sự cố' })
const shellInert = () => document.querySelector('[inert]') !== null
async function start(first: ReturnType<typeof connection>) {
  vi.useFakeTimers()
  const t = mountPage(<AppRoot enabledPages={PAGES} settings={SCREEN_SETTINGS} />, { connection: first })
  await act(async () => undefined)
  return t
}
const advance = (ms: number) =>
  act(async () => {
    vi.advanceTimersByTime(ms)
  })

describe('a normal start never flashes the dialog', () => {
  it('the connection is open at once: no dialog, now or after the grace time', async () => {
    await start(OPEN)
    expect(dialog()).toBeNull()
    await advance(GRACE_MS * 3)
    expect(dialog()).toBeNull()
    expect(shellInert()).toBe(false)
  })

  it('connecting, then open within the grace time: no dialog at any moment, and none when the grace time ends', async () => {
    const t = await start(CONNECTING)
    expect(dialog()).toBeNull()
    await advance(400)
    expect(dialog()).toBeNull()
    t.pushConnection(OPEN)
    await advance(GRACE_MS * 3)
    expect(dialog()).toBeNull()
  })

  it('a first attempt that is still not open when the grace time is over shows the dialog, not before', async () => {
    await start(CONNECTING)
    await advance(GRACE_MS - 1)
    expect(dialog()).toBeNull()
    await advance(1)
    expect(dialog()).not.toBeNull()
  })
})

describe('a connection lost after it had been open', () => {
  it('shows the dialog at once, freezes the page behind it, puts the focus on the button; the words are the configured ones', async () => {
    const t = await start(OPEN)
    t.pushConnection(RECONNECTING)
    const d = dialog()
    expect(d).not.toBeNull()
    expect(d?.getAttribute('aria-modal')).toBe('true')
    expect(d?.textContent).toContain(LOST.message)
    expect(dialog()?.querySelector('[role="status"]')).toBeNull() // S9: one sentence, no second "reconnecting" line
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Thử lại ngay' }))
    expect(shellInert()).toBe(true)
    expect(document.querySelector('[inert]')?.contains(screen.getByRole('button', { name: 'trong trang' }))).toBe(true)
    expect(document.querySelector('[inert]')?.contains(d)).toBe(false)
  })

  it('Escape does not close it', async () => {
    const t = await start(OPEN)
    t.pushConnection(RECONNECTING)
    fireEvent.keyDown(screen.getByRole('alertdialog'), { key: 'Escape' })
    expect(dialog()).not.toBeNull()
  })

  it('goes by itself when the connection opens again: the page is live again and the focus is back where it was', async () => {
    const t = await start(OPEN)
    screen.getByRole('button', { name: 'trong trang' }).focus()
    t.pushConnection(RECONNECTING)
    expect(dialog()).not.toBeNull()
    t.pushConnection(OPEN)
    expect(dialog()).toBeNull()
    expect(shellInert()).toBe(false)
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'trong trang' }))
  })

  it('"Thử lại ngay" asks for one attempt per press, shows it is busy meanwhile, and does not ask twice', async () => {
    const t = await start(OPEN)
    let finish: (v: { kind: 'ok'; view: object }) => void = () => undefined
    t.retryNow.mockImplementation(() => new Promise<{ kind: 'ok'; view: object }>((resolve) => (finish = resolve)))
    t.pushConnection(RECONNECTING)
    const retry = screen.getByRole('button', { name: 'Thử lại ngay' })
    await act(async () => {
      fireEvent.click(retry)
    })
    expect(t.retryNow).toHaveBeenCalledTimes(1)
    expect(retry.getAttribute('aria-busy')).toBe('true')
    fireEvent.click(retry)
    expect(t.retryNow).toHaveBeenCalledTimes(1)
    await act(async () => finish({ kind: 'ok', view: {} }))
    expect(retry.getAttribute('aria-busy')).toBe('false')
    await act(async () => {
      fireEvent.click(retry)
    })
    expect(t.retryNow).toHaveBeenCalledTimes(2)
  })
})

describe('a connection that gave up', () => {
  it('shows the dialog at once even at a fresh start, with no turning "reconnecting" line, and never the technical status text', async () => {
    await start(FAILED)
    expect(dialog()).not.toBeNull()
    expect(d2().textContent).toContain(LOST.giveUp) // 'trying' would be false once it gave up
    expect(d2().textContent).not.toContain(LOST.message)
    expect(document.body.textContent).not.toMatch(/ERR_|seq|rtf/)
  })
})

// U-006c S9/S2: the dialog says three things only, and the third changes when the connection has given up.
// The words of the dialog are dictionary sentences (U-007a); the test reads them in Vietnamese.
const LOST = {
  title: 'Ứng dụng đang gặp sự cố',
  message: 'Đang thử kết nối lại.',
  giveUp: 'Không kết nối lại được. Hãy đóng rồi mở lại ứng dụng.',
  retryLabel: 'Thử lại ngay',
}

describe('what the dialog shows', () => {
  it('trying: the title, one sentence, one button (no second "reconnecting" line, no long description)', async () => {
    const t = await start(OPEN)
    t.pushConnection(RECONNECTING)
    const c = LOST
    expect(unlisted(visibleStrings(d2()), { [c.title]: '(warning title)', [c.message]: '(the one sentence)', [c.retryLabel]: '(name) the one button' })).toEqual([])
    expect(visibleStrings(d2())).toContain(c.message)
  })

  it('given up: the sentence is true (no "trying"), and the button is still there', async () => {
    await start(FAILED)
    const c = LOST
    expect(unlisted(visibleStrings(d2()), { [c.title]: '(warning title)', [c.giveUp]: '(the one sentence)', [c.retryLabel]: '(name) the one button' })).toEqual([])
  })
})
