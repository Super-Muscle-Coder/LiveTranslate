// U-008 step 1: Start is really locked below two languages, a fixed hint says why (and is tied to the button), and the Space / 1-9
// keys still work around the languages list.
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionPage } from '../SessionPage'
import { conversationOf, mountPage, openSettings, running, setupView, stubFrames } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const start = () => screen.getByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement
const dropdown = () => screen.getByRole('button', { name: /Ngôn ngữ tham gia/ }) as HTMLButtonElement
const prepared = (over: Parameters<typeof setupView>[0]) => ({ prepare: vi.fn(async () => ({ kind: 'ok', view: setupView(over) })) })
const click = async (el: HTMLElement) => {
  await act(async () => {
    fireEvent.click(el)
  })
}
const HINT = 'Chọn ít nhất 2 ngôn ngữ'

describe('Start below two languages', () => {
  it('one language: Start is disabled, the fixed hint is on the page and the button is described by it', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation', selectedConversationLanguages: ['vi'], conversation: conversationOf(['vi']) }) })
    await ready()
    expect(start().disabled).toBe(true)
    const hint = screen.getByText(HINT)
    expect(hint.closest('p')?.id).toBeTruthy()
    expect(start().getAttribute('aria-describedby')).toBe(hint.closest('p')?.id)
    expect(dropdown().textContent).toContain('VI')
  })

  it('no language: the hint, Start disabled; two languages: no hint, Start live, no description', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation', selectedConversationLanguages: [], conversation: conversationOf([]) }) })
    await ready()
    expect(start().disabled).toBe(true)
    expect(screen.getByText(HINT)).toBeTruthy()
    expect(dropdown().textContent).toContain('Chưa chọn')
    await click(dropdown())
    await click(screen.getByRole('checkbox', { name: 'Tiếng Việt' }))
    await click(screen.getByRole('checkbox', { name: 'Tiếng Anh' }))
    expect(screen.queryByText(HINT)).toBeNull()
    expect(start().disabled).toBe(false)
    expect(start().hasAttribute('aria-describedby')).toBe(false)
    expect(dropdown().textContent).toContain('VI, EN')
  })

  it('one way never shows the hint, whatever the conversation set holds', async () => {
    mount({ fakes: prepared({ selectedMode: 'one_way', selectedConversationLanguages: ['vi'], conversation: conversationOf(['vi']) }) })
    await ready()
    expect(screen.queryByText(HINT)).toBeNull()
    expect(start().disabled).toBe(false)
  })

  it('no floating message: the hint is a status line, not an alert', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation', selectedConversationLanguages: ['vi'], conversation: conversationOf(['vi']) }) })
    await ready()
    expect(screen.getByText(HINT).closest('p')?.getAttribute('role')).toBe('status')
    expect(screen.queryAllByRole('alert')).toHaveLength(0)
  })
})

describe('shortcut keys around the languages list', () => {
  const options = [
    { laneId: 1, language: 'vi', label: 'Tiếng Việt', ready: true, listening: true },
    { laneId: 2, language: 'en', label: 'Tiếng Anh', ready: true, listening: false },
  ]
  const live = { ...running, listenOptions: options, listeningText: 'Đang nghe: Tiếng Việt.', sessionLanguages: ['vi', 'en'] }
  const key = (k: string, target: Element | null = null) =>
    act(() => {
      fireEvent.keyDown(target ?? document.body, { key: k })
    })

  it('while a conversation runs the list button is locked and Space / 1 work with the focus outside it', async () => {
    const t = mount({ session: live, fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    openSettings() // U-014: collapsed while running; the arrow opens the locked settings
    expect(dropdown().disabled).toBe(true)
    key(' ')
    expect(t.chooseSession.pressNext).toHaveBeenCalledTimes(1)
    key('2')
    expect(t.chooseSession.pressPosition).toHaveBeenCalledWith(2)
  })

  it('a box of the list keeps its own Space and digits (nothing reaches the logic tier)', async () => {
    const t = mount({ fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    await click(dropdown())
    const box = screen.getByRole('checkbox', { name: 'Tiếng Việt' })
    key(' ', box)
    key('1', box)
    expect(t.chooseSession.pressNext).not.toHaveBeenCalled()
    expect(t.chooseSession.pressPosition).not.toHaveBeenCalled()
  })
})
