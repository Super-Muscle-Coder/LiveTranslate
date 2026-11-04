// The "Gửi báo lỗi" card of the settings page (U-006b R4): one press = one call of exportAndSave, and every result is said.
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { DownloadView, ExportDiagnosticsUiRouters, ViewResult } from '../../../../logic/workflows/export_diagnostics_ui/routers'
import { createTranslator } from '../../../../logic/shared/i18n/translator'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { SupportCard } from '../SupportCard'

afterEach(cleanup)

type Result = ViewResult<DownloadView | null>
const sys = (code: string, message: string): Result => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {}, details: 'đường/dẫn/kỹ/thuật' })

function mount(exportAndSave: () => Promise<Result>, recordingText = false) {
  const fn = vi.fn(exportAndSave)
  const routers = {
    exportDiagnostics: { exportAndSave: fn, supportText: (r: boolean) => (r ? 'REC' : 'NORMAL') } as unknown as ExportDiagnosticsUiRouters,
    interfaceText: createTranslator('vi'),
  } as unknown as LogicRouters
  render(
    <LogicContext.Provider value={routers}>
      <SupportCard recordingText={recordingText} />
    </LogicContext.Provider>,
  )
  return fn
}
const press = async () => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Lưu tệp báo lỗi…' }))
  })
}

describe('the card', () => {
  it('says what it is and offers one button', () => {
    mount(async () => ({ kind: 'ok', view: null }))
    expect(screen.getByRole('region', { name: 'Hỗ trợ' })).toBeTruthy()
    expect(screen.queryByText('Gửi báo lỗi')).toBeNull() // U-006c: the card title "Hỗ trợ" says it; one sentence, one button
    expect(screen.getByText('NORMAL')).toBeTruthy()
    expect(screen.getAllByRole('button')).toHaveLength(1)
  })

  it('its sentence is the logic\'s sentence for the mode that is on', () => {
    mount(async () => ({ kind: 'ok', view: null }), true)
    expect(screen.getByText('REC')).toBeTruthy()
    expect(screen.queryByText('NORMAL')).toBeNull()
  })
})

describe('one press, one export', () => {
  it('a press calls exportAndSave exactly once and says the name that was saved', async () => {
    const save = mount(async () => ({ kind: 'ok', view: { text: 'Đã lưu bao-loi.zip.' } }))
    await press()
    expect(save).toHaveBeenCalledTimes(1)
    expect(screen.getByText('Đã lưu bao-loi.zip.').closest('[role="status"]')).not.toBeNull()
  })

  it('every press is its own call', async () => {
    const save = mount(async () => ({ kind: 'ok', view: { text: 'Đã lưu.' } }))
    await press()
    await press()
    expect(save).toHaveBeenCalledTimes(2)
  })

  it('closing the dialog of Windows (a null view) is not an error and says nothing', async () => {
    mount(async () => ({ kind: 'ok', view: null }))
    await press()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByRole('status')).toBeNull()
  })

  it('while it works the button shows it and cannot be pressed twice', async () => {
    let finish: (r: Result) => void = () => undefined
    const save = mount(() => new Promise<Result>((resolve) => (finish = resolve)))
    await press()
    const busy = screen.getByRole('button', { name: 'Đang lưu…' }) as HTMLButtonElement
    expect(busy.disabled).toBe(true)
    fireEvent.click(busy)
    expect(save).toHaveBeenCalledTimes(1)
    await act(async () => finish({ kind: 'ok', view: null }))
    expect((screen.getByRole('button', { name: 'Lưu tệp báo lỗi…' }) as HTMLButtonElement).disabled).toBe(false)
  })
})

describe('what went wrong', () => {
  it.each([
    ['unreachable', { kind: 'unreachable', message: 'Không kết nối được tới engine.' } as Result],
    ['contract_violation', { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' } as Result],
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
  ])('%s: the sentence and "Thử lại", which repeats the same single call', async (_k, result) => {
    const save = mount(async () => result)
    await press()
    const alert = screen.getByRole('alert')
    expect(alert.textContent).toBe((result as { message: string }).message)
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Thử lại' }))
    })
    expect(save).toHaveBeenCalledTimes(2)
  })

  it('the code and the engine\'s own words stay behind a closed "Chi tiết kỹ thuật"', async () => {
    mount(async () => sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.'))
    await press()
    const details = screen.getByText('Chi tiết kỹ thuật').closest('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    expect(within(details).getByText('Mã lỗi: ERR_INTERNAL')).toBeTruthy()
  })

  it('a new press clears the old failure while it works', async () => {
    let n = 0
    mount(async () => (n++ === 0 ? sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.') : { kind: 'ok', view: { text: 'Đã lưu.' } }))
    await press()
    expect(screen.getByRole('alert')).toBeTruthy()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Thử lại' }))
    })
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByText('Đã lưu.')).toBeTruthy()
  })
})
