// U-006c kit: the motion vocabulary. LevelMeter (activity / fill), RecordButton (five states), SegmentedControl (icons, sliding cell),
// IconButton, EmptyState, SubtitleLine (stable / tentative split, new words animate once, corrected text never replays).
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AlertDialog, EmptyState, IconButton, LevelMeter, RecordButton, SegmentedControl, SubtitleLine } from '../kit'
import type { RecordState } from '../kit'
import { MAX_ANIMATED_CHARS } from '../kit/components/SubtitleLine/SubtitleLine'

afterEach(cleanup)

const meter = () => document.querySelector('[data-mode]') as HTMLElement
const litBars = () => meter().querySelectorAll('[class*="barLit"]').length
const allBars = () => meter().querySelectorAll('[class*="bar"]').length

describe('LevelMeter', () => {
  it('is decoration: hidden from assistive technology (the state is told somewhere else)', () => {
    render(<LevelMeter mode="activity" label="Có tiếng nói" active={false} />)
    expect(meter().getAttribute('aria-hidden')).toBe('true')
    expect(screen.queryByRole('meter')).toBeNull()
  })

  it('activity: dances only while active; the change is a class and a data attribute, bars are not re-rendered per frame', () => {
    const { rerender } = render(<LevelMeter mode="activity" label="x" active={false} />)
    const bars = Array.from(meter().children)
    expect(meter().dataset.active).toBe('false')
    expect(meter().className).toContain('rest')
    rerender(<LevelMeter mode="activity" label="x" active />)
    expect(meter().dataset.active).toBe('true')
    expect(meter().className).toContain('active')
    expect(Array.from(meter().children)).toEqual(bars) // the same DOM nodes: React changed a class, nothing else
  })

  it('every bar carries its own height and delay as CSS variables (the motion is CSS)', () => {
    render(<LevelMeter mode="activity" label="x" active />)
    const first = meter().children[0] as HTMLElement
    expect(first.style.getPropertyValue('--h')).not.toBe('')
    expect(first.style.getPropertyValue('--i')).toBe('0')
    expect((meter().children[3] as HTMLElement).style.getPropertyValue('--i')).toBe('3')
  })

  it.each([
    [null, 0],
    [0, 0],
    [0.5, 8],
    [1, 16],
    [2, 16],
    [-1, 0],
  ])('fill: fraction %s lights %s bars (kept at both ends)', (fraction, lit) => {
    render(<LevelMeter mode="fill" label="x" fraction={fraction} />)
    expect(litBars()).toBe(lit)
    expect(allBars()).toBeGreaterThanOrEqual(16)
  })

  it('fill: warn is a class of its own, and an icon can precede the bars', () => {
    render(<LevelMeter mode="fill" label="x" fraction={0.2} tone="warn" icon="mic-off" />)
    expect(meter().className).toContain('warn')
    expect(meter().querySelector('svg')).not.toBeNull()
  })
})

describe('RecordButton', () => {
  const states: RecordState[] = ['idle', 'starting', 'listening', 'nosound', 'error']
  const glyph = (el: HTMLElement) => el.querySelector('svg')?.innerHTML ?? ''

  it('each state has its own data-state, class and glyph (the state never rests on colour alone)', () => {
    const seen = new Set<string>()
    for (const state of states) {
      const { unmount } = render(<RecordButton state={state} label="Bắt đầu" onPress={() => undefined} />)
      const button = screen.getByRole('button')
      expect(button.dataset.state).toBe(state)
      expect(button.className).toContain(state)
      seen.add(glyph(button))
      unmount()
    }
    expect(seen.size).toBe(states.length)
  })

  it('shows one word: the label; the accessible name can say more', () => {
    render(<RecordButton state="nosound" label="Dừng" ariaLabel="Dừng (không có tiếng)" onPress={() => undefined} />)
    expect(screen.getByRole('button', { name: 'Dừng (không có tiếng)' }).textContent).toBe('Dừng')
  })

  it('starting is locked and busy; pressing does nothing', () => {
    const onPress = vi.fn()
    render(<RecordButton state="starting" label="Bắt đầu" onPress={onPress} />)
    const button = screen.getByRole('button') as HTMLButtonElement
    expect(button.disabled).toBe(true)
    expect(button.getAttribute('aria-busy')).toBe('true')
    fireEvent.click(button)
    expect(onPress).not.toHaveBeenCalled()
  })

  it('busy (stopping) locks it too; idle, listening, nosound and error can be pressed', () => {
    const onPress = vi.fn()
    const { rerender } = render(<RecordButton state="listening" label="Dừng" onPress={onPress} busy />)
    expect((screen.getByRole('button') as HTMLButtonElement).disabled).toBe(true)
    for (const state of ['idle', 'listening', 'nosound', 'error'] as const) {
      rerender(<RecordButton state={state} label="x" onPress={onPress} />)
      fireEvent.click(screen.getByRole('button'))
    }
    expect(onPress).toHaveBeenCalledTimes(4)
  })
})

describe('SegmentedControl with icons', () => {
  const options = [
    { value: 'system', label: 'Theo hệ thống', icon: 'monitor' },
    { value: 'dark', label: 'Tối', icon: 'moon' },
    { value: 'light', label: 'Sáng', icon: 'sun' },
  ] as const

  it('icon segments are named by aria-label and title, draw no text; the group keeps its name when the label is hidden', () => {
    render(<SegmentedControl label="Màu" hideLabel options={options} value="dark" onChange={() => undefined} />)
    const group = screen.getByRole('radiogroup', { name: 'Màu' })
    expect(group).toBeTruthy()
    const radios = screen.getAllByRole('radio')
    expect(radios.map((r) => r.getAttribute('aria-label'))).toEqual(['Theo hệ thống', 'Tối', 'Sáng'])
    expect(radios.map((r) => r.getAttribute('title'))).toEqual(['Theo hệ thống', 'Tối', 'Sáng'])
    expect(radios.map((r) => r.textContent)).toEqual(['', '', ''])
    expect(radios.every((r) => r.querySelector('svg') !== null)).toBe(true)
    expect(screen.getByText('Màu').className).toBe('lt-visually-hidden')
  })

  it('the lit cell slides by a CSS variable (transform), it does not move with left/top', () => {
    const { rerender } = render(<SegmentedControl label="Màu" options={options} value="system" onChange={() => undefined} />)
    const group = screen.getByRole('radiogroup')
    expect(group.style.getPropertyValue('--count')).toBe('3')
    expect(group.style.getPropertyValue('--index')).toBe('0')
    rerender(<SegmentedControl label="Màu" options={options} value="light" onChange={() => undefined} />)
    expect(group.style.getPropertyValue('--index')).toBe('2')
    expect(group.querySelector('[class*="thumb"]')?.getAttribute('aria-hidden')).toBe('true')
  })

  it('arrow keys still move the choice and the focus; only the chosen radio is in the Tab order', () => {
    const onChange = vi.fn()
    render(<SegmentedControl label="Màu" options={options} value="system" onChange={onChange} />)
    const [first, second] = screen.getAllByRole('radio')
    expect(first?.getAttribute('tabindex')).toBe('0')
    expect(second?.getAttribute('tabindex')).toBe('-1')
    fireEvent.keyDown(screen.getByRole('radiogroup'), { key: 'ArrowRight' })
    expect(onChange).toHaveBeenCalledWith('dark')
    fireEvent.keyDown(screen.getByRole('radiogroup'), { key: 'ArrowLeft' })
    expect(onChange).toHaveBeenLastCalledWith('light') // wraps
  })
})

describe('IconButton and EmptyState', () => {
  it('IconButton: named and with a tooltip, no text, presses, locks when disabled or busy', () => {
    const onPress = vi.fn()
    const { rerender } = render(<IconButton label="Xóa phụ đề" icon="trash" onPress={onPress} />)
    const button = screen.getByRole('button', { name: 'Xóa phụ đề' }) as HTMLButtonElement
    expect(button.title).toBe('Xóa phụ đề')
    expect(button.textContent).toBe('')
    fireEvent.click(button)
    expect(onPress).toHaveBeenCalledOnce()
    rerender(<IconButton label="Xóa phụ đề" icon="trash" onPress={onPress} disabled />)
    expect((screen.getByRole('button') as HTMLButtonElement).disabled).toBe(true)
    rerender(<IconButton label="Làm mới" icon="refresh" onPress={onPress} busy />)
    expect(screen.getByRole('button').getAttribute('aria-busy')).toBe('true')
  })

  it('EmptyState: one glyph, hidden from assistive technology, no text', () => {
    const { container } = render(<EmptyState icon="subtitles" />)
    expect(container.querySelector('svg')).not.toBeNull()
    expect(container.firstElementChild?.getAttribute('aria-hidden')).toBe('true')
    expect(container.textContent).toBe('')
  })
})

describe('SubtitleLine: stable and tentative text, new words animate once', () => {
  const props = { translation: null, showSource: true, settled: false, sourceLang: 'vi', translationLang: null } as const
  // the leaf spans: the pieces of text (a fresh chunk wraps its pieces in one span that carries the animation)
  const spans = () => (Array.from(document.querySelectorAll('p span')) as HTMLElement[]).filter((s) => s.children.length === 0)
  const fresh = () => Array.from(document.querySelectorAll('[data-fresh="true"]')).map((s) => s.textContent)

  it('the first text on screen does not animate (a page opened mid-sentence, the preview)', () => {
    render(<SubtitleLine {...props} sourceStable="xin chào" sourceTentative=" các" />)
    expect(fresh()).toEqual([])
  })

  it('stable and tentative parts are separate elements; only the tentative one is dim', () => {
    render(<SubtitleLine {...props} sourceStable="xin chào" sourceTentative=" các" />)
    const [stable, tentative] = spans()
    expect(stable?.textContent).toBe('xin chào')
    expect(stable?.className).not.toContain('tentative')
    expect(tentative?.textContent).toBe(' các')
    expect(tentative?.className).toContain('tentative')
  })

  it.each([
    ['nothing is stable (stable_prefix_chars = 0)', '', 'xin chào', ['xin chào']],
    ['everything is stable (= the length)', 'xin chào', '', ['xin chào']],
  ])('%s: one piece, no empty element', (_n, stable, tentative, texts) => {
    render(<SubtitleLine {...props} sourceStable={stable} sourceTentative={tentative} />)
    expect(spans().map((s) => s.textContent)).toEqual(texts)
    expect(spans()[0]?.className.includes('tentative')).toBe(stable === '')
  })

  it('words that come later are fresh (animated); the words already shown are not, and they keep their element', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative="" />)
    const before = spans()[0]
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    expect(fresh()).toEqual([' chào'])
    expect(spans()[0]).toBe(before)
    expect(before?.closest('[data-fresh]')).toBeNull()
  })

  it('the words that were fresh are plain at the next change: nothing is ever animated twice', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative="" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào các" />)
    expect(fresh()).toEqual([' các'])
  })

  it('an unrelated re-render (same text) animates nothing new and removes nothing', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative="" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" settled={false} />)
    expect(fresh()).toEqual([' chào'])
  })

  it('a corrected sentence (not an extension) appears at once: no word is animated again', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chao các" />)
    expect(fresh()).toEqual([])
    rerender(<SubtitleLine {...props} sourceStable="Tôi muốn" sourceTentative="" />)
    expect(fresh()).toEqual([])
    expect(document.querySelector('p')?.textContent).toBe('Tôi muốn')
  })

  it('text that grows after a correction animates only what grew', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chao" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chao các" />)
    expect(fresh()).toEqual([' các'])
  })

  it('a burst longer than the limit appears at once', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative="" />)
    const burst = ' a'.repeat(MAX_ANIMATED_CHARS)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative={burst} />)
    expect(fresh()).toEqual([])
  })

  it('a stable boundary that moves into text already shown does not replay it', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="" sourceTentative="xin chào" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào" />)
    expect(fresh()).toEqual([])
    expect(spans().map((s) => s.textContent)).toEqual(['xin', ' chào'])
  })

  it('a stable boundary that moves INSIDE a fresh chunk keeps the animating element (it is not mounted again)', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="xin" sourceTentative="" />)
    rerender(<SubtitleLine {...props} sourceStable="xin" sourceTentative=" chào các" />)
    const animating = document.querySelector('[data-fresh]')
    rerender(<SubtitleLine {...props} sourceStable="xin chào" sourceTentative=" các" />)
    expect(document.querySelector('[data-fresh]')).toBe(animating)
  })

  it('the translation animates the same way, counted in characters (not UTF-16 units)', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="a" sourceTentative="" translation="😀" />)
    rerender(<SubtitleLine {...props} sourceStable="a" sourceTentative="" translation="😀😀" />)
    expect(fresh()).toEqual(['😀'])
  })

  it('the sentence being spoken keeps room for two rows (a class), the others do not', () => {
    const { rerender } = render(<SubtitleLine {...props} sourceStable="a" sourceTentative="" current />)
    expect(document.querySelector('p')?.className).toContain('room')
    rerender(<SubtitleLine {...props} sourceStable="a" sourceTentative="" />)
    expect(document.querySelector('p')?.className).not.toContain('room')
  })

  it('readable=false hides the line from assistive technology even when settled (the page reads the log instead)', () => {
    const { container, rerender } = render(<SubtitleLine {...props} settled sourceStable="a" sourceTentative="" />)
    expect(container.firstElementChild?.getAttribute('aria-hidden')).toBeNull()
    rerender(<SubtitleLine {...props} settled readable={false} sourceStable="a" sourceTentative="" />)
    expect(container.firstElementChild?.getAttribute('aria-hidden')).toBe('true')
  })
})

describe('V4: the focus goes into the lost-connection dialog at once', () => {
  it('on mount the one button has the focus', () => {
    render(<AlertDialog title="Sự cố" message="m" progressText={null} actionLabel="Thử lại ngay" onAction={() => undefined} busy={false} />)
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Thử lại ngay' }))
  })

  it('when the browser drops the first focus() (the page behind turned inert in the same commit), the next frame puts it there', async () => {
    const real = HTMLElement.prototype.focus
    let dropped = 0
    HTMLElement.prototype.focus = function (this: HTMLElement, ...args: Parameters<HTMLElement['focus']>) {
      if (this.textContent === 'Thử lại ngay' && dropped === 0) {
        dropped += 1
        return
      }
      real.apply(this, args)
    }
    try {
      render(<AlertDialog title="Sự cố" message="m" progressText={null} actionLabel="Thử lại ngay" onAction={() => undefined} busy={false} />)
      expect(dropped).toBe(1)
      expect(document.activeElement).toBe(document.body) // the state the hand check saw
      await new Promise((r) => setTimeout(r, 60))
      expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Thử lại ngay' }))
    } finally {
      HTMLElement.prototype.focus = real
    }
  })
})

describe('V6: the dialog keeps the focus while it is open (the focus must not stay on BODY)', () => {
  const dialog = () => <AlertDialog title="Sự cố" message="m" progressText={null} actionLabel="Thử lại ngay" onAction={() => undefined} busy={false} />
  const retry = () => screen.getByRole('button', { name: 'Thử lại ngay' })
  const wait = (ms: number) => act(async () => void (await new Promise((r) => setTimeout(r, ms))))
  const realFocus = HTMLElement.prototype.focus
  afterEach(() => {
    HTMLElement.prototype.focus = realFocus
  })
  // A browser that drops focus() on the dialog button for `ms` (the page behind turned inert and the focus fix-up is still running)
  const dropFocusFor = (ms: number) => {
    const until = Date.now() + ms
    HTMLElement.prototype.focus = function (this: HTMLElement, ...args: Parameters<HTMLElement['focus']>) {
      if (this.textContent === 'Thử lại ngay' && Date.now() < until) return
      realFocus.apply(this, args)
    }
  }

  it('the page behind had the focus and loses it (focus falls to BODY, focusout fires): the focus goes to the button', async () => {
    const outside = document.createElement('button')
    document.body.append(outside)
    outside.focus()
    dropFocusFor(100)
    render(dialog())
    expect(document.activeElement).toBe(outside) // focus() was dropped
    act(() => outside.blur()) // the browser blurs the element that became inert: the focus falls to BODY
    expect(document.activeElement).toBe(document.body)
    await wait(450) // the late claim comes after the drop window
    expect(document.activeElement).toBe(retry())
    outside.remove()
  })

  it('something moves the focus away later (to BODY): the dialog takes it back at once', async () => {
    render(dialog())
    expect(document.activeElement).toBe(retry())
    await wait(450) // the claims of the first moments are over: only the watching can bring the focus back now
    act(() => (document.activeElement as HTMLElement).blur())
    expect(document.activeElement).toBe(document.body)
    await wait(20)
    expect(document.activeElement).toBe(retry())
  })

  it('focus on the body and no focusout at all (nothing to react to): the late claim still brings it in', async () => {
    dropFocusFor(100)
    render(dialog())
    expect(document.activeElement).toBe(document.body)
    await wait(450)
    expect(document.activeElement).toBe(retry())
  })

  it('Tab pressed on the body goes to the one button and is not left to the page behind', async () => {
    render(dialog())
    act(() => (document.activeElement as HTMLElement).blur())
    const event = new KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true })
    act(() => void document.body.dispatchEvent(event))
    expect(event.defaultPrevented).toBe(true)
    expect(document.activeElement).toBe(retry())
  })

  it('after the dialog is gone the document is left alone: no listener keeps pulling the focus', async () => {
    const { unmount } = render(dialog())
    unmount()
    const outside = document.createElement('button')
    document.body.append(outside)
    outside.focus()
    act(() => outside.blur())
    await wait(450)
    expect(document.activeElement).toBe(document.body)
    outside.remove()
  })
})
