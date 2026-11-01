import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { FollowScroll } from '../kit'

const RESUME = 10_000

// jsdom has no layout: the geometry of the scrolling element is defined by hand.
function geometry(el: HTMLElement, over: { scrollHeight?: number; clientHeight?: number; scrollTop?: number }) {
  Object.defineProperty(el, 'scrollHeight', { value: over.scrollHeight ?? 1000, configurable: true })
  Object.defineProperty(el, 'clientHeight', { value: over.clientHeight ?? 500, configurable: true })
  el.scrollTop = over.scrollTop ?? 500
}

function setup() {
  const view = (count: number, key: string) => (
    <FollowScroll label="Dòng" jumpLabel="Câu mới nhất" itemCount={count} changeKey={key} resumeAfterMs={RESUME}>
      <p>nội dung</p>
    </FollowScroll>
  )
  const utils = render(view(1, 'a'))
  const el = screen.getByRole('group', { name: 'Dòng' })
  // the mount itself scrolled to the end and marked it as its own: let that mark expire, as time would
  act(() => {
    vi.advanceTimersByTime(1000)
  })
  const scrollTo = vi.fn()
  ;(el as unknown as { scrollTo: typeof scrollTo }).scrollTo = scrollTo
  geometry(el, { scrollTop: 500 })
  const add = (count: number, key: string) => utils.rerender(view(count, key))
  const scrollUp = () => {
    el.scrollTop = 100
    fireEvent.scroll(el)
  }
  const jump = () => screen.queryByRole('button', { name: /Câu mới nhất/ })
  return { el, scrollTo, add, scrollUp, jump, ...utils }
}

beforeEach(() => {
  vi.useFakeTimers()
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('FollowScroll (plan U-006a, Việc 6)', () => {
  it('(a) at the end, a new line scrolls to the end', () => {
    const t = setup()
    t.add(2, 'b')
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
    expect(t.scrollTo).toHaveBeenCalledWith({ top: 1000, behavior: 'smooth' })
  })

  it('a change in the newest line (more text, same count) also follows', () => {
    const t = setup()
    t.add(1, 'a-longer')
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
  })

  it('(b) scrolled up: new lines do not move the view, the button appears and counts what is unseen', () => {
    const t = setup()
    t.scrollUp()
    expect(t.jump()).toBeNull() // nothing new yet
    t.add(2, 'b')
    expect(t.scrollTo).not.toHaveBeenCalled()
    expect(t.jump()?.getAttribute('aria-label')).toBe('Câu mới nhất (1)')
    t.add(4, 'd')
    expect(t.jump()?.getAttribute('aria-label')).toBe('Câu mới nhất (3)')
    expect(t.scrollTo).not.toHaveBeenCalled()
  })

  it('(c) scrolled up and still for 10 s: it goes back to the newest line', () => {
    const t = setup()
    t.scrollUp()
    t.add(2, 'b')
    act(() => {
      vi.advanceTimersByTime(RESUME)
    })
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
    expect(t.scrollTo).toHaveBeenCalledWith({ top: 1000, behavior: 'smooth' })
    expect(t.jump()).toBeNull()
  })

  it('(d) every scroll starts the 10 s again: 9 s + scroll + 9 s is not enough, one more second is', () => {
    const t = setup()
    t.scrollUp()
    act(() => {
      vi.advanceTimersByTime(9000)
    })
    t.scrollUp()
    act(() => {
      vi.advanceTimersByTime(9000)
    })
    expect(t.scrollTo).not.toHaveBeenCalled()
    act(() => {
      vi.advanceTimersByTime(1000)
    })
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
  })

  it('(e) the button goes to the newest line at once and cancels the timer', () => {
    const t = setup()
    t.scrollUp()
    t.add(2, 'b')
    fireEvent.click(t.jump() as HTMLElement)
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
    expect(t.jump()).toBeNull()
    act(() => {
      vi.advanceTimersByTime(RESUME * 2)
    })
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
    expect(vi.getTimerCount()).toBe(0)
  })

  it('the user dragging back to the end follows again at once, without a jump of ours', () => {
    const t = setup()
    t.scrollUp()
    t.el.scrollTop = 490 // within the end threshold
    fireEvent.scroll(t.el)
    expect(t.scrollTo).not.toHaveBeenCalled()
    expect(vi.getTimerCount()).toBe(0)
    t.add(2, 'b')
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
  })

  it('(f) a scroll event caused by our own scrolling (moving toward the end, right after we scrolled) is not the user: it does not pause', () => {
    const t = setup()
    t.add(2, 'b') // we scroll (marked)
    t.el.scrollTop = 300 // the smooth scroll is still travelling: its events arrive far from the end, moving down
    fireEvent.scroll(t.el)
    t.add(3, 'c')
    expect(t.scrollTo).toHaveBeenCalledTimes(2)
    expect(t.jump()).toBeNull()
  })

  it('(f2) but the user scrolling UP right after our scroll is still the user, even though the mark is on (new text arrives all the time)', () => {
    const t = setup()
    t.el.scrollTop = 500
    fireEvent.scroll(t.el)
    t.add(2, 'b') // we scroll: the mark is on for 900 ms
    t.scrollUp() // the user scrolls up 200 ms later
    t.add(3, 'c')
    expect(t.scrollTo).toHaveBeenCalledTimes(1) // only the first one; the view is let go
    expect(t.jump()).not.toBeNull()
  })

  it('(g) unmounting leaves no timer behind', () => {
    const t = setup()
    t.scrollUp()
    expect(vi.getTimerCount()).toBe(1)
    t.unmount()
    expect(vi.getTimerCount()).toBe(0)
    act(() => {
      vi.advanceTimersByTime(RESUME * 2)
    })
    expect(t.scrollTo).not.toHaveBeenCalled()
  })

  it('(h) reduced motion: the scroll jumps instead of gliding', () => {
    vi.stubGlobal('matchMedia', (query: string) => ({ matches: query.includes('reduce'), media: query }))
    const t = setup()
    t.add(2, 'b')
    expect(t.scrollTo).toHaveBeenCalledWith({ top: 1000, behavior: 'auto' })
  })

  it('does not decide from mouse or touch events, only from the scroll position', () => {
    const t = setup()
    fireEvent.wheel(t.el)
    fireEvent.touchStart(t.el)
    fireEvent.mouseDown(t.el)
    t.add(2, 'b')
    expect(t.scrollTo).toHaveBeenCalledTimes(1)
  })

  it('the region has a name and takes the keyboard', () => {
    const t = setup()
    expect(t.el.getAttribute('tabindex')).toBe('0')
  })
})
