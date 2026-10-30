import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ManageSettingsUiRouters, SettingsView, ViewResult } from '../../../../logic/workflows/manage_settings_ui/routers'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { SettingsPage } from '../SettingsPage'

afterEach(cleanup)

const view = (over: Partial<SettingsView> = {}): SettingsView => ({
  uiLanguage: 'vi',
  fontScale: 1,
  fontScaleText: '100%',
  theme: 'system',
  showSourceLine: true,
  measurementMode: false,
  glossaryEnabled: true,
  canSmaller: true,
  canLarger: true,
  selection: { sourceLang: 'vi', targetLang: 'en', deviceName: null, hostApi: null, measurementMode: false },
  ...over,
})
type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const sys = (code: string, message: string): Failure<'rejected'> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

type Over = Partial<Record<'load' | 'setFontScale' | 'setTheme' | 'setShowSourceLine' | 'setMeasurementMode' | 'setGlossaryEnabled', ReturnType<typeof vi.fn>>>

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
    setFontScale: over.setFontScale ?? vi.fn(async (a: string) => confirmed({ fontScale: a === 'larger' ? 1.1 : 1, fontScaleText: a === 'larger' ? '110%' : '100%' })()),
    setTheme: over.setTheme ?? vi.fn(async (t: string) => confirmed({ theme: t as SettingsView['theme'] })()),
    setShowSourceLine: over.setShowSourceLine ?? vi.fn(async (s: boolean) => confirmed({ showSourceLine: s })()),
    setGlossaryEnabled: over.setGlossaryEnabled ?? vi.fn(async (g: boolean) => confirmed({ glossaryEnabled: g })()),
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
  const routers = { manageSettings: manageSettings as unknown as ManageSettingsUiRouters } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <SettingsPage />
    </LogicContext.Provider>,
  )
  return { manageSettings, ...utils }
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}

describe('opening the page', () => {
  it('ok: font size in words, three buttons, theme, source line, measurement mode with the warning, and a preview', async () => {
    mount()
    expect(await screen.findByText('Cỡ chữ phụ đề: 100%')).toBeTruthy()
    for (const name of ['Nhỏ hơn', 'Lớn hơn', 'Mặc định']) expect(button(name)).toBeTruthy()
    expect((screen.getByLabelText('Chủ đề phụ đề') as HTMLSelectElement).value).toBe('system')
    expect((screen.getByRole('switch', { name: 'Hiện dòng chữ nguồn' }) as HTMLInputElement).checked).toBe(true)
    const measurement = screen.getByRole('switch', { name: 'Chế độ đo' }) as HTMLInputElement
    expect(measurement.checked).toBe(false)
    expect(screen.getByText(/ghi vào nhật ký trên máy này/)).toBeTruthy()
    expect(measurement.getAttribute('aria-describedby')).toBeTruthy()
    expect(screen.getByText('Xin chào các bạn.')).toBeTruthy()
  })

  it('offers exactly the switches the contract settings need here (source line, glossary, measurement mode) and no language or micro', async () => {
    mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    expect(screen.getAllByRole('switch').map((s) => s.getAttribute('id'))).toEqual(['showSourceLine', 'glossaryEnabled', 'measurementMode'])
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
  ])('%s: the sentence, no controls', async (_k, result) => {
    mount({ load: vi.fn(async () => result) })
    expect((await screen.findByRole('alert')).textContent).toBe(result.message)
    expect(screen.queryByRole('button', { name: 'Lớn hơn' })).toBeNull()
  })

  it('unreachable: the sentence and a retry that reads the settings again', async () => {
    const load = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: view() })
    const t = mount({ load })
    expect((await screen.findByRole('alert')).textContent).toContain('Không kết nối được tới engine.')
    await click('Đọc cài đặt lại')
    expect(t.manageSettings.load).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Cỡ chữ phụ đề: 100%')).toBeTruthy()
  })
})

describe('changes (plan P6, P7)', () => {
  it('"Lớn hơn" asks for one step and the text follows what the engine confirmed', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await click('Lớn hơn')
    expect(t.manageSettings.setFontScale).toHaveBeenCalledWith('larger')
    expect(await screen.findByText('Cỡ chữ phụ đề: 110%')).toBeTruthy()
    expect(screen.getByText('Đã lưu cài đặt.')).toBeTruthy()
  })

  it('"Nhỏ hơn" and "Mặc định" ask for their own action', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await click('Nhỏ hơn')
    await click('Mặc định')
    expect(t.manageSettings.setFontScale.mock.calls.map((c) => c[0])).toEqual(['smaller', 'default'])
  })

  it('the engine refuses the size (400): its sentence is shown and the old value stays', async () => {
    const setFontScale = vi.fn(async () => sys('ERR_VALIDATION', 'Engine không nhận cỡ chữ này. Cỡ chữ giữ nguyên như cũ.'))
    mount({ setFontScale })
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await click('Lớn hơn')
    expect((await screen.findByText(/Engine không nhận cỡ chữ này/)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.getByText('Cỡ chữ phụ đề: 100%')).toBeTruthy()
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
  })

  it('theme: choosing "Tối" sends "dark"; the preview scope changes', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Chủ đề phụ đề'), { target: { value: 'dark' } })
    })
    expect(t.manageSettings.setTheme).toHaveBeenCalledWith('dark')
    expect(screen.getByText('Xin chào các bạn.').closest('[data-theme]')?.getAttribute('data-theme')).toBe('dark')
  })

  it('source line off: the preview keeps only the translation', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Hiện dòng chữ nguồn' }))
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
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Chủ đề phụ đề'), { target: { value: 'light' } })
    })
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.queryByText('Đã lưu cài đặt.')).toBeNull()
  })

  it('every control is disabled while a change is being saved', async () => {
    let finish: (v: unknown) => void = () => undefined
    const setTheme = vi.fn(() => new Promise((resolve) => (finish = resolve)))
    mount({ setTheme })
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Chủ đề phụ đề'), { target: { value: 'dark' } })
    })
    expect(button('Lớn hơn').disabled).toBe(true)
    expect((screen.getByRole('switch', { name: 'Chế độ đo' }) as HTMLInputElement).disabled).toBe(true)
    await act(async () => finish({ kind: 'ok', view: view({ theme: 'dark' }) }))
    expect(button('Lớn hơn').disabled).toBe(false)
  })
})

describe('measurement mode (plan P8)', () => {
  it('turning it on asks first; nothing is sent until the user confirms; the safe answer has the focus', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Chế độ đo' }))
    })
    const dialog = screen.getByRole('alertdialog')
    expect(dialog.textContent).toContain('chữ nhận dạng và bản dịch của phiên được ghi vào nhật ký')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Không bật' }))
    expect(t.manageSettings.setMeasurementMode).not.toHaveBeenCalled()
    await click('Bật chế độ đo')
    expect(t.manageSettings.setMeasurementMode).toHaveBeenCalledWith(true)
    expect((screen.getByRole('switch', { name: 'Chế độ đo' }) as HTMLInputElement).checked).toBe(true)
  })

  it('"Không bật" and Escape leave it off and send nothing', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Chế độ đo' }))
    })
    await click('Không bật')
    expect(screen.queryByRole('alertdialog')).toBeNull()
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Chế độ đo' }))
    })
    fireEvent.keyDown(screen.getByRole('alertdialog'), { key: 'Escape' })
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.manageSettings.setMeasurementMode).not.toHaveBeenCalled()
    expect((screen.getByRole('switch', { name: 'Chế độ đo' }) as HTMLInputElement).checked).toBe(false)
  })

  it('turning it off needs no question', async () => {
    const t = mount({}, view({ measurementMode: true }))
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    await act(async () => {
      fireEvent.click(screen.getByRole('switch', { name: 'Chế độ đo' }))
    })
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.manageSettings.setMeasurementMode).toHaveBeenCalledWith(false)
  })

  it('the warning says it applies from the next session', async () => {
    mount()
    expect(await screen.findByText(/Có hiệu lực từ phiên sau/)).toBeTruthy()
  })
})

describe('plan U-004 H3: the font-size buttons stop at the range', () => {
  it('at the biggest size "Lớn hơn" is off and "Nhỏ hơn" is on; at the smallest the other way round', async () => {
    mount({}, view({ fontScale: 3, fontScaleText: '300%', canLarger: false, canSmaller: true }))
    await screen.findByText('Cỡ chữ phụ đề: 300%')
    expect(button('Lớn hơn').disabled).toBe(true)
    expect(button('Nhỏ hơn').disabled).toBe(false)
    cleanup()
    mount({}, view({ fontScale: 0.5, fontScaleText: '50%', canLarger: true, canSmaller: false }))
    await screen.findByText('Cỡ chữ phụ đề: 50%')
    expect(button('Nhỏ hơn').disabled).toBe(true)
    expect(button('Lớn hơn').disabled).toBe(false)
  })

  it('in the middle of the range both are on', async () => {
    mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    expect(button('Nhỏ hơn').disabled).toBe(false)
    expect(button('Lớn hơn').disabled).toBe(false)
  })
})

describe('plan U-004 H5: the glossary switch', () => {
  it('is a switch named "Dùng bảng thuật ngữ khi dịch" with the line "Áp dụng từ phiên dịch sau"; flipping it asks the engine', async () => {
    const t = mount()
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    const toggle = screen.getByRole('switch', { name: 'Dùng bảng thuật ngữ khi dịch' }) as HTMLInputElement
    expect(toggle.checked).toBe(true)
    expect(screen.getByText('Áp dụng từ phiên dịch sau.')).toBeTruthy()
    await act(async () => {
      fireEvent.click(toggle)
    })
    expect(t.manageSettings.setGlossaryEnabled).toHaveBeenCalledWith(false)
  })

  it('shows the state the engine confirmed when it is off', async () => {
    mount({}, view({ glossaryEnabled: false }))
    await screen.findByText('Cỡ chữ phụ đề: 100%')
    expect((screen.getByRole('switch', { name: 'Dùng bảng thuật ngữ khi dịch' }) as HTMLInputElement).checked).toBe(false)
  })
})
