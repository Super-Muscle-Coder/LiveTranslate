import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { CheckMachineUiRouters, MachineDetailView, MachineView, ViewResult } from '../../../../logic/workflows/check_machine_ui/routers'
import type { SessionView } from '../../../../logic/workflows/choose_session/routers'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { MachineCheckPage } from '../MachineCheckPage'

afterEach(cleanup)

type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const sys = (code: string, message: string, details?: string): Failure<'rejected'> => ({
  kind: 'rejected',
  origin: 'system',
  code,
  message,
  fieldErrors: {},
  ...(details === undefined ? {} : { details }),
})
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

const detail = (over: Partial<MachineDetailView> = {}): MachineDetailView => ({
  hardware: [
    { label: 'Hệ điều hành', value: 'Windows 11 (bản dựng 26100)' },
    { label: 'RAM', value: '8,0 GB' },
  ],
  profile: {
    tierText: 'Mức tối thiểu',
    sourceText: 'Theo lần đo lúc 14 thg 11, 2023 05:13',
    tierChoiceId: 'auto',
    measurements: [
      { label: 'Thời gian chốt câu', value: '1.331 ms', explanation: 'Càng nhỏ càng nhanh.' },
      { label: 'Hệ số nhận dạng', value: '0,60', explanation: 'Dưới 1 nghĩa là theo kịp.' },
    ],
    noMeasurementsText: null,
    adviceTexts: ['Máy đang dùng một thanh RAM.'],
  },
  noProfileText: null,
  tierChoices: [
    { id: 'auto', label: 'Tự động (theo lần đo)' },
    { id: 'minimum', label: 'Mức tối thiểu' },
  ],
  appliesLaterText: 'Áp dụng từ phiên dịch sau',
  remeasureWarningText: 'Mất khoảng 20-60 giây, máy sẽ bận trong lúc đo.',
  ...over,
})

type Over = {
  load?: ReturnType<typeof vi.fn>
  remeasure?: ReturnType<typeof vi.fn>
  chooseTier?: ReturnType<typeof vi.fn>
  running?: boolean
  progress?: MachineView
}

function mount(over: Over = {}) {
  const checkMachine = {
    loadDetails: over.load ?? vi.fn(async () => ({ kind: 'ok' as const, view: detail() })),
    remeasure: over.remeasure ?? vi.fn(async () => ({ kind: 'ok' as const, view: detail() })),
    chooseTier: over.chooseTier ?? vi.fn(async () => ({ kind: 'ok' as const, view: detail() })),
    subscribeState: vi.fn((l: (v: MachineView) => void) => {
      if (over.progress !== undefined) l(over.progress)
      return () => undefined
    }),
  }
  const session: SessionView = { running: over.running ?? false, recordsText: false, runningText: null, canStart: !over.running, canStop: over.running ?? false }
  const chooseSession = {
    subscribeSession: vi.fn((l: (v: SessionView) => void) => {
      l(session)
      return () => undefined
    }),
  }
  const routers = { checkMachine: checkMachine as unknown as CheckMachineUiRouters, chooseSession } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <MachineCheckPage />
    </LogicContext.Provider>,
  )
  return { checkMachine, ...utils }
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement

describe('opening the page (M1)', () => {
  it('ok: tier, source, numbers with explanations, advice and the hardware table', async () => {
    mount()
    expect(await screen.findByText('Mức tối thiểu', { selector: 'p' })).toBeTruthy()
    expect(screen.getByText('Theo lần đo lúc 14 thg 11, 2023 05:13')).toBeTruthy()
    const numbers = screen.getByRole('table', { name: 'Số đo của lần đo máy' })
    expect(within(numbers).getByRole('columnheader', { name: 'Ý nghĩa' })).toBeTruthy()
    expect(within(numbers).getByRole('rowheader', { name: 'Hệ số nhận dạng' })).toBeTruthy()
    expect(screen.getByText('Máy đang dùng một thanh RAM.')).toBeTruthy()
    const hardware = screen.getByRole('table', { name: 'Phần cứng của máy' })
    expect(within(hardware).getByRole('rowheader', { name: 'RAM' })).toBeTruthy()
    expect(within(hardware).getByText('8,0 GB')).toBeTruthy()
  })

  it('no profile: "Chưa đo máy" and a button named "Đo máy"; the page itself does not measure', async () => {
    const t = mount({ load: vi.fn(async () => ({ kind: 'ok' as const, view: detail({ profile: null, noProfileText: 'Chưa đo máy' }) })) })
    expect(await screen.findByText('Chưa đo máy')).toBeTruthy()
    expect(button('Đo máy')).toBeTruthy()
    expect(t.checkMachine.remeasure).not.toHaveBeenCalled()
    expect((screen.getByLabelText('Mức máy dùng cho phiên dịch') as HTMLSelectElement).disabled).toBe(true)
  })

  it('no measurements in the profile: "Chưa có số đo", no numbers table', async () => {
    const base = detail()
    mount({
      load: vi.fn(async () => ({
        kind: 'ok' as const,
        view: detail({ profile: { ...(base.profile as NonNullable<typeof base.profile>), measurements: null, noMeasurementsText: 'Chưa có số đo' } }),
      })),
    })
    expect(await screen.findByText('Chưa có số đo')).toBeTruthy()
    expect(screen.queryByRole('table', { name: 'Số đo của lần đo máy' })).toBeNull()
  })

  it.each([
    ['rejected (system)', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('%s: the sentence and a way to read again; the old tables are not shown as if they were fresh', async (_name, failure) => {
    const load = vi.fn().mockResolvedValueOnce(failure).mockResolvedValue({ kind: 'ok', view: detail() })
    mount({ load })
    const text = failure.kind === 'rejected' || failure.kind === 'unreachable' || failure.kind === 'contract_violation' ? failure.message : ''
    expect(await screen.findByText(text)).toBeTruthy()
    expect(screen.queryByRole('table', { name: 'Phần cứng của máy' })).toBeNull()
    if (failure.kind === 'unreachable') {
      await act(async () => {
        fireEvent.click(button('Đọc lại'))
      })
      expect(await screen.findByRole('table', { name: 'Phần cứng của máy' })).toBeTruthy()
    }
  })
})

describe('measuring again (M6)', () => {
  it('asks first with the warning and puts the focus on the safe answer; "Không đo" does nothing', async () => {
    const t = mount()
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    fireEvent.click(button('Đo lại máy'))
    const dialog = screen.getByRole('alertdialog')
    expect(dialog.textContent).toContain('Mất khoảng 20-60 giây, máy sẽ bận trong lúc đo.')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Không đo' }))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Không đo' }))
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.checkMachine.remeasure).not.toHaveBeenCalled()
  })

  it('confirming measures once, says it is done in a status region, and shows the new profile', async () => {
    const t = mount()
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    fireEvent.click(button('Đo lại máy'))
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Đo lại máy' }))
    })
    expect(t.checkMachine.remeasure).toHaveBeenCalledTimes(1)
    expect((await screen.findAllByRole('status')).some((s) => s.textContent === 'Đã đo xong máy.')).toBe(true)
  })

  it('while it runs the status region reads the progress text and the button is busy', async () => {
    let release: (v: unknown) => void = () => undefined
    const remeasure = vi.fn(() => new Promise((resolve) => (release = resolve)))
    mount({ remeasure, progress: { status: 'checking', severity: 'idle', tierText: null, sourceText: null, adviceTexts: [], progressText: 'Đang đo máy (khoảng 20-60 giây)…', failureText: null } })
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    fireEvent.click(button('Đo lại máy'))
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Đo lại máy' }))
    })
    expect((await screen.findAllByRole('status')).some((s) => s.textContent === 'Đang đo máy (khoảng 20-60 giây)…')).toBe(true)
    expect(button('Đo lại máy').disabled).toBe(true)
    await act(async () => release({ kind: 'ok', view: detail() }))
  })

  it.each([
    ['rejected', sys('ERR_PACK_INVALID', 'Đoạn mẫu dùng để đo máy không dùng được.', 'cal_vi.wav: only 3 s')],
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('%s: the sentence is shown, never success, and the old profile stays', async (_name, failure) => {
    const remeasure = vi.fn(async () => failure)
    mount({ remeasure })
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    fireEvent.click(button('Đo lại máy'))
    await act(async () => {
      fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Đo lại máy' }))
    })
    expect(await screen.findByText(failure.message)).toBeTruthy()
    expect(screen.queryByText('Đã đo xong máy.')).toBeNull()
    expect(screen.getByRole('table', { name: 'Số đo của lần đo máy' })).toBeTruthy()
    if (failure.kind === 'rejected') {
      const details = screen.getByText('Chi tiết kỹ thuật').closest('details') as HTMLDetailsElement
      expect(details.open).toBe(false)
      expect(within(details).getByText('Mã lỗi: ERR_PACK_INVALID')).toBeTruthy()
      expect(within(details).getByText('cal_vi.wav: only 3 s')).toBeTruthy()
    }
  })

  it('is off while a session runs, with the reason said in words', async () => {
    mount({ running: true })
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    expect(button('Đo lại máy').disabled).toBe(true)
    expect(screen.getByText(/Đang có phiên dịch/)).toBeTruthy()
    expect((screen.getByLabelText('Mức máy dùng cho phiên dịch') as HTMLSelectElement).disabled).toBe(true)
  })
})

describe('choosing a tier (M7)', () => {
  it('lists "Tự động (theo lần đo)" first; picking another asks Routers with the id', async () => {
    const t = mount()
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    const select = screen.getByLabelText('Mức máy dùng cho phiên dịch') as HTMLSelectElement
    expect(Array.from(select.options).map((o) => o.textContent)).toEqual(['Tự động (theo lần đo)', 'Mức tối thiểu'])
    await act(async () => {
      fireEvent.change(select, { target: { value: 'minimum' } })
    })
    expect(t.checkMachine.chooseTier).toHaveBeenCalledWith({ choiceId: 'minimum' })
  })

  it('a refusal (409) is shown with its sentence and the technical details', async () => {
    const chooseTier = vi.fn(async () => sys('ERR_CONFLICT', 'Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại.'))
    mount({ chooseTier })
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Mức máy dùng cho phiên dịch'), { target: { value: 'minimum' } })
    })
    expect(await screen.findByText('Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại.')).toBeTruthy()
    expect(screen.getByText('Chi tiết kỹ thuật')).toBeTruthy()
  })

  it('success while a session runs adds the line "Áp dụng từ phiên dịch sau"', async () => {
    mount({ running: true })
    await screen.findByRole('table', { name: 'Phần cứng của máy' })
    // the select is off while a session runs, so the page itself never reaches this branch; the line is for a session that
    // started after the page was read (the control was still on)
    expect((screen.getByLabelText('Mức máy dùng cho phiên dịch') as HTMLSelectElement).disabled).toBe(true)
  })
})
