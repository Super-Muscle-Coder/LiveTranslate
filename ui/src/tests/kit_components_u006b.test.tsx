// U-006b kit components: Slider, SegmentedControl, Switch, AlertDialog (and the `inert` of AppShell).
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AlertDialog, AppShell, SegmentedControl, Slider, Switch } from '../kit'

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

function SliderHarness({ onCommit, delay = 600, disabled = false }: { onCommit: (v: number) => void; delay?: number; disabled?: boolean }) {
  const [value, setValue] = useState(100)
  return (
    <Slider
      id="s"
      label="Cỡ chữ"
      valueText={`${value}%`}
      value={value}
      min={50}
      max={300}
      step={10}
      onPreview={setValue}
      onCommit={onCommit}
      commitDelayMs={delay}
      disabled={disabled}
    />
  )
}
const input = () => screen.getByRole('slider', { name: 'Cỡ chữ' }) as HTMLInputElement

describe('Slider', () => {
  it('is a range input named by its label, with the value as text and its range', () => {
    render(<SliderHarness onCommit={() => undefined} />)
    expect([input().min, input().max, input().step, input().value]).toEqual(['50', '300', '10', '100'])
    expect(input().getAttribute('aria-valuetext')).toBe('100%')
    expect(screen.getByText('100%')).toBeTruthy()
  })

  it('moving shows the value at once and commits nothing', () => {
    const commit = vi.fn()
    render(<SliderHarness onCommit={commit} />)
    fireEvent.change(input(), { target: { value: '170' } })
    expect(input().value).toBe('170')
    expect(screen.getByText('170%')).toBeTruthy()
    expect(commit).not.toHaveBeenCalled()
  })

  it('releasing the pointer commits once with the last value; a second release commits nothing', () => {
    const commit = vi.fn()
    render(<SliderHarness onCommit={commit} />)
    for (const v of [110, 150, 190]) fireEvent.change(input(), { target: { value: String(v) } })
    fireEvent.pointerUp(input())
    fireEvent.pointerUp(input())
    expect(commit).toHaveBeenCalledTimes(1)
    expect(commit).toHaveBeenCalledWith(190)
  })

  it('a release or a blur without any movement commits nothing', () => {
    const commit = vi.fn()
    render(<SliderHarness onCommit={commit} />)
    fireEvent.pointerUp(input())
    fireEvent.blur(input())
    expect(commit).not.toHaveBeenCalled()
  })

  it('keys: the commit follows once they were still for the delay; every key press starts the wait again', () => {
    vi.useFakeTimers()
    const commit = vi.fn()
    render(<SliderHarness onCommit={commit} delay={500} />)
    fireEvent.change(input(), { target: { value: '110' } })
    fireEvent.keyUp(input(), { key: 'ArrowRight' })
    act(() => {
      vi.advanceTimersByTime(499)
    })
    fireEvent.change(input(), { target: { value: '120' } })
    fireEvent.keyUp(input(), { key: 'ArrowRight' })
    act(() => {
      vi.advanceTimersByTime(499)
    })
    expect(commit).not.toHaveBeenCalled()
    act(() => {
      vi.advanceTimersByTime(1)
    })
    expect(commit).toHaveBeenCalledTimes(1)
    expect(commit).toHaveBeenCalledWith(120)
  })

  it('a pointer release after the keys commits at once and the pending wait does not commit again', () => {
    vi.useFakeTimers()
    const commit = vi.fn()
    render(<SliderHarness onCommit={commit} delay={500} />)
    fireEvent.change(input(), { target: { value: '130' } })
    fireEvent.keyUp(input(), { key: 'ArrowRight' })
    fireEvent.pointerUp(input())
    act(() => {
      vi.advanceTimersByTime(5000)
    })
    expect(commit).toHaveBeenCalledTimes(1)
  })

  it('removing it cancels the wait (no commit after it is gone)', () => {
    vi.useFakeTimers()
    const commit = vi.fn()
    const { unmount } = render(<SliderHarness onCommit={commit} delay={500} />)
    fireEvent.change(input(), { target: { value: '130' } })
    fireEvent.keyUp(input(), { key: 'ArrowRight' })
    unmount()
    act(() => {
      vi.advanceTimersByTime(5000)
    })
    expect(commit).not.toHaveBeenCalled()
  })

  it('disabled', () => {
    render(<SliderHarness onCommit={() => undefined} disabled />)
    expect(input().disabled).toBe(true)
  })
})

const OPTIONS = [
  { value: 'system', label: 'Theo hệ thống' },
  { value: 'dark', label: 'Tối' },
  { value: 'light', label: 'Sáng' },
]

describe('SegmentedControl', () => {
  it('is a radiogroup named by its label; the chosen radio is checked and the only one in the Tab order', () => {
    render(<SegmentedControl label="Màu" options={OPTIONS} value="dark" onChange={() => undefined} />)
    const group = screen.getByRole('radiogroup', { name: 'Màu' })
    expect(group).toBeTruthy()
    const radios = screen.getAllByRole('radio')
    expect(radios.map((r) => r.getAttribute('aria-checked'))).toEqual(['false', 'true', 'false'])
    expect(radios.map((r) => r.tabIndex)).toEqual([-1, 0, -1])
  })

  it('a click chooses; arrows move to the next / previous and wrap', () => {
    const change = vi.fn()
    render(<SegmentedControl label="Màu" options={OPTIONS} value="light" onChange={change} />)
    fireEvent.click(screen.getByRole('radio', { name: 'Tối' }))
    expect(change).toHaveBeenLastCalledWith('dark')
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Sáng' }), { key: 'ArrowRight' })
    expect(change).toHaveBeenLastCalledWith('system')
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Sáng' }), { key: 'ArrowLeft' })
    expect(change).toHaveBeenLastCalledWith('dark')
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Sáng' }), { key: 'a' })
    expect(change).toHaveBeenCalledTimes(3)
  })

  it('disabled', () => {
    render(<SegmentedControl label="Màu" options={OPTIONS} value="dark" onChange={() => undefined} disabled />)
    for (const r of screen.getAllByRole('radio')) expect((r as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('Switch', () => {
  it('is a switch named by its label and described by its sentence', () => {
    render(<Switch label="Hiện câu gốc" description="Hiện lời nói gốc" checked onChange={() => undefined} />)
    const s = screen.getByRole('switch', { name: 'Hiện câu gốc' })
    expect(s.getAttribute('aria-checked')).toBe('true')
    expect(s.getAttribute('aria-describedby')).toBeTruthy()
    expect(document.getElementById(s.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Hiện lời nói gốc')
  })

  it('a click asks for the opposite; off is aria-checked false; no sentence, no description', () => {
    const change = vi.fn()
    render(<Switch label="X" checked={false} onChange={change} />)
    const s = screen.getByRole('switch', { name: 'X' })
    expect(s.getAttribute('aria-checked')).toBe('false')
    expect(s.getAttribute('aria-describedby')).toBeNull()
    fireEvent.click(s)
    expect(change).toHaveBeenCalledWith(true)
  })

  it('disabled does not ask', () => {
    const change = vi.fn()
    render(<Switch label="X" checked onChange={change} disabled />)
    fireEvent.click(screen.getByRole('switch', { name: 'X' }))
    expect(change).not.toHaveBeenCalled()
  })
})

describe('AlertDialog', () => {
  const dialog = (over: Partial<Parameters<typeof AlertDialog>[0]> = {}) => (
    <AlertDialog title="Sự cố" message="Mô tả sự cố." progressText="Đang thử…" actionLabel="Thử lại ngay" onAction={() => undefined} busy={false} {...over} />
  )

  it('is a modal alertdialog named by its title and described by its message', () => {
    render(dialog())
    const d = screen.getByRole('alertdialog', { name: 'Sự cố' })
    expect(d.getAttribute('aria-modal')).toBe('true')
    expect(document.getElementById(d.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Mô tả sự cố.')
    expect(screen.getByText('Đang thử…')).toBeTruthy()
  })

  it('the focus goes to its one button, and Tab and Escape keep it there (nothing to dismiss to)', () => {
    render(dialog())
    const button = screen.getByRole('button', { name: 'Thử lại ngay' })
    expect(document.activeElement).toBe(button)
    fireEvent.keyDown(screen.getByRole('alertdialog'), { key: 'Tab' })
    fireEvent.keyDown(screen.getByRole('alertdialog'), { key: 'Escape' })
    expect(document.activeElement).toBe(button)
    expect(screen.getByRole('alertdialog')).toBeTruthy()
  })

  it('the focus returns to where it was when the dialog goes', () => {
    const { rerender } = render(
      <>
        <button type="button">opener</button>
      </>,
    )
    const opener = screen.getByRole('button', { name: 'opener' })
    opener.focus()
    rerender(
      <>
        <button type="button">opener</button>
        {dialog()}
      </>,
    )
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Thử lại ngay' }))
    rerender(
      <>
        <button type="button">opener</button>
      </>,
    )
    expect(document.activeElement).toBe(opener)
  })

  it('the button acts once per press; while busy it does nothing, shows it, and keeps the focus', () => {
    const action = vi.fn()
    const { rerender } = render(dialog({ onAction: action }))
    fireEvent.click(screen.getByRole('button', { name: 'Thử lại ngay' }))
    expect(action).toHaveBeenCalledTimes(1)
    rerender(dialog({ onAction: action, busy: true }))
    const busy = screen.getByRole('button', { name: 'Thử lại ngay' })
    expect(busy.getAttribute('aria-busy')).toBe('true')
    expect(busy.getAttribute('aria-disabled')).toBe('true')
    expect(document.activeElement).toBe(busy)
    fireEvent.click(busy)
    expect(action).toHaveBeenCalledTimes(1)
  })

  it('no progress line when progressText is null', () => {
    render(dialog({ progressText: null }))
    expect(screen.queryByRole('status')).toBeNull()
  })
})

describe('AppShell inert', () => {
  it('inert freezes the shell; by default it is not inert', () => {
    const { container, rerender } = render(<AppShell nav={<nav>n</nav>}>page</AppShell>)
    expect(container.firstElementChild?.hasAttribute('inert')).toBe(false)
    rerender(
      <AppShell nav={<nav>n</nav>} inert>
        page
      </AppShell>,
    )
    expect(container.firstElementChild?.hasAttribute('inert')).toBe(true)
  })
})
