import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Alert, AppShell, Button, Card, CardRow, EmptyNote, Heading, Icon, Panel, Select, SideNav, ThemeScope } from '../kit'

afterEach(cleanup)

const OPTIONS = [
  { value: 'vi', label: 'Tiếng Việt' },
  { value: 'en', label: 'Tiếng Anh' },
  { value: 'ja', label: 'Tiếng Nhật' },
  { value: 'tr', label: 'Tiếng Thổ' },
]

function Harness({ initial = 'vi', ...rest }: { initial?: string; disabled?: boolean; error?: string | null; options?: typeof OPTIONS; emptyLabel?: string }) {
  const [value, setValue] = useState(initial)
  return (
    <>
      <Select
        id="lang"
        label="Ngôn ngữ"
        options={rest.options ?? OPTIONS}
        value={value}
        onChange={setValue}
        disabled={rest.disabled ?? false}
        error={rest.error ?? null}
        emptyLabel={rest.emptyLabel ?? ''}
      />
      <button type="button">sau</button>
      <output data-testid="value">{value}</output>
    </>
  )
}

const box = () => screen.getByRole('combobox', { name: 'Ngôn ngữ' }) as HTMLButtonElement
const value = () => screen.getByTestId('value').textContent
const key = (k: string) => fireEvent.keyDown(box(), { key: k })

describe('Select (select-only combobox)', () => {
  it('has the combobox / listbox ARIA wiring and a label tied to the button', () => {
    render(<Harness />)
    expect(box().getAttribute('aria-haspopup')).toBe('listbox')
    expect(box().getAttribute('aria-expanded')).toBe('false')
    expect(screen.getByLabelText('Ngôn ngữ')).toBe(box())
    expect(box().textContent).toBe('Tiếng Việt')
    fireEvent.click(box())
    expect(box().getAttribute('aria-expanded')).toBe('true')
    const list = screen.getByRole('listbox', { name: 'Ngôn ngữ' })
    expect(box().getAttribute('aria-controls')).toBe(list.id)
    const options = within(list).getAllByRole('option')
    expect(options.map((o) => o.textContent)).toEqual(['Tiếng Việt', 'Tiếng Anh', 'Tiếng Nhật', 'Tiếng Thổ'])
    expect(options.map((o) => o.getAttribute('aria-selected'))).toEqual(['true', 'false', 'false', 'false'])
    expect(box().getAttribute('aria-activedescendant')).toBe(options[0]?.id)
  })

  it.each([['Enter'], [' '], ['ArrowDown'], ['ArrowUp']])('%j opens the list', (k) => {
    render(<Harness />)
    key(k)
    expect(box().getAttribute('aria-expanded')).toBe('true')
  })

  it('ArrowDown / ArrowUp move the highlight, Home / End jump, Enter picks and closes', () => {
    render(<Harness />)
    key('ArrowDown') // opens at the chosen one
    key('ArrowDown')
    key('ArrowDown')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-2')
    key('ArrowUp')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-1')
    key('End')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-3')
    key('Home')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-0')
    key('End')
    key('Enter')
    expect(value()).toBe('tr')
    expect(screen.queryByRole('listbox')).toBeNull()
    expect(box().getAttribute('aria-expanded')).toBe('false')
  })

  it('the highlight stops at both ends', () => {
    render(<Harness />)
    key('ArrowDown')
    key('ArrowUp')
    key('ArrowUp')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-0')
    key('End')
    key('ArrowDown')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-3')
  })

  it('Space picks the highlighted option like Enter', () => {
    render(<Harness />)
    key('ArrowDown')
    key('ArrowDown')
    key(' ')
    expect(value()).toBe('en')
  })

  it('Escape closes without choosing and the button keeps the focus', () => {
    render(<Harness />)
    box().focus()
    key('ArrowDown')
    key('ArrowDown')
    key('Escape')
    expect(screen.queryByRole('listbox')).toBeNull()
    expect(value()).toBe('vi')
    expect(document.activeElement).toBe(box())
  })

  it('Tab closes the list (and the focus goes on)', () => {
    render(<Harness />)
    key('ArrowDown')
    key('Tab')
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('typing letters jumps to the next option that starts with them', () => {
    render(<Harness />)
    key('ArrowDown')
    key('t')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-1') // the next one after the highlighted that starts with "t"
    key('h')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-1') // "th" matches nothing: stays
  })

  it('typing letters of a longer prefix reaches the option that has it', () => {
    render(<Harness options={[{ value: 'a', label: 'Alpha' }, { value: 'b', label: 'Beta' }, { value: 'c', label: 'Bravo' }]} initial="a" />)
    key('ArrowDown')
    key('b')
    key('r')
    expect(box().getAttribute('aria-activedescendant')).toContain('option-2')
    key('Enter')
    expect(value()).toBe('c')
  })

  it('typing on a closed list changes the value to the match', () => {
    render(<Harness options={[{ value: 'a', label: 'Alpha' }, { value: 'b', label: 'Beta' }]} initial="a" />)
    key('b')
    expect(value()).toBe('b')
  })

  it('a click on an option chooses it and closes; a click on the button again closes', () => {
    render(<Harness />)
    fireEvent.click(box())
    fireEvent.click(screen.getByRole('option', { name: 'Tiếng Anh' }))
    expect(value()).toBe('en')
    expect(screen.queryByRole('listbox')).toBeNull()
    fireEvent.click(box())
    fireEvent.click(box())
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('a click anywhere else (the button loses the focus) closes the list', () => {
    render(<Harness />)
    box().focus()
    fireEvent.click(box())
    expect(screen.getByRole('listbox')).toBeTruthy()
    fireEvent.blur(box())
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('pressing on an option does not take the focus away from the button (so the choice is not lost to a blur)', () => {
    render(<Harness />)
    fireEvent.click(box())
    const option = screen.getByRole('option', { name: 'Tiếng Nhật' })
    expect(fireEvent.mouseDown(option)).toBe(false) // default prevented
  })

  it('disabled: it cannot be opened, by mouse or by key', () => {
    render(<Harness disabled />)
    expect(box().disabled).toBe(true)
    fireEvent.click(box())
    key('ArrowDown')
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('one option: it opens and chooses that option', () => {
    render(<Harness options={[{ value: 'vi', label: 'Tiếng Việt' }]} />)
    fireEvent.click(box())
    expect(within(screen.getByRole('listbox')).getAllByRole('option')).toHaveLength(1)
    key('Enter')
    expect(value()).toBe('vi')
  })

  it('no options: the button is locked and says so', () => {
    render(<Harness options={[]} initial="" emptyLabel="Chưa có lựa chọn" />)
    expect(box().disabled).toBe(true)
    expect(box().textContent).toBe('Chưa có lựa chọn')
  })

  it('an error: the sentence is tied to the button and the button is invalid', () => {
    render(<Harness error="Chọn lại." />)
    expect(box().getAttribute('aria-invalid')).toBe('true')
    const sentence = screen.getByText('Chọn lại.')
    expect(box().getAttribute('aria-describedby')).toBe(sentence.id)
  })

  it('hideLabel keeps the label for assistive technology', () => {
    render(<Select id="x" label="Chọn micro" hideLabel options={OPTIONS} value="vi" onChange={() => undefined} />)
    expect(screen.getByLabelText('Chọn micro')).toBeTruthy()
    expect(screen.getByText('Chọn micro').className).toBe('lt-visually-hidden')
  })
})

describe('SideNav', () => {
  it('names the application, marks the current page and tells the page that was chosen', () => {
    const onSelect = vi.fn()
    render(
      <SideNav
        ariaLabel="Các trang"
        title="Live Translate"
        items={[
          { key: 'session', label: 'Mở phiên', icon: 'mic' },
          { key: 'settings', label: 'Cài đặt', icon: 'settings' },
        ]}
        activeKey="session"
        onSelect={onSelect}
      />,
    )
    const nav = screen.getByRole('navigation', { name: 'Các trang' })
    expect(within(nav).getByText('Live Translate')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Mở phiên' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Cài đặt' }).getAttribute('aria-current')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }))
    expect(onSelect).toHaveBeenCalledWith('settings')
  })
})

describe('Button variants', () => {
  it('icon-only: the label is the name and the tooltip, no text is drawn', () => {
    render(<Button label="Làm mới" icon="refresh" iconOnly onPress={() => undefined} />)
    const b = screen.getByRole('button', { name: 'Làm mới' })
    expect(b.getAttribute('title')).toBe('Làm mới')
    expect(b.textContent).toBe('')
    expect(b.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true')
  })

  it('busy: locked, aria-busy, a spinner and the busy text', () => {
    render(<Button label="Bắt đầu" busyLabel="Đang khởi động…" busy onPress={() => undefined} />)
    const b = screen.getByRole('button', { name: 'Đang khởi động…' }) as HTMLButtonElement
    expect(b.disabled).toBe(true)
    expect(b.getAttribute('aria-busy')).toBe('true')
  })

  it('busy without a busy text keeps its label and cannot be pressed; the old secondary prop still works', () => {
    const onPress = vi.fn()
    render(<Button label="Lưu" busy secondary onPress={onPress} />)
    fireEvent.click(screen.getByRole('button', { name: 'Lưu' }))
    expect(onPress).not.toHaveBeenCalled()
  })

  it('presses once per click', () => {
    const onPress = vi.fn()
    render(<Button label="Dừng" variant="stop" icon="stop" onPress={onPress} />)
    fireEvent.click(screen.getByRole('button', { name: 'Dừng' }))
    expect(onPress).toHaveBeenCalledOnce()
  })
})

describe('Alert, Card, Panel, Heading, Icon, EmptyNote, AppShell, ThemeScope', () => {
  it('Alert: an alert with title, sentence, the way out and a closed manual section', () => {
    render(
      <Alert title="Không mở được micro" message="Windows có thể đang chặn." action={<Button label="Mở cài đặt" variant="warning" onPress={() => undefined} />} moreLabel="Làm thủ công">
        <p>bước một</p>
      </Alert>,
    )
    const alert = screen.getByRole('alert')
    expect(within(alert).getByText('Không mở được micro')).toBeTruthy()
    expect(within(alert).getByRole('button', { name: 'Mở cài đặt' })).toBeTruthy()
    const details = alert.querySelector('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    expect(within(details).getByText('Làm thủ công')).toBeTruthy()
  })

  it('Alert: without an action and a section it is only the sentence', () => {
    render(<Alert title="Máy yếu" message="Đóng bớt chương trình." />)
    expect(screen.getByRole('alert').querySelector('details')).toBeNull()
    expect(screen.queryByRole('button')).toBeNull()
  })

  it('Card and Panel are named by their heading; Panel shows its note and actions', () => {
    render(
      <>
        <CardRow>
          <Card id="mic" title="Micro">
            <p>nội dung</p>
          </Card>
        </CardRow>
        <Panel id="sub" title="Phụ đề" note="Đang ghi chữ để đo" actions={<button type="button">Xóa</button>}>
          <p>thân</p>
        </Panel>
      </>,
    )
    expect(screen.getByRole('region', { name: 'Micro' })).toBeTruthy()
    const panel = screen.getByRole('region', { name: 'Phụ đề' })
    expect(within(panel).getByText('Đang ghi chữ để đo')).toBeTruthy()
    expect(within(panel).getByRole('button', { name: 'Xóa' })).toBeTruthy()
  })

  it('Panel without a note shows none', () => {
    render(
      <Panel id="sub" title="Phụ đề">
        <p>thân</p>
      </Panel>,
    )
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('Heading: visually hidden keeps the h1 for assistive technology', () => {
    render(<Heading text="Mở phiên" visuallyHidden />)
    expect(screen.getByRole('heading', { level: 1, name: 'Mở phiên' }).className).toBe('lt-visually-hidden')
  })

  it('Icon is decorative', () => {
    const { container } = render(<Icon name="mic" />)
    expect(container.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true')
  })

  it('EmptyNote is one sentence', () => {
    render(<EmptyNote text="Chưa có gì." />)
    expect(screen.getByText('Chưa có gì.').tagName).toBe('P')
  })

  it('AppShell puts the navigation and a main landmark side by side', () => {
    render(
      <AppShell nav={<nav aria-label="n">menu</nav>}>
        <p>trang</p>
      </AppShell>,
    )
    expect(screen.getByRole('navigation')).toBeTruthy()
    expect(within(screen.getByRole('main')).getByText('trang')).toBeTruthy()
  })

  it('ThemeScope: light and dark force the palette; system is its own value (the application stays dark)', () => {
    const { container } = render(
      <>
        <ThemeScope theme="light">
          <span>a</span>
        </ThemeScope>
        <ThemeScope theme="dark">
          <span>b</span>
        </ThemeScope>
        <ThemeScope theme="system">
          <span>c</span>
        </ThemeScope>
      </>,
    )
    expect([...container.querySelectorAll('[data-theme]')].map((e) => e.getAttribute('data-theme'))).toEqual(['light', 'dark', 'system'])
  })
})
