import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ExportDiagnosticsUiRouters } from '../../../../logic/workflows/export_diagnostics_ui/routers'
import type { ManageSettingsUiRouters, SettingsView, ViewResult } from '../../../../logic/workflows/manage_settings_ui/routers'
import { dragSlider, releaseSlider, slider } from '../../../../tests/slider_support'
import { readFileSync } from 'node:fs'
import { unlisted, visibleStrings } from '../../../../tests/visible_text_support'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { SettingsPage } from '../SettingsPage'

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const FONT = { percent: 100, min: 50, max: 300, step: 10, percentScale: 100 }
const view = (over: Partial<SettingsView> = {}): SettingsView => ({
  uiLanguage: 'vi',
  readLanguage: null,
  fontScale: 1,
  fontScaleText: '100%',
  theme: 'system',
  showSourceLine: true,
  measurementMode: false,
  canSmaller: true,
  canLarger: true,
  fontControl: FONT,
  timing: { sliderCommitMs: 600, savedNoticeMs: 3000 },
  selection: { sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way', conversationLanguages: [], deviceName: null, hostApi: null, measurementMode: false },
  ...over,
})
type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const sys = (code: string, message: string): Failure<'rejected'> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

type Over = Partial<Record<'load' | 'setFontPercent' | 'setTheme' | 'setShowSourceLine' | 'setMeasurementMode', ReturnType<typeof vi.fn>>>

function mount(over: Over = {}, first: SettingsView = view()) {
  let push: (v: SettingsView) => void = () => undefined
  // Like the real Services: a successful call tells the listeners the new settings.
  const confirmed = (next: Partial<SettingsView>) => async () => {
    const v = view({ ...first, ...next })
    act(() => push(v))
    return { kind: 'ok' as const, view: v }
  }
  const manageSettings = {
    load: over.load ?? vi.fn(async () => ({ kind: 'ok' as const, view: first })),
    setFontPercent:
      over.setFontPercent ??
      vi.fn(async (p: number) => confirmed({ fontScale: p / 100, fontScaleText: `${p}%`, fontControl: { ...FONT, percent: p } })()),
    setTheme: over.setTheme ?? vi.fn(async (t: string) => confirmed({ theme: t as SettingsView['theme'] })()),
    setShowSourceLine: over.setShowSourceLine ?? vi.fn(async (s: boolean) => confirmed({ showSourceLine: s })()),
    setMeasurementMode: over.setMeasurementMode ?? vi.fn(async (m: boolean) => confirmed({ measurementMode: m })()),
    subscribe: vi.fn((l: (v: SettingsView) => void) => {
      push = l
      return () => undefined
    }),
  }
  // The real load() also tells the listeners; the fake does the same so the page sees the settings.
  const realLoad = manageSettings.load
  manageSettings.load = vi.fn(async () => {
    const r = await realLoad()
    if (r.kind === 'ok') act(() => push(r.view))
    return r
  })
  const exportDiagnostics = {
    exportAndSave: vi.fn(async () => ({ kind: 'ok' as const, view: { text: 'Đã lưu a.zip.' } })),
    supportText: (recording: boolean) => (recording ? 'SUPPORT-RECORDING' : 'SUPPORT-NORMAL'),
  }
  const routers = {
    manageSettings: manageSettings as unknown as ManageSettingsUiRouters,
    exportDiagnostics: exportDiagnostics as unknown as ExportDiagnosticsUiRouters,
    interfaceText: testInterfaceText(),
  } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <SettingsPage />
    </LogicContext.Provider>,
  )
  return { manageSettings, exportDiagnostics, ...utils }
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}
const radio = (name: string) => screen.getByRole('radio', { name }) as HTMLButtonElement
const ready = () => screen.findByRole('slider', { name: 'Cỡ chữ' })

describe('opening the page', () => {
  it('ok: the font-size slider, the colour choice, the source-line switch, a preview and the support card', async () => {
    mount()
    const size = (await ready()) as HTMLInputElement
    expect(size.value).toBe('100')
    expect(size.getAttribute('aria-valuetext')).toBe('100%')
    expect(screen.getByText('100%')).toBeTruthy()
    const group = screen.getByRole('radiogroup', { name: 'Chế độ màu' })
    expect(within(group).getAllByRole('radio').map((r) => r.getAttribute('aria-label'))).toEqual(['Sáng', 'Tối', 'Theo Windows']) // icons only (S7): the name is the aria-label and the tooltip
    expect(radio('Theo Windows').getAttribute('aria-checked')).toBe('true')
    expect(screen.getByRole('switch', { name: 'Hiện câu gốc (một chiều)' }).getAttribute('aria-checked')).toBe('true')
    expect(screen.getByText('Xin chào các bạn.')).toBeTruthy()
    for (const title of ['Phụ đề', 'Xem trước', 'Hỗ trợ']) expect(screen.getByRole('region', { name: title })).toBeTruthy()
  })

  it('the slider takes its range from the logic, not from the page', async () => {
    mount({}, view({ fontControl: { percent: 120, min: 40, max: 250, step: 5, percentScale: 100 } }))
    const size = (await ready()) as HTMLInputElement
    expect([size.min, size.max, size.step, size.value]).toEqual(['40', '250', '5', '120'])
  })

  it('has no step buttons, no glossary switch and no measurement switch while recording of text is off', async () => {
    mount()
    await ready()
    for (const name of ['Nhỏ hơn', 'Lớn hơn', 'Mặc định']) expect(screen.queryByRole('button', { name })).toBeNull()
    expect(screen.getAllByRole('switch')).toHaveLength(1) // only "Hiện câu gốc"
    expect(screen.queryByRole('switch', { name: /thuật ngữ|chế độ đo|ghi chữ/i })).toBeNull()
    expect(screen.queryByText(/ngôn ngữ giao diện|micro/i)).toBeNull()
  })

  it('the preview is hidden from assistive technology, so changing a setting does not read the sample out', async () => {
    mount()
    const sample = await screen.findByText('Xin chào các bạn.')
    expect(sample.closest('[aria-hidden="true"]')).not.toBeNull()
  })

  it.each([
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
    ['contract_violation', violation],
    ['unreachable', unreachable],
  ])('%s: a warning card with the sentence and "Đọc lại", no controls', async (_k, result) => {
    mount({ load: vi.fn(async () => result) })
    const alert = await screen.findByRole('alert')
    expect(within(alert).getByText('Không đọc được cài đặt')).toBeTruthy()
    expect(within(alert).getByText(result.message)).toBeTruthy()
    expect(screen.queryByRole('slider')).toBeNull()
    expect(screen.queryByRole('radiogroup')).toBeNull()
  })

  it('"Đọc lại" reads the settings again and the page then shows them', async () => {
    const load = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: view() })
    const t = mount({ load })
    await screen.findByRole('alert')
    await click('Đọc lại')
    expect(t.manageSettings.load).toHaveBeenCalledTimes(2)
    expect(await ready()).toBeTruthy()
  })
})

describe('the font-size slider (R3): the preview moves while dragging, the save happens on release', () => {
  it('dragging changes the shown value and the preview, and sends NOTHING', async () => {
    const t = mount()
    await ready()
    dragSlider('Cỡ chữ', 160)
    expect(slider('Cỡ chữ').value).toBe('160')
    expect(screen.getByText('160%')).toBeTruthy()
    expect((document.querySelector('[aria-label="Xem thử phụ đề"]') as HTMLElement).style.getPropertyValue('--subtitle-scale')).toBe('1.6')
    expect(t.manageSettings.setFontPercent).not.toHaveBeenCalled()
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
  })

  it('letting go saves once, with the value under the thumb', async () => {
    const t = mount()
    await ready()
    dragSlider('Cỡ chữ', 160)
    await releaseSlider('Cỡ chữ')
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledTimes(1)
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledWith(160)
    expect(await screen.findByText('Đã lưu cài đặt.')).toBeTruthy()
    expect(slider('Cỡ chữ').value).toBe('160')
  })

  it('twenty movements and one release are ONE save', async () => {
    const t = mount()
    await ready()
    for (let i = 1; i <= 20; i += 1) dragSlider('Cỡ chữ', 100 + i * 5)
    expect(t.manageSettings.setFontPercent).not.toHaveBeenCalled()
    await releaseSlider('Cỡ chữ')
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledTimes(1)
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledWith(200)
  })

  it('a release that moved nothing saves nothing', async () => {
    const t = mount()
    await ready()
    await releaseSlider('Cỡ chữ')
    await releaseSlider('Cỡ chữ')
    expect(t.manageSettings.setFontPercent).not.toHaveBeenCalled()
  })

  it('the keyboard: the value is saved once the keys have been still for the time the logic names', async () => {
    vi.useFakeTimers()
    const t = mount()
    await act(async () => undefined)
    const size = slider('Cỡ chữ')
    for (const value of [110, 120, 130]) {
      fireEvent.change(size, { target: { value: String(value) } })
      fireEvent.keyUp(size, { key: 'ArrowRight' })
      await act(async () => {
        vi.advanceTimersByTime(200)
      })
    }
    expect(t.manageSettings.setFontPercent).not.toHaveBeenCalled() // 200 ms after the last key, 600 are needed
    await act(async () => {
      vi.advanceTimersByTime(399)
    })
    expect(t.manageSettings.setFontPercent).not.toHaveBeenCalled()
    await act(async () => {
      vi.advanceTimersByTime(1)
    })
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledTimes(1)
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledWith(130)
  })

  it('leaving the slider with the focus saves a movement that was not saved yet', async () => {
    const t = mount()
    await ready()
    dragSlider('Cỡ chữ', 140)
    await act(async () => {
      fireEvent.blur(slider('Cỡ chữ'))
    })
    expect(t.manageSettings.setFontPercent).toHaveBeenCalledWith(140)
  })

  it('the engine refuses (400): its sentence is shown, the old value comes back, never "Đã lưu cài đặt."', async () => {
    const setFontPercent = vi.fn(async () => sys('ERR_VALIDATION', 'Engine không nhận cỡ chữ này. Cỡ chữ giữ nguyên như cũ.'))
    mount({ setFontPercent })
    await ready()
    dragSlider('Cỡ chữ', 250)
    await releaseSlider('Cỡ chữ')
    expect((await screen.findByText(/Engine không nhận cỡ chữ này/)).closest('[role="alert"]')).not.toBeNull()
    expect(slider('Cỡ chữ').value).toBe('100')
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
  })

  it('a movement made while a save is running is saved right after it, with the latest value only', async () => {
    let finish: (v: unknown) => void = () => undefined
    const setFontPercent = vi
      .fn()
      .mockImplementationOnce(() => new Promise((resolve) => (finish = resolve)))
      .mockImplementation(async (p: number) => ({ kind: 'ok', view: view({ fontControl: { ...FONT, percent: p } }) }))
    mount({ setFontPercent })
    await ready()
    dragSlider('Cỡ chữ', 120)
    await releaseSlider('Cỡ chữ')
    dragSlider('Cỡ chữ', 150)
    await releaseSlider('Cỡ chữ')
    dragSlider('Cỡ chữ', 180)
    await releaseSlider('Cỡ chữ')
    expect(setFontPercent).toHaveBeenCalledTimes(1)
    await act(async () => finish({ kind: 'ok', view: view({ fontControl: { ...FONT, percent: 120 } }) }))
    expect(setFontPercent.mock.calls.map((c) => c[0])).toEqual([120, 180])
  })
})

describe('colour of the subtitle window and the source line', () => {
  it('choosing "Tối" sends "dark"; the preview scope follows', async () => {
    const t = mount()
    await ready()
    await act(async () => {
      fireEvent.click(radio('Tối'))
    })
    expect(t.manageSettings.setTheme).toHaveBeenCalledWith('dark')
    // U-019 B: the preview carries no mode of its own; it follows the application's (<html data-theme>, set by Main)
    expect(screen.getByText('Xin chào các bạn.').closest('[data-theme]')).toBeNull()
    expect(radio('Tối').getAttribute('aria-checked')).toBe('true')
  })

  it('the arrow key moves the choice like a radio group', async () => {
    const t = mount()
    await ready()
    await act(async () => {
      fireEvent.keyDown(radio('Theo Windows'), { key: 'ArrowLeft' })
    })
    expect(t.manageSettings.setTheme).toHaveBeenCalledWith('dark')
  })

  it('source line off: the preview keeps only the translation', async () => {
    const t = mount()
    await ready()
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Hiện câu gốc (một chiều)' }))
    })
    expect(t.manageSettings.setShowSourceLine).toHaveBeenCalledWith(false)
    expect(screen.queryByText('Xin chào các bạn.')).toBeNull()
    expect(screen.getByText('Hello, everyone.')).toBeTruthy()
  })

  it.each([
    ['unreachable', unreachable],
    ['contract_violation', violation],
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
  ])('%s on a change: the sentence, never "Đã lưu cài đặt."', async (_k, result) => {
    mount({ setTheme: vi.fn(async () => result) })
    await ready()
    await act(async () => {
      fireEvent.click(radio('Sáng'))
    })
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
  })

  it('the choice and the switch are disabled while a change is being saved', async () => {
    let finish: (v: unknown) => void = () => undefined
    const setTheme = vi.fn(() => new Promise((resolve) => (finish = resolve)))
    mount({ setTheme })
    await ready()
    await act(async () => {
      fireEvent.click(radio('Tối'))
    })
    expect(radio('Sáng').disabled).toBe(true)
    expect((screen.getByRole('switch', { name: 'Hiện câu gốc (một chiều)' }) as HTMLButtonElement).disabled).toBe(true)
    await act(async () => finish({ kind: 'ok', view: view({ theme: 'dark' }) }))
    expect(radio('Sáng').disabled).toBe(false)
  })
})

describe('"Đã lưu cài đặt." is a polite status that goes by itself', () => {
  it('appears after a save in a status region and goes after the time the logic names', async () => {
    vi.useFakeTimers()
    mount()
    await act(async () => undefined)
    await act(async () => {
      fireEvent.click(radio('Tối'))
    })
    const status = screen.getAllByRole('status').find((s) => s.textContent === 'Đã lưu cài đặt.')
    expect(status).toBeTruthy()
    await act(async () => {
      vi.advanceTimersByTime(2999)
    })
    expect(screen.queryByText('Đã lưu cài đặt.')).not.toBeNull()
    await act(async () => {
      vi.advanceTimersByTime(1)
    })
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
    expect(status?.isConnected).toBe(true) // the region stays, only its words go
  })
})

describe('recording of text (R2): a way out whenever it is on', () => {
  it('on: a warning that says so, with a switch that is on; switching it off asks the engine once, no question first', async () => {
    const t = mount({}, view({ measurementMode: true }))
    await ready()
    const warning = screen.getByText('Đang ghi chữ để đo').closest('[role="alert"]') as HTMLElement
    expect(warning.textContent).toContain('ghi vào nhật ký trên máy này')
    const toggle = within(warning).getByRole('switch', { name: 'Ghi chữ để đo' })
    expect(toggle.getAttribute('aria-checked')).toBe('true')
    await act(async () => {
      fireEvent.click(toggle)
    })
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.manageSettings.setMeasurementMode).toHaveBeenCalledTimes(1)
    expect(t.manageSettings.setMeasurementMode).toHaveBeenCalledWith(false)
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('off: no such warning and no switch for it (the page cannot turn it on)', async () => {
    mount()
    await ready()
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
    expect(screen.queryByRole('switch', { name: 'Ghi chữ để đo' })).toBeNull()
  })

  it('the support card follows: its sentence is the one for "text may be inside" only while it is on', async () => {
    mount({}, view({ measurementMode: true }))
    await ready()
    expect(screen.getByText('SUPPORT-RECORDING')).toBeTruthy()
    cleanup()
    mount()
    await ready()
    expect(screen.getByText('SUPPORT-NORMAL')).toBeTruthy()
  })
})

// U-006c S2: the text a person sees on the settings page, against an allowlist (names of controls, values, a warning that needs an action).
describe('visible text of the settings page', () => {
  const NORMAL: Record<string, string> = {
    'Ngôn ngữ / Language': '(name) title of the language card (U-007a Q2)',
    English: '(name) of the segment',
    'Tiếng Việt': '(name) of the segment',
    'Phụ đề': '(name) title of the card',
    'Cỡ chữ': '(name) of the slider',
    '100%': '(value) of the slider',
    'Hiện câu gốc (một chiều)': '(name) of the switch; its description is gone (S2)',
    'Xem trước': '(name) title of the card',
    'Xin chào các bạn.': '(content) the sample sentence of the preview',
    'Hello, everyone.': '(content) its translation',
    'Hỗ trợ': '(name) title of the card',
    'SUPPORT-NORMAL': '(sentence) one line, true to the contract (U-006b R4)',
    'Lưu tệp báo lỗi…': '(name) of the one button',
    'Nâng cao': '(name) of the closed section that holds the language packs (U-007b 5.1)',
  }

  it('normal: no page title, no description under the switch, the colour group is icons only', async () => {
    mount()
    await ready()
    expect(unlisted(visibleStrings(), NORMAL)).toEqual([])
    expect(screen.getByRole('heading', { level: 1 }).className).toBe('lt-visually-hidden')
  })

  it('measurement mode: the warning row with its switch, and the support sentence for recording', async () => {
    mount({}, view({ measurementMode: true }))
    await ready()
    const allow: Record<string, string> = { ...NORMAL }
    delete allow['SUPPORT-NORMAL']
    Object.assign(allow, {
      'Đang ghi chữ để đo': '(warning title) text is being recorded',
      'Chữ nhận dạng và bản dịch của phiên đang được ghi vào nhật ký trên máy này (dùng để đo chất lượng). Tắt khi dùng bình thường.': '(warning that needs action)',
      'Ghi chữ để đo': '(name) of the switch that turns it off',
      'SUPPORT-RECORDING': '(sentence) the file may hold the words',
    })
    expect(unlisted(visibleStrings(), allow)).toEqual([])
  })

  it('a saved change is said to assistive technology only', async () => {
    mount()
    await ready()
    dragSlider('Cỡ chữ', 160)
    await releaseSlider('Cỡ chữ')
    const saved = await screen.findByText('Đã lưu cài đặt.')
    expect(saved.className).toBe('lt-visually-hidden')
    expect(visibleStrings().join(' ')).not.toContain('Đã lưu cài đặt.')
  })
})

// V1 (U-006d H6): the preview shows both lines at every size without cutting or scrolling: its height follows the content.
describe('the preview frame', () => {
  it('the stage keeps its frame (class framed, which paints the subtitle frame tokens) and drops only the minimum height (fit)', async () => {
    mount({}, view({ theme: 'light' }))
    await ready()
    const stage = document.querySelector('[aria-label="Xem thử phụ đề"]') as HTMLElement
    expect(stage.className).toContain('framed')
    expect(stage.className).toContain('fit')
    expect(stage.className).not.toContain('bare')
    // the stage sits INSIDE the theme scope, the frame around the scope does not: the background comes from the scope
    // U-019 B: no mode of its own; the frame colours come from the application's mode through the tokens
    expect(stage.closest('[data-theme]')).toBeNull()
    const frame = stage.closest('[aria-hidden="true"]') as HTMLElement
    expect(within(frame).getByText('Xin chào các bạn.')).toBeTruthy()
    expect(within(frame).getByText('Hello, everyone.')).toBeTruthy()
  })

  it('the frame has no cap and no fixed height (a cap cut the sample at large sizes: U-006d H6), and words are not broken in the middle', () => {
    const frame = readFileSync('src/kit/components/PreviewFrame/PreviewFrame.module.css', 'utf8')
    expect(frame).not.toMatch(/max-block-size|max-height|overflow\s*:/)
    expect(frame).not.toMatch(/(^|[^-])(block-size|height|min-block-size|min-height):/)
    const line = readFileSync('src/kit/components/SubtitleLine/SubtitleLine.module.css', 'utf8')
    expect(line).toMatch(/overflow-wrap:\s*break-word/)
    expect(line).not.toMatch(/overflow-wrap:\s*anywhere|word-break:\s*break-all/)
    const tokens = readFileSync('src/kit/tokens/tokens.css', 'utf8')
    expect(tokens).not.toMatch(/preview-max/) // the cap token is gone with the cap
  })

  // U-006d T5: two rows. Row 1: Phụ đề and Hỗ trợ side by side; row 2: Xem trước alone. Narrow: one column, in that order.
  it('Xem trước has a row of its own: Phụ đề and Hỗ trợ share a row, the preview shares none (DOM order: Phụ đề, Hỗ trợ, Xem trước)', async () => {
    mount({}, view())
    await ready()
    const row = (name: string) => screen.getByRole('region', { name }).parentElement as HTMLElement
    expect(row('Phụ đề')).toBe(row('Hỗ trợ'))
    expect(row('Xem trước')).not.toBe(row('Phụ đề'))
    expect(row('Xem trước').children).toHaveLength(1)
    expect(row('Phụ đề').children).toHaveLength(2)
    const order = [...document.querySelectorAll('section[aria-labelledby]')].map((s) => s.querySelector('h2,h3')?.textContent)
    expect(order).toEqual(['Ngôn ngữ / Language', 'Phụ đề', 'Hỗ trợ', 'Xem trước'])
  })

  it('the rows wrap by themselves (no breakpoint to forget): CardRow wraps and a card has one named basis', () => {
    expect(readFileSync('src/kit/components/CardRow/CardRow.module.css', 'utf8')).toMatch(/flex-wrap:\s*wrap/)
    expect(readFileSync('src/kit/components/Card/Card.module.css', 'utf8')).toMatch(/flex:\s*1 1 var\(--size-card-basis\)/)
  })
})
