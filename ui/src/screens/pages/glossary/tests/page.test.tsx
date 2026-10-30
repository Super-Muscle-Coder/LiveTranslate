import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type {
  GlossarySavedView,
  GlossarySetupView,
  GlossaryTableView,
  ManageGlossaryUiRouters,
  ViewResult,
} from '../../../../logic/workflows/manage_glossary_ui/routers'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { NavigationContext } from '../../../navigation_context'
import { GlossaryPage } from '../GlossaryPage'

afterEach(cleanup)

type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const sys = (code: string, message: string): Failure<'rejected'> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

const setupView = (over: Partial<GlossarySetupView> = {}): GlossarySetupView => ({
  directions: [
    { id: 'en>vi', label: 'Tiếng Anh → Tiếng Việt' },
    { id: 'vi>en', label: 'Tiếng Việt → Tiếng Anh' },
  ],
  selectedDirectionId: 'en>vi',
  noDirectionText: null,
  ...over,
})
const tableOf = (directionId: string, rows: Array<[string, string]>): GlossaryTableView => ({
  directionId,
  rows: rows.map(([source, target]) => ({ source, target })),
})

type Over = Partial<Record<'prepare' | 'load' | 'save', ReturnType<typeof vi.fn>>> & { glossaryEnabled?: boolean }

function mount(over: Over = {}, saved: Record<string, Array<[string, string]>> = { 'en>vi': [['cat', 'mèo']] }) {
  // The fake keeps what the engine "holds", so hasChanges means what it means for real.
  const held: Record<string, Array<[string, string]>> = JSON.parse(JSON.stringify(saved)) as Record<string, Array<[string, string]>>
  let current = ''
  const manageGlossary = {
    prepare: over.prepare ?? vi.fn(async () => ({ kind: 'ok' as const, view: setupView() })),
    load:
      over.load ??
      vi.fn(async (id: string) => {
        current = id
        return { kind: 'ok' as const, view: tableOf(id, held[id] ?? []) }
      }),
    save:
      over.save ??
      vi.fn(async (draft: { directionId: string; rows: Array<{ source: string; target: string }> }): Promise<ViewResult<GlossarySavedView>> => {
        held[draft.directionId] = draft.rows.map((r) => [r.source.trim(), r.target.trim()])
        return { kind: 'ok', view: { ...tableOf(draft.directionId, held[draft.directionId] ?? []), text: 'Đã lưu bảng thuật ngữ.' } }
      }),
    hasChanges: vi.fn((id: string, rows: Array<{ source: string; target: string }>) => {
      const engine = held[id] ?? []
      if (current !== id) return false
      return engine.length !== rows.length || rows.some((r, i) => engine[i]?.[0] !== r.source.trim() || engine[i]?.[1] !== r.target.trim())
    }),
  }
  const guard = { current: null as (() => string | null) | null }
  const navigation = { goTo: vi.fn(), setLeaveGuard: vi.fn((g: (() => string | null) | null) => (guard.current = g)) }
  const settingsView = { glossaryEnabled: over.glossaryEnabled ?? true }
  const manageSettings = {
    subscribe: vi.fn((l: (v: typeof settingsView) => void) => {
      l(settingsView)
      return () => undefined
    }),
    load: vi.fn(async () => ({ kind: 'ok' as const, view: settingsView })),
  }
  const routers = { manageGlossary: manageGlossary as unknown as ManageGlossaryUiRouters, manageSettings } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <NavigationContext.Provider value={navigation}>
        <GlossaryPage />
      </NavigationContext.Provider>
    </LogicContext.Provider>,
  )
  return { manageGlossary, guard, navigation, ...utils }
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}
const cell = (label: string) => screen.getByLabelText(label) as HTMLInputElement
const type = (label: string, value: string) => fireEvent.change(cell(label), { target: { value } })

describe('opening the page', () => {
  it('ok: the first direction is chosen and its table loaded, one editable row per term', async () => {
    const t = mount()
    expect(await screen.findByLabelText('Thuật ngữ gốc, dòng 1')).toBeTruthy()
    expect((screen.getByLabelText('Chiều dịch') as HTMLSelectElement).value).toBe('en>vi')
    expect(cell('Thuật ngữ gốc, dòng 1').value).toBe('cat')
    expect(cell('Cách dịch, dòng 1').value).toBe('mèo')
    expect(t.manageGlossary.load).toHaveBeenCalledWith('en>vi')
    expect(button('Hoàn tác thay đổi chưa lưu').disabled).toBe(true)
    expect(screen.queryByText('Có thay đổi chưa lưu.')).toBeNull()
  })

  it('an empty table says so', async () => {
    mount({}, {})
    expect(await screen.findByText(/Bảng chưa có dòng nào/)).toBeTruthy()
  })

  it('no direction: the guiding sentence, no table and no buttons', async () => {
    mount({ prepare: vi.fn(async () => ({ kind: 'ok' as const, view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: 'Chưa có chiều dịch nào để sửa thuật ngữ.' }) })) })
    expect((await screen.findByRole('alert')).textContent).toBe('Chưa có chiều dịch nào để sửa thuật ngữ.')
    expect(screen.queryByRole('button', { name: 'Lưu' })).toBeNull()
  })

  it.each([
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
    ['contract_violation', violation],
  ])('prepare %s: the sentence, no form', async (_k, result) => {
    mount({ prepare: vi.fn(async () => result) })
    expect((await screen.findByRole('alert')).textContent).toBe(result.message)
    expect(screen.queryByLabelText('Chiều dịch')).toBeNull()
  })

  it('prepare unreachable: the sentence and a retry', async () => {
    const prepare = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: setupView() })
    mount({ prepare })
    expect((await screen.findByRole('alert')).textContent).toContain('Không kết nối được tới engine.')
    await click('Thử lại')
    expect(await screen.findByLabelText('Chiều dịch')).toBeTruthy()
  })

  it.each([
    ['rejected', sys('ERR_VALIDATION', 'Engine không chấp nhận chiều dịch này.')],
    ['contract_violation', violation],
  ])('load %s: the sentence and NO table (so nothing wrong can be saved over the real one)', async (_k, result) => {
    mount({ load: vi.fn(async () => result) })
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Lưu' })).toBeNull()
    expect(screen.queryByRole('region', { name: /Bảng thuật ngữ/ })).toBeNull()
  })

  it('load unreachable: the sentence and a retry that reads the same table again', async () => {
    const load = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: tableOf('en>vi', [['cat', 'mèo']]) })
    mount({ load })
    await screen.findByText('Không kết nối được tới engine.')
    await click('Đọc bảng lại')
    expect(load).toHaveBeenCalledTimes(2)
    expect(await screen.findByLabelText('Thuật ngữ gốc, dòng 1')).toBeTruthy()
  })
})

describe('editing and saving (plan P10)', () => {
  it('"Thêm dòng" adds an empty row and puts the focus in its source cell; each row has named cells and a named Remove button', async () => {
    mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    await click('Thêm dòng')
    expect(document.activeElement).toBe(cell('Thuật ngữ gốc, dòng 2'))
    expect(button('Xóa dòng 1')).toBeTruthy()
    expect(button('Xóa dòng 2')).toBeTruthy()
    await click('Thêm dòng')
    expect(document.activeElement).toBe(cell('Thuật ngữ gốc, dòng 3'))
  })

  it('typing marks the table as changed; putting it back unmarks it', async () => {
    mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'con mèo')
    expect(screen.getByText('Có thay đổi chưa lưu.')).toBeTruthy()
    expect(button('Hoàn tác thay đổi chưa lưu').disabled).toBe(false)
    type('Cách dịch, dòng 1', 'mèo')
    expect(screen.queryByText('Có thay đổi chưa lưu.')).toBeNull()
  })

  it('"Lưu" sends the whole table; the confirmation is shown and the changed mark goes away', async () => {
    const t = mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    await click('Thêm dòng')
    type('Thuật ngữ gốc, dòng 2', ' dog ')
    type('Cách dịch, dòng 2', 'chó')
    await click('Lưu')
    expect(t.manageGlossary.save).toHaveBeenCalledWith({
      directionId: 'en>vi',
      rows: [
        { source: 'cat', target: 'mèo' },
        { source: ' dog ', target: 'chó' },
      ],
    })
    expect(await screen.findByText('Đã lưu bảng thuật ngữ.')).toBeTruthy()
    expect(screen.queryByText('Có thay đổi chưa lưu.')).toBeNull()
    expect(cell('Thuật ngữ gốc, dòng 2').value).toBe('dog')
  })

  it('removing a row removes it and the focus goes to the table, not to nowhere', async () => {
    mount({}, { 'en>vi': [['a', 'b'], ['c', 'd']] })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 2')
    await click('Xóa dòng 1')
    expect(cell('Thuật ngữ gốc, dòng 1').value).toBe('c')
    expect(screen.queryByLabelText('Thuật ngữ gốc, dòng 2')).toBeNull()
    expect(document.activeElement).toBe(screen.getByRole('region', { name: /Bảng thuật ngữ/ }))
  })

  it('a cell that failed the check shows its sentence and is marked invalid for screen readers; nothing is saved', async () => {
    const save = vi.fn(async (): Promise<ViewResult<GlossarySavedView>> => ({
      kind: 'rejected',
      origin: 'input',
      code: 'INPUT_FORMAT',
      message: 'Bảng thuật ngữ có dòng chưa hợp lệ. Hãy sửa các ô được đánh dấu.',
      fieldErrors: { 'row0.target': 'Cần nhập cách dịch.', 'row1.source': 'Thuật ngữ gốc này đã có ở dòng khác.' },
    }))
    mount({ save }, { 'en>vi': [['a', 'b'], ['a', 'c']] })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 2')
    await click('Lưu')
    expect((await screen.findByText(/dòng chưa hợp lệ/)).closest('[role="alert"]')).not.toBeNull()
    const target1 = cell('Cách dịch, dòng 1')
    expect(target1.getAttribute('aria-invalid')).toBe('true')
    expect(document.getElementById(target1.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Cần nhập cách dịch.')
    expect(cell('Thuật ngữ gốc, dòng 2').getAttribute('aria-invalid')).toBe('true')
    expect(cell('Thuật ngữ gốc, dòng 1').getAttribute('aria-invalid')).toBe('false')
    expect(screen.queryByText('Đã lưu bảng thuật ngữ.')).toBeNull()
  })

  it('the error marks go away as soon as the user edits', async () => {
    const save = vi.fn(async (): Promise<ViewResult<GlossarySavedView>> => ({
      kind: 'rejected',
      origin: 'input',
      code: 'INPUT_FORMAT',
      message: 'Bảng thuật ngữ có dòng chưa hợp lệ.',
      fieldErrors: { 'row0.target': 'Cần nhập cách dịch.' },
    }))
    mount({ save })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    await click('Lưu')
    await screen.findByText('Cần nhập cách dịch.')
    type('Cách dịch, dòng 1', 'x')
    expect(screen.queryByText('Cần nhập cách dịch.')).toBeNull()
  })

  it('engine refuses (400): the sentence, the rows stay and are still marked as unsaved', async () => {
    const save = vi.fn(async () => sys('ERR_VALIDATION', 'Engine không nhận bảng thuật ngữ này. Bảng chưa được lưu.'))
    mount({ save })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    await click('Lưu')
    expect((await screen.findByText(/Bảng chưa được lưu/)).closest('[role="alert"]')).not.toBeNull()
    expect(cell('Cách dịch, dòng 1').value).toBe('khác')
    expect(screen.getByText('Có thay đổi chưa lưu.')).toBeTruthy()
  })

  it.each([
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('save %s: the sentence, the rows stay, never "Đã lưu"', async (_k, result) => {
    mount({ save: vi.fn(async () => result) })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    await click('Lưu')
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
    expect(cell('Cách dịch, dòng 1').value).toBe('khác')
    expect(screen.queryByText('Đã lưu bảng thuật ngữ.')).toBeNull()
  })

  it('unreachable on save offers to save again', async () => {
    const save = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: { ...tableOf('en>vi', [['cat', 'khác']]), text: 'Đã lưu bảng thuật ngữ.' } })
    mount({ save })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    await click('Lưu')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Lưu lại')
    expect(save).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Đã lưu bảng thuật ngữ.')).toBeTruthy()
  })

  it('"Hoàn tác thay đổi chưa lưu" goes back to the last saved table without asking the engine', async () => {
    const t = mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    await click('Thêm dòng')
    type('Cách dịch, dòng 1', 'khác')
    await click('Hoàn tác thay đổi chưa lưu')
    expect(cell('Cách dịch, dòng 1').value).toBe('mèo')
    expect(screen.queryByLabelText('Thuật ngữ gốc, dòng 2')).toBeNull()
    expect(t.manageGlossary.load).toHaveBeenCalledTimes(1)
    expect(screen.queryByText('Có thay đổi chưa lưu.')).toBeNull()
  })
})

describe('changing direction with unsaved rows (plan P10)', () => {
  const choose = async (value: string) => {
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Chiều dịch'), { target: { value } })
    })
  }

  it('without unsaved rows it just switches and loads the other table, no question', async () => {
    const t = mount({}, { 'en>vi': [['cat', 'mèo']], 'vi>en': [['mèo', 'cat']] })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    await choose('vi>en')
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.manageGlossary.load).toHaveBeenLastCalledWith('vi>en')
    expect(cell('Thuật ngữ gốc, dòng 1').value).toBe('mèo')
  })

  it('with unsaved rows it asks; staying keeps the direction, the rows and the focus on the safe answer', async () => {
    const t = mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    await choose('vi>en')
    const dialog = screen.getByRole('alertdialog')
    expect(dialog.textContent).toContain('thay đổi chưa lưu')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Ở lại bảng này' }))
    await click('Ở lại bảng này')
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect((screen.getByLabelText('Chiều dịch') as HTMLSelectElement).value).toBe('en>vi')
    expect(cell('Cách dịch, dòng 1').value).toBe('khác')
    expect(t.manageGlossary.load).toHaveBeenCalledTimes(1)
  })

  it('confirming throws the rows away and loads the other direction', async () => {
    const t = mount({}, { 'en>vi': [['cat', 'mèo']], 'vi>en': [['mèo', 'cat']] })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    await choose('vi>en')
    await click('Đổi chiều, bỏ thay đổi')
    expect(t.manageGlossary.load).toHaveBeenLastCalledWith('vi>en')
    expect((screen.getByLabelText('Chiều dịch') as HTMLSelectElement).value).toBe('vi>en')
    expect(cell('Thuật ngữ gốc, dòng 1').value).toBe('mèo')
  })
})

describe('leaving the page (plan P10)', () => {
  it('no unsaved rows: the page registers no guard (leaving is free)', async () => {
    const t = mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    expect(t.guard.current).toBeNull()
  })

  it('unsaved rows: a guard that returns the question; saving removes it; unmounting removes it', async () => {
    const t = mount()
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    type('Cách dịch, dòng 1', 'khác')
    expect(t.guard.current?.()).toContain('thay đổi chưa lưu')
    await click('Lưu')
    await screen.findByText('Đã lưu bảng thuật ngữ.')
    expect(t.guard.current).toBeNull()
    type('Cách dịch, dòng 1', 'lại khác')
    expect(t.guard.current).not.toBeNull()
    t.unmount()
    expect(t.guard.current).toBeNull()
  })
})

describe('H5: the reminder when the glossary switch is off', () => {
  it('shows one line pointing to the settings page while the switch is off, and none while it is on', async () => {
    mount({ glossaryEnabled: false })
    expect(await screen.findByText(/Bảng thuật ngữ đang tắt/)).toBeTruthy()
    cleanup()
    mount({ glossaryEnabled: true })
    await screen.findByLabelText('Thuật ngữ gốc, dòng 1')
    expect(screen.queryByText(/Bảng thuật ngữ đang tắt/)).toBeNull()
  })
})
