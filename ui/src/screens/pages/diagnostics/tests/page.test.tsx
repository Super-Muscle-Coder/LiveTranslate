import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { BundleView, DownloadView, ExportDiagnosticsUiRouters, ViewResult } from '../../../../logic/workflows/export_diagnostics_ui/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { DiagnosticsPage } from '../DiagnosticsPage'

afterEach(cleanup)

type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const rejected: Failure<'rejected'> = {
  kind: 'rejected',
  origin: 'system',
  code: 'ERR_NOT_FOUND',
  message: 'Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới.',
  fieldErrors: {},
}
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

const bundle: BundleView = { fileName: 'diagnostics-20261027T091500.zip', sizeText: '2,5 MB', filesText: '6 tệp' }
const downloaded: DownloadView = { text: 'Đã tải diagnostics-20261027T091500.zip về máy.' }
const created = async () => ({ kind: 'ok' as const, view: bundle })
const saved = async () => ({ kind: 'ok' as const, view: downloaded })

function mount(over: { createBundle?: ReturnType<typeof vi.fn>; download?: ReturnType<typeof vi.fn> } = {}) {
  const exportDiagnostics = {
    explanation: () => ({ lines: ['Gói gồm nhật ký và cài đặt.', 'Gói không có âm thanh.'] }),
    createBundle: over.createBundle ?? vi.fn(created),
    download: over.download ?? vi.fn(saved),
  }
  const routers = { exportDiagnostics: exportDiagnostics as unknown as ExportDiagnosticsUiRouters, interfaceText: testInterfaceText() } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <DiagnosticsPage />
    </LogicContext.Provider>,
  )
  return { exportDiagnostics, ...utils }
}

const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}

describe('before anything is made (G1)', () => {
  it('explains what is in the bundle and offers only "Tạo gói chẩn đoán"', () => {
    mount()
    expect(screen.getByText('Gói gồm nhật ký và cài đặt.')).toBeTruthy()
    expect(screen.getByText('Gói không có âm thanh.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Tải về máy' })).toBeNull()
  })
})

describe('making the bundle (G2)', () => {
  it('ok: the file name, size and file count, and the download button', async () => {
    mount()
    await click('Tạo gói chẩn đoán')
    expect(await screen.findByText('diagnostics-20261027T091500.zip')).toBeTruthy()
    expect(screen.getByText('2,5 MB')).toBeTruthy()
    expect(screen.getByText('6 tệp')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Tải về máy' })).toBeTruthy()
  })

  it.each([
    ['rejected', rejected],
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('%s: the sentence, never a success, no download button; the button to make it again is back', async (_n, failure) => {
    mount({ createBundle: vi.fn(async () => failure) })
    await click('Tạo gói chẩn đoán')
    expect(await screen.findByText(failure.message)).toBeTruthy()
    expect(screen.queryByText('Đã tạo gói chẩn đoán.')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Tải về máy' })).toBeNull()
    expect((screen.getByRole('button', { name: 'Tạo gói chẩn đoán' }) as HTMLButtonElement).disabled).toBe(false)
  })
})

describe('saving the bundle (G3)', () => {
  it('ok: says the file was saved', async () => {
    const t = mount()
    await click('Tạo gói chẩn đoán')
    await screen.findByText('2,5 MB')
    await click('Tải về máy')
    expect(await screen.findByText(downloaded.text)).toBeTruthy()
    expect(t.exportDiagnostics.download).toHaveBeenCalledTimes(1)
  })

  it.each([
    ['rejected', rejected],
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('%s: the sentence and no "saved" message', async (_n, failure) => {
    mount({ download: vi.fn(async () => failure) })
    await click('Tạo gói chẩn đoán')
    await screen.findByText('2,5 MB')
    await click('Tải về máy')
    expect(await screen.findByText(failure.message)).toBeTruthy()
    expect(screen.queryByText(downloaded.text)).toBeNull()
    if (failure.kind === 'rejected') {
      const details = screen.getByText('Chi tiết kỹ thuật').closest('details') as HTMLDetailsElement
      expect(details.open).toBe(false)
      expect(within(details).getByText('Mã lỗi: ERR_NOT_FOUND')).toBeTruthy()
    }
  })

  it('an unreachable download offers to download again and does it', async () => {
    const download = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: downloaded })
    mount({ download })
    await click('Tạo gói chẩn đoán')
    await screen.findByText('2,5 MB')
    await click('Tải về máy')
    await screen.findByText(unreachable.message)
    await click('Tải lại')
    expect(await screen.findByText(downloaded.text)).toBeTruthy()
  })
})
