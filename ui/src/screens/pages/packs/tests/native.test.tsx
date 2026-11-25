// Plan U-005 Viec 2.1 at the screen: one button "Thêm gói", two paths chosen by whether the bridge is there.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ManagePacksUiRouters, UploadDoneView, UploadProgressView, ViewResult } from '../../../../logic/workflows/manage_packs_ui/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { PacksPage } from '../PacksPage'

afterEach(cleanup)

const DONE: UploadDoneView = { packId: 'asr-vi', version: '1.0.0', text: 'Đã cài gói asr-vi bản 1.0.0.' }

function mount(opts: { available?: boolean; importFromDialog?: () => Promise<ViewResult<UploadDoneView | null>> } = {}) {
  const native = fakeNativeDialogs({ available: opts.available ?? false })
  const managePacks = {
    list: vi.fn(async () => ({ kind: 'ok', view: { rows: [], emptyText: 'Chưa có gói ngôn ngữ nào.', checkFailed: false } })),
    subscribeChecks: vi.fn(() => () => undefined),
    licenses: vi.fn(async () => ({ kind: 'ok', view: { entries: [] } })),
    upload: vi.fn(async (): Promise<ViewResult<UploadDoneView>> => ({ kind: 'ok', view: DONE })),
    importFromDialog: vi.fn(opts.importFromDialog ?? (async (): Promise<ViewResult<UploadDoneView | null>> => ({ kind: 'ok', view: DONE }))),
    subscribeUpload: vi.fn((l: (v: UploadProgressView) => void) => {
      l({ phase: 'idle', percent: null, text: '' })
      return () => undefined
    }),
  }
  const routers = { managePacks: managePacks as unknown as ManagePacksUiRouters, nativeDialogs: native.routers, interfaceText: testInterfaceText() } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <PacksPage />
    </LogicContext.Provider>,
  )
  return { managePacks, native, ...utils }
}

const addButton = () => screen.getByRole('button', { name: 'Thêm gói' }) as HTMLButtonElement
const fileInput = (c: HTMLElement) => c.querySelector('input[type="file"]')

describe('in a browser (no bridge)', () => {
  it('the button opens the browser chooser: the file input is there, a chosen file is uploaded, the dialog path is never used', async () => {
    const t = mount()
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    const input = fileInput(t.container) as HTMLInputElement
    expect(input).not.toBeNull()
    await act(async () => {
      fireEvent.change(input, { target: { files: [new File(['z'], 'pack.zip')] } })
    })
    expect(t.managePacks.upload).toHaveBeenCalledOnce()
    expect(t.managePacks.importFromDialog).not.toHaveBeenCalled()
  })
})

describe('in the application window (bridge present)', () => {
  it('the same button opens the Windows dialog through Routers, with no hidden file input and no upload', async () => {
    const t = mount({ available: true })
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    expect(fileInput(t.container)).toBeNull()
    await act(async () => {
      fireEvent.click(addButton())
    })
    expect(t.managePacks.importFromDialog).toHaveBeenCalledOnce()
    expect(t.managePacks.upload).not.toHaveBeenCalled()
    expect(await screen.findByText(DONE.text)).toBeTruthy()
    // the list and the licences were read again after the import
    expect(t.managePacks.list).toHaveBeenCalledTimes(2)
    expect(t.managePacks.licenses).toHaveBeenCalledTimes(2)
  })

  it('closing the dialog says nothing: no alert, no success text, the list is not read again, the button is usable again', async () => {
    const t = mount({ available: true, importFromDialog: async () => ({ kind: 'ok', view: null }) })
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    await act(async () => {
      fireEvent.click(addButton())
    })
    expect(t.managePacks.importFromDialog).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByText(DONE.text)).toBeNull()
    expect(t.managePacks.list).toHaveBeenCalledTimes(1)
    expect(addButton().disabled).toBe(false)
  })

  it('a refused import shows its sentence as an alert', async () => {
    mount({
      available: true,
      importFromDialog: async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_PACK_INVALID', message: 'Tệp này không phải gói hợp lệ.', fieldErrors: {} }),
    })
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    await act(async () => {
      fireEvent.click(addButton())
    })
    expect((await screen.findByRole('alert')).textContent).toBe('Tệp này không phải gói hợp lệ.')
  })

  it('a dialog that could not open shows its sentence', async () => {
    mount({
      available: true,
      importFromDialog: async () => ({ kind: 'rejected', origin: 'system', code: 'NATIVE_DIALOG_FAILED', message: 'Không mở được hộp chọn của Windows.', fieldErrors: {} }),
    })
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    await act(async () => {
      fireEvent.click(addButton())
    })
    expect((await screen.findByRole('alert')).textContent).toBe('Không mở được hộp chọn của Windows.')
  })
})

describe('the bridge appears after the page painted', () => {
  it('the web chooser first, the Windows dialog after the bridge says it is ready', async () => {
    const t = mount()
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    expect(fileInput(t.container)).not.toBeNull()
    await act(async () => {
      t.native.appear()
    })
    expect(fileInput(t.container)).toBeNull()
    await act(async () => {
      fireEvent.click(addButton())
    })
    expect(t.managePacks.importFromDialog).toHaveBeenCalledOnce()
  })

  it('the page stops listening when it goes away', async () => {
    const t = mount()
    await screen.findByText('Chưa có gói ngôn ngữ nào.')
    t.unmount()
    // appearing now must not touch the unmounted page (no state update warning)
    const error = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    t.native.appear()
    expect(error).not.toHaveBeenCalled()
    error.mockRestore()
  })
})
