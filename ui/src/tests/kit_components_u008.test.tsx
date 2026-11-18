// U-008 kit: DropdownChecklist (a button that drops down a list of boxes), and the summary text of the screen helper.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it } from 'vitest'
import { DropdownChecklist, LANGUAGE_COLORS, Panel, TurnCard } from '../kit'
import type { ChecklistItem } from '../kit'
import { languageSummary } from '../screens/pages/session/language_summary'
import { norm, readSrc, ruleValue } from './css_support'

afterEach(cleanup)

const css = readSrc('kit/components/DropdownChecklist/DropdownChecklist.module.css')

function Harness({ count = 3, locked = [] as string[], summary = 'VI' }: { count?: number; locked?: string[]; summary?: string }) {
  const [on, setOn] = useState<string[]>(['a0'])
  const items: ChecklistItem[] = Array.from({ length: count }, (_, i) => ({
    value: `a${i}`,
    label: `Mục ${i}`,
    description: locked.includes(`a${i}`) ? 'Bị khóa' : null,
    checked: on.includes(`a${i}`),
    locked: locked.includes(`a${i}`),
  }))
  return (
    <div>
      <DropdownChecklist label="Ngôn ngữ" summary={summary} items={items} onToggle={(v) => setOn((cur) => (cur.includes(v) ? cur.filter((c) => c !== v) : [...cur, v]))} />
      <button type="button">ngoài</button>
    </div>
  )
}
const toggle = () => screen.getByRole('button', { name: /Ngôn ngữ/ }) as HTMLButtonElement

describe('DropdownChecklist', () => {
  it('shut at first: the button says its name and what is chosen, aria-expanded is false, the boxes are not reachable', () => {
    render(<Harness />)
    expect(toggle().textContent).toContain('VI')
    expect(toggle().getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryAllByRole('checkbox')).toHaveLength(0)
  })

  it('the button opens and closes the list; aria-controls points at the list', () => {
    render(<Harness />)
    fireEvent.click(toggle())
    expect(toggle().getAttribute('aria-expanded')).toBe('true')
    const list = screen.getByRole('group', { name: 'Ngôn ngữ' })
    expect(toggle().getAttribute('aria-controls')).toBe(list.id)
    expect(screen.getAllByRole('checkbox')).toHaveLength(3)
    fireEvent.click(toggle())
    expect(toggle().getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryAllByRole('checkbox')).toHaveLength(0)
  })

  it('Esc closes the list and the focus goes back to the button', () => {
    render(<Harness />)
    fireEvent.click(toggle())
    const box = screen.getAllByRole('checkbox')[1] as HTMLInputElement
    box.focus()
    fireEvent.keyDown(box, { key: 'Escape' })
    expect(toggle().getAttribute('aria-expanded')).toBe('false')
    expect(document.activeElement).toBe(toggle())
  })

  it('focus leaving the control (a press outside) closes it; focus moving between its own parts does not', () => {
    render(<Harness />)
    act(() => toggle().focus())
    fireEvent.click(toggle())
    act(() => (screen.getAllByRole('checkbox')[0] as HTMLElement).focus())
    expect(toggle().getAttribute('aria-expanded')).toBe('true')
    act(() => (screen.getByRole('button', { name: 'ngoài' }) as HTMLElement).focus())
    expect(toggle().getAttribute('aria-expanded')).toBe('false')
  })

  it('ticking and unticking change the boxes and stay open', () => {
    render(<Harness />)
    fireEvent.click(toggle())
    const second = screen.getByRole('checkbox', { name: 'Mục 1' }) as HTMLInputElement
    expect(second.checked).toBe(false)
    fireEvent.click(second)
    expect((screen.getByRole('checkbox', { name: 'Mục 1' }) as HTMLInputElement).checked).toBe(true)
    fireEvent.click(screen.getByRole('checkbox', { name: 'Mục 0' }))
    expect((screen.getByRole('checkbox', { name: 'Mục 0' }) as HTMLInputElement).checked).toBe(false)
    expect(toggle().getAttribute('aria-expanded')).toBe('true')
  })

  it('a locked item cannot be ticked, and says why (read with it)', () => {
    render(<Harness locked={['a2']} />)
    fireEvent.click(toggle())
    const locked = screen.getByRole('checkbox', { name: 'Mục 2' }) as HTMLInputElement
    expect(locked.disabled).toBe(true)
    // (a disabled input receives no click in a browser; jsdom's synthetic click ignores that, so the attribute is what is checked)
    expect(locked.getAttribute('aria-describedby')).toBeTruthy()
    expect(document.getElementById(locked.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Bị khóa')
  })

  it('a locked control cannot be opened', () => {
    render(<DropdownChecklist label="Ngôn ngữ" summary="VI" items={[]} onToggle={() => undefined} disabled />)
    expect(toggle().disabled).toBe(true)
  })

  it('twelve items: all are in the list, and the list scrolls inside itself (a greatest height, own scroll, no scroll chaining)', () => {
    render(<Harness count={12} />)
    fireEvent.click(toggle())
    expect(screen.getAllByRole('checkbox')).toHaveLength(12)
    expect(screen.getByRole('group', { name: 'Ngôn ngữ' }).getAttribute('data-scrolls')).toBe('inside')
    expect(norm(ruleValue(css, '.list', 'max-block-size') ?? '')).toBe('var(--size-scroll-box)')
    expect(norm(ruleValue(css, '.list', 'overflow-y') ?? '')).toBe('auto')
    expect(norm(ruleValue(css, '.list', 'overscroll-behavior') ?? '')).toBe('contain')
  })
})

describe('languageSummary', () => {
  it('upper-case codes in order; at most three, then +N; empty for none', () => {
    expect(languageSummary([])).toBe('')
    expect(languageSummary(['vi', 'en'])).toBe('VI, EN')
    expect(languageSummary(['vi', 'en', 'fr'])).toBe('VI, EN, FR')
    expect(languageSummary(['vi', 'en', 'fr', 'de', 'ja'])).toBe('VI, EN, FR +2')
  })
})

describe('TurnCard and the Panel toolbar', () => {
  const rows = [
    { key: 'en', lang: 'en', tag: 'EN', label: 'Tiếng Anh', text: 'Hello.', order: 1 },
    { key: 'fr', lang: 'fr', tag: 'FR', label: 'Tiếng Pháp', text: 'Bonjour.', order: 2 },
  ]

  it('the source first, with the language spoken; one row for each translation, each with its tag and its colour slot', () => {
    const { container } = render(<TurnCard sourceStable="Xin chào." sourceTentative="" sourceLang="vi" spokenLabel="Tiếng Việt" translations={rows} settled />)
    const paragraphs = Array.from(container.querySelectorAll('p'))
    expect(paragraphs.map((p) => p.textContent)).toEqual(['Xin chào.', 'EN Hello.', 'FR Bonjour.'])
    expect(paragraphs[0]?.getAttribute('lang')).toBe('vi')
    expect(paragraphs.slice(1).map((p) => p.getAttribute('data-lang-slot'))).toEqual(['1', '2'])
    expect(container.textContent).toContain('Tiếng Việt')
  })

  it('a slot beyond the palette wraps round; a card with no translation has no row', () => {
    const { container } = render(<TurnCard sourceStable="a" sourceTentative="" sourceLang="vi" spokenLabel={null} translations={[{ ...rows[0]!, order: LANGUAGE_COLORS + 1 }]} settled />)
    expect(container.querySelector('[data-lang-slot]')?.getAttribute('data-lang-slot')).toBe('1')
    cleanup()
    const alone = render(<TurnCard sourceStable="a" sourceTentative="" sourceLang="vi" spokenLabel={null} translations={[]} settled />)
    expect(alone.container.querySelectorAll('p')).toHaveLength(1)
  })

  it('exposed to assistive technology only when settled and readable', () => {
    const a = render(<TurnCard sourceStable="a" sourceTentative="" sourceLang="vi" spokenLabel={null} translations={[]} settled />)
    expect(a.container.querySelector('article')?.hasAttribute('aria-hidden')).toBe(false)
    a.unmount()
    const b = render(<TurnCard sourceStable="a" sourceTentative="" sourceLang="vi" spokenLabel={null} translations={[]} settled readable={false} />)
    expect(b.container.querySelector('article')?.getAttribute('aria-hidden')).toBe('true')
    b.unmount()
    const c = render(<TurnCard sourceStable="a" sourceTentative=" b" sourceLang="vi" spokenLabel={null} translations={[]} settled={false} />)
    expect(c.container.querySelector('article')?.getAttribute('aria-hidden')).toBe('true')
  })

  it('the tentative part of the source is dimmer, as in a plain line', () => {
    const { container } = render(<TurnCard sourceStable="xin" sourceTentative=" chào" sourceLang="vi" spokenLabel={null} translations={[]} settled={false} />)
    expect(container.querySelectorAll('p span').length).toBeGreaterThan(1)
    expect(container.querySelector('p')?.textContent).toBe('xin chào')
  })

  it('Panel: the toolbar sits between the header and the body; absent, nothing is drawn for it', () => {
    const { container } = render(
      <Panel id="p" title="Phụ đề" toolbar={<span>thanh</span>}>
        <span>thân</span>
      </Panel>,
    )
    const text = container.textContent ?? ''
    expect(text.indexOf('Phụ đề')).toBeLessThan(text.indexOf('thanh'))
    expect(text.indexOf('thanh')).toBeLessThan(text.indexOf('thân'))
    cleanup()
    const plain = render(
      <Panel id="p" title="Phụ đề">
        <span>thân</span>
      </Panel>,
    )
    expect(plain.container.textContent).not.toContain('thanh')
  })
})
