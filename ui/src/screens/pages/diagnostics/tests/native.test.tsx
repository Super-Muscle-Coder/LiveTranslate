// Plan U-005 Viec 2.2 at the screen: closing the Windows save dialog says nothing.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { BundleView, DownloadView, ExportDiagnosticsUiRouters, ViewResult } from '../../../../logic/workflows/export_diagnostics_ui/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { DiagnosticsPage } from '../DiagnosticsPage'

afterEach(cleanup)

const bundle: BundleView = { fileName: 'diagnostics-1.zip', sizeText: '2,0 KB', filesText: '6 tệp' }

function mount(download: () => Promise<ViewResult<DownloadView | null>>) {
  const exportDiagnostics = {
    explanation: () => ({ lines: ['Gói gồm nhật ký.'] }),
    createBundle: vi.fn(async () => ({ kind: 'ok' as const, view: bundle })),
    download: vi.fn(download),
  }
  const routers = { exportDiagnostics: exportDiagnostics as unknown as ExportDiagnosticsUiRouters, nativeDialogs: fakeNativeDialogs({ available: true }).routers, interfaceText: testInterfaceText() } as unknown as LogicRouters
  render(
    <LogicContext.Provider value={routers}>
      <DiagnosticsPage />
    </LogicContext.Provider>,
  )
  return exportDiagnostics
}

const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}

describe('saving in the application window', () => {
  it('saved: the sentence of the result', async () => {
    mount(async () => ({ kind: 'ok', view: { text: 'Đã lưu my-bundle.zip.' } }))
    await click('Tạo gói chẩn đoán')
    await click('Tải về máy')
    expect(await screen.findByText('Đã lưu my-bundle.zip.')).toBeTruthy()
  })

  it('closing the dialog: no alert, no success sentence, and the button can be pressed again', async () => {
    const t = mount(async () => ({ kind: 'ok', view: null }))
    await click('Tạo gói chẩn đoán')
    await click('Tải về máy')
    expect(t.download).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByText(/Đã lưu|Đã tải/)).toBeNull()
    expect((screen.getByRole('button', { name: 'Tải về máy' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('a dialog that could not open: its sentence as an alert', async () => {
    mount(async () => ({ kind: 'rejected', origin: 'system', code: 'NATIVE_DIALOG_FAILED', message: 'Không mở được hộp chọn của Windows.', fieldErrors: {} }))
    await click('Tạo gói chẩn đoán')
    await click('Tải về máy')
    expect((await screen.findByRole('alert')).textContent).toContain('Không mở được hộp chọn của Windows.')
  })

  it('a result shown earlier is cleared when the dialog is closed the next time', async () => {
    const answers: ViewResult<DownloadView | null>[] = [{ kind: 'ok', view: { text: 'Đã lưu a.zip.' } }, { kind: 'ok', view: null }]
    mount(async () => answers.shift() ?? { kind: 'ok', view: null })
    await click('Tạo gói chẩn đoán')
    await click('Tải về máy')
    expect(await screen.findByText('Đã lưu a.zip.')).toBeTruthy()
    await click('Tải về máy')
    expect(screen.queryByText('Đã lưu a.zip.')).toBeNull()
  })
})
