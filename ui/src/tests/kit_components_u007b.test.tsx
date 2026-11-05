// U-007b kit components: ChoiceToggles (language buttons) and PageKeys (shortcut keys of the page).
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ChoiceToggles, PageKeys } from '../kit'

afterEach(cleanup)

const options = [
  { value: 'a', label: 'Một', ariaLabel: 'Chọn một', keyHint: '1', pressed: true, waiting: false },
  { value: 'b', label: 'Hai', keyHint: '2', pressed: false, waiting: true, waitingTitle: 'Đang chuẩn bị' },
]

describe('ChoiceToggles', () => {
  it('a named group of buttons; aria-pressed follows the state; a waiting one is disabled, busy, titled and shows a marker', () => {
    render(<ChoiceToggles label="Nhóm" options={options} onToggle={() => undefined} />)
    expect(screen.getByRole('group', { name: 'Nhóm' })).toBeTruthy()
    const one = screen.getByRole('button', { name: 'Chọn một' }) as HTMLButtonElement
    expect(one.getAttribute('aria-pressed')).toBe('true')
    const two = screen.getByRole('button', { name: /Hai/ }) as HTMLButtonElement
    expect(two.getAttribute('aria-pressed')).toBe('false')
    expect(two.disabled).toBe(true)
    expect(two.getAttribute('aria-busy')).toBe('true')
    expect(two.title).toBe('Đang chuẩn bị')
    expect(two.textContent).toContain('◐')
    expect(one.textContent).not.toContain('◐')
  })

  it('a click gives the value; a waiting button gives nothing; the key hint is drawn but hidden from assistive technology', () => {
    const onToggle = vi.fn()
    render(<ChoiceToggles label="Nhóm" options={options} onToggle={onToggle} />)
    fireEvent.click(screen.getByRole('button', { name: 'Chọn một' }))
    fireEvent.click(screen.getByRole('button', { name: /Hai/ }))
    expect(onToggle.mock.calls).toEqual([['a']])
    const hint = screen.getByText('1')
    expect(hint.getAttribute('aria-hidden')).toBe('true')
  })
})

describe('PageKeys', () => {
  it('hears the keys of the whole page while active, and not before or after', () => {
    const down = vi.fn()
    const up = vi.fn()
    const view = render(<PageKeys active={false} onKeyDown={down} onKeyUp={up} />)
    fireEvent.keyDown(document.body, { key: 'a' })
    expect(down).not.toHaveBeenCalled()
    view.rerender(<PageKeys active onKeyDown={down} onKeyUp={up} />)
    act(() => {
      fireEvent.keyDown(document.body, { key: 'b' })
      fireEvent.keyUp(document.body, { key: 'b' })
    })
    expect(down).toHaveBeenCalledTimes(1)
    expect(up).toHaveBeenCalledTimes(1)
    view.unmount()
    fireEvent.keyDown(document.body, { key: 'c' })
    expect(down).toHaveBeenCalledTimes(1)
  })

  it('uses the newest handler without listening twice', () => {
    const first = vi.fn()
    const second = vi.fn()
    const view = render(<PageKeys active onKeyDown={first} />)
    view.rerender(<PageKeys active onKeyDown={second} />)
    fireEvent.keyDown(document.body, { key: 'x' })
    expect(first).not.toHaveBeenCalled()
    expect(second).toHaveBeenCalledTimes(1)
  })
})
