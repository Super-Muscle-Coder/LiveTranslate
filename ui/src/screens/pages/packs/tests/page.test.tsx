import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type {
  LicenseListView,
  ManagePacksUiRouters,
  PackListView,
  PackRowView,
  RemoveDoneView,
  UploadDoneView,
  UploadProgressView,
  VerifyView,
  ViewResult,
} from '../../../../logic/workflows/manage_packs_ui/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { PacksPage } from '../PacksPage'

afterEach(cleanup)

const row = (over: Partial<PackRowView> = {}): PackRowView => ({
  packId: 'asr-vi',
  version: '1.0.0',
  kindText: 'Nhận dạng giọng nói',
  languagesText: 'Tiếng Việt',
  directionsText: 'Không có',
  scopeText: 'Tiếng Việt',
  sizeText: '123,5 MB',
  integrityText: 'Toàn vẹn',
  integrityTone: 'ok',
  licenseName: 'CC-BY-4.0',
  originText: 'Đã nhập thêm',
  removeConfirmText: 'Gỡ gói asr-vi 1.0.0? Các chiều dịch dùng gói này sẽ không còn cho tới khi bạn thêm lại.',
  ...over,
})
const MT_ROW = row({ packId: 'mt-envit5', kindText: 'Dịch', scopeText: 'Tiếng Anh → Tiếng Việt', removeConfirmText: 'Gỡ gói mt-envit5 1.0.0? Các chiều dịch dùng gói này sẽ không còn.' })

const okList = (rows: PackRowView[] = [row(), MT_ROW]): ViewResult<PackListView> => ({
  kind: 'ok',
  view: { rows, emptyText: rows.length === 0 ? 'Chưa có gói ngôn ngữ nào.' : null, checkFailed: false },
})
type Failure<K extends 'rejected' | 'unreachable' | 'contract_violation'> = Extract<ViewResult<never>, { kind: K }>
const sys = (code: string, message: string): Failure<'rejected'> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })
const unreachable: Failure<'unreachable'> = { kind: 'unreachable', message: 'Không kết nối được tới engine.' }
const violation: Failure<'contract_violation'> = { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }

type Over = {
  list?: ReturnType<typeof vi.fn>
  licenses?: ReturnType<typeof vi.fn>
  upload?: ReturnType<typeof vi.fn>
  remove?: ReturnType<typeof vi.fn>
  verify?: ReturnType<typeof vi.fn>
}

function mount(over: Over = {}) {
  let pushProgress: (v: UploadProgressView) => void = () => undefined
  const managePacks = {
    list: over.list ?? vi.fn(async () => okList()),
    licenses: over.licenses ?? vi.fn(async (): Promise<ViewResult<LicenseListView>> => ({ kind: 'ok', view: { entries: [] } })),
    upload: over.upload ?? vi.fn(async (): Promise<ViewResult<UploadDoneView>> => ({ kind: 'ok', view: { packId: 'asr-vi', version: '1.0.0', text: 'Đã cài gói asr-vi bản 1.0.0.' } })),
    remove: over.remove ?? vi.fn(async (): Promise<ViewResult<RemoveDoneView>> => ({ kind: 'ok', view: { text: 'Đã gỡ gói asr-vi.' } })),
    verify:
      over.verify ??
      vi.fn(async (): Promise<ViewResult<VerifyView>> => ({
        kind: 'ok',
        view: { rows: [{ packId: 'asr-vi', ok: true, text: 'Toàn vẹn (5 tệp đã kiểm).' }], summaryText: 'Mọi gói đều toàn vẹn.', allOk: true },
      })),
    subscribeChecks: vi.fn(() => () => undefined),
    subscribeUpload: vi.fn((l: (v: UploadProgressView) => void) => {
      pushProgress = l
      l({ phase: 'idle', percent: null, text: '' })
      return () => undefined
    }),
  }
  const routers = { managePacks: managePacks as unknown as ManagePacksUiRouters, nativeDialogs: fakeNativeDialogs().routers, interfaceText: testInterfaceText() } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <PacksPage />
    </LogicContext.Provider>,
  )
  const pick = async (name = 'pack.zip') => {
    const input = utils.container.querySelector('input[type="file"]') as HTMLInputElement
    await act(async () => {
      fireEvent.change(input, { target: { files: [new File(['z'], name)] } })
    })
  }
  return { managePacks, pick, progress: (v: UploadProgressView) => act(() => pushProgress(v)), ...utils }
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}

describe('opening the page', () => {
  it('ok: a row for every pack with its kind, size, integrity and a Remove button named after the pack', async () => {
    mount()
    expect(await screen.findByText('asr-vi 1.0.0')).toBeTruthy()
    expect(screen.getByText('mt-envit5 1.0.0')).toBeTruthy()
    expect(screen.getAllByText('123,5 MB')).toHaveLength(2)
    expect(screen.getByText('Tiếng Anh → Tiếng Việt')).toBeTruthy()
    expect(button('Gỡ gói asr-vi 1.0.0')).toBeTruthy()
    expect(button('Gỡ gói mt-envit5 1.0.0')).toBeTruthy()
    const table = screen.getByRole('table')
    expect(within(table).getAllByRole('rowheader').map((c) => c.textContent)).toEqual(['asr-vi 1.0.0', 'mt-envit5 1.0.0'])
  })

  it('ok with no pack: the guiding sentence instead of the table', async () => {
    mount({ list: vi.fn(async () => okList([])) })
    expect(await screen.findByText('Chưa có gói ngôn ngữ nào.')).toBeTruthy()
    expect(screen.queryByRole('table')).toBeNull()
  })

  it('rejected: the sentence, no table', async () => {
    mount({ list: vi.fn(async () => sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')) })
    expect((await screen.findByRole('alert')).textContent).toBe('Engine báo lỗi nội bộ.')
    expect(screen.queryByRole('table')).toBeNull()
  })

  it('unreachable: the sentence and a button that reads the list again', async () => {
    const list = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue(okList())
    mount({ list })
    expect((await screen.findByRole('alert')).textContent).toContain('Không kết nối được tới engine.')
    await click('Đọc danh sách lại')
    expect(list).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('asr-vi 1.0.0')).toBeTruthy()
  })

  it('contract_violation: the sentence, nothing that looks like a list', async () => {
    mount({ list: vi.fn(async () => violation) })
    expect((await screen.findByRole('alert')).textContent).toBe(violation.message)
    expect(screen.queryByRole('table')).toBeNull()
    expect(screen.queryByText('asr-vi 1.0.0')).toBeNull()
  })
})

describe('adding a pack (plan P1)', () => {
  it('the chosen file goes to Routers with its name; the list and licences are read again after success', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    await t.pick('asr-vi-1.0.0.zip')
    expect(t.managePacks.upload).toHaveBeenCalledTimes(1)
    const draft = t.managePacks.upload.mock.calls[0]?.[0] as { fileName: string; content: Blob }
    expect(draft.fileName).toBe('asr-vi-1.0.0.zip')
    expect(draft.content).toBeInstanceOf(Blob)
    expect(await screen.findByText('Đã cài gói asr-vi bản 1.0.0.')).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(2)
    expect(t.managePacks.licenses).toHaveBeenCalledTimes(2)
  })

  it('the file chooser offers .zip first', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    expect((t.container.querySelector('input[type="file"]') as HTMLInputElement).accept).toBe('.zip')
  })

  it('progress: a bar named after the task, the stage in words, and nothing else can be started meanwhile', async () => {
    let finish: (v: ViewResult<UploadDoneView>) => void = () => undefined
    const upload = vi.fn(() => new Promise<ViewResult<UploadDoneView>>((resolve) => (finish = resolve)))
    const t = mount({ upload })
    await screen.findByText('asr-vi 1.0.0')
    await t.pick()
    await t.progress({ phase: 'uploading', percent: 42, text: 'Đang tải lên 40%' })
    const bar = screen.getByRole('progressbar', { name: 'Tiến trình thêm gói' })
    expect(bar.getAttribute('aria-valuenow')).toBe('42')
    expect(screen.getByText('Đang tải lên 40%').getAttribute('aria-live')).toBe('polite')
    expect(button('Kiểm tra gói').disabled).toBe(true)
    expect(button('Thêm gói').disabled).toBe(true)
    expect(button('Gỡ gói asr-vi 1.0.0').disabled).toBe(true)
    await t.progress({ phase: 'installing', percent: null, text: 'Đang kiểm và cài gói…' })
    expect(screen.getByRole('progressbar', { name: 'Tiến trình thêm gói' }).hasAttribute('aria-valuenow')).toBe(false)
    expect(screen.getByText('Đang kiểm và cài gói…')).toBeTruthy()
    await t.progress({ phase: 'idle', percent: null, text: '' })
    await act(async () => finish({ kind: 'ok', view: { packId: 'a', version: '1', text: 'Xong.' } }))
    expect(screen.queryByRole('progressbar')).toBeNull()
    expect(button('Kiểm tra gói').disabled).toBe(false)
  })

  it.each([
    ['rejected', sys('ERR_PACK_INVALID', 'Tệp này không phải gói ngôn ngữ hợp lệ.'), 'Tệp này không phải gói ngôn ngữ hợp lệ.'],
    ['unreachable', unreachable, 'Không kết nối được tới engine.'],
    ['contract_violation', violation, violation.message],
  ])('%s: the sentence is shown, never a success, and the list is not read again', async (_k, result, text) => {
    const t = mount({ upload: vi.fn(async () => result) })
    await screen.findByText('asr-vi 1.0.0')
    await t.pick()
    expect((await screen.findByText(text)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.queryByText(/Đã cài gói/)).toBeNull()
    expect(t.managePacks.list).toHaveBeenCalledTimes(1)
  })

  it('after a failure the same file can be chosen again', async () => {
    const upload = vi.fn().mockResolvedValueOnce(sys('ERR_PACK_INVALID', 'Hỏng.')).mockResolvedValue({ kind: 'ok', view: { packId: 'a', version: '1', text: 'Xong.' } })
    const t = mount({ upload })
    await screen.findByText('asr-vi 1.0.0')
    await t.pick('same.zip')
    await screen.findByText('Hỏng.')
    await t.pick('same.zip')
    expect(upload).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Xong.')).toBeTruthy()
  })
})

describe('removing a pack (plan P2)', () => {
  it('asks first with the pack name and the consequence; the safe answer has the focus; Cancel removes nothing', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói mt-envit5 1.0.0')
    const dialog = screen.getByRole('alertdialog')
    expect(dialog.textContent).toContain('Gỡ gói mt-envit5 1.0.0?')
    expect(dialog.textContent).toContain('chiều dịch')
    expect(document.activeElement).toBe(within(dialog).getByRole('button', { name: 'Giữ lại' }))
    await click('Giữ lại')
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.managePacks.remove).not.toHaveBeenCalled()
  })

  it('Escape closes the question without removing', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói asr-vi 1.0.0')
    fireEvent.keyDown(screen.getByRole('alertdialog'), { key: 'Escape' })
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(t.managePacks.remove).not.toHaveBeenCalled()
  })

  it('confirming removes exactly that pack and reads the list again', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói mt-envit5 1.0.0')
    await click('Gỡ gói')
    expect(t.managePacks.remove).toHaveBeenCalledWith({ packId: 'mt-envit5' })
    expect(await screen.findByText('Đã gỡ gói asr-vi.')).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(2)
  })

  it('409 (in use by the session): the sentence is shown and the list is NOT read again', async () => {
    const remove = vi.fn(async () => sys('ERR_CONFLICT', 'Gói đang được dùng trong phiên. Hãy dừng phiên trước khi gỡ gói.'))
    const t = mount({ remove })
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói asr-vi 1.0.0')
    await click('Gỡ gói')
    expect(await screen.findByText(/dừng phiên trước khi gỡ gói/)).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(1)
  })

  it('404 (gone already): the sentence AND the list is read again', async () => {
    const remove = vi.fn(async () => sys('ERR_NOT_FOUND', 'Gói này không còn trên máy. Danh sách đã được đọc lại.'))
    const t = mount({ remove })
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói asr-vi 1.0.0')
    await click('Gỡ gói')
    expect(await screen.findByText(/không còn trên máy/)).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(2)
  })

  it.each([
    ['unreachable', unreachable],
    ['contract_violation', violation],
  ])('%s: the sentence, never a success', async (_k, result) => {
    mount({ remove: vi.fn(async () => result) })
    await screen.findByText('asr-vi 1.0.0')
    await click('Gỡ gói asr-vi 1.0.0')
    await click('Gỡ gói')
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.queryByText(/Đã gỡ gói/)).toBeNull()
  })
})

describe('checking the packs (plan P3)', () => {
  it('ok: one sentence and a row per pack; the list is read again so the integrity column is fresh', async () => {
    const t = mount()
    await screen.findByText('asr-vi 1.0.0')
    await click('Kiểm tra gói')
    expect(await screen.findByText('Mọi gói đều toàn vẹn.')).toBeTruthy()
    expect(screen.getByText('Toàn vẹn (5 tệp đã kiểm).')).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(2)
  })

  it('a damaged pack is a warning, not a success', async () => {
    const verify = vi.fn(async () => ({
      kind: 'ok' as const,
      view: { rows: [{ packId: 'asr-vi', ok: false, text: 'Hỏng: 2 tệp không khớp.' }], summaryText: '1 gói bị hỏng. Hãy gỡ rồi thêm lại gói đó.', allOk: false },
    }))
    mount({ verify })
    await screen.findByText('asr-vi 1.0.0')
    await click('Kiểm tra gói')
    expect((await screen.findByText(/1 gói bị hỏng/)).closest('[role="alert"]')).not.toBeNull()
    expect(screen.getByText('Hỏng: 2 tệp không khớp.')).toBeTruthy()
  })

  it('unreachable: the sentence and a button that checks again', async () => {
    const verify = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: { rows: [], summaryText: 'Mọi gói đều toàn vẹn.', allOk: true } })
    mount({ verify })
    await screen.findByText('asr-vi 1.0.0')
    await click('Kiểm tra gói')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Kiểm tra lại')
    expect(verify).toHaveBeenCalledTimes(2)
  })

  it.each([
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
    ['contract_violation', violation],
  ])('%s: the sentence is shown', async (_k, result) => {
    mount({ verify: vi.fn(async () => result) })
    await screen.findByText('asr-vi 1.0.0')
    await click('Kiểm tra gói')
    expect((await screen.findByText(result.message)).closest('[role="alert"]')).not.toBeNull()
  })
})

describe('licences (plan P5)', () => {
  const entry = { packId: 'asr-vi', componentName: 'Zipformer-vi', licenseName: 'CC-BY-NC-SA-4.0', attributionText: 'Mô hình của các tác giả.', upstreamUrl: 'https://example.org/model', licenseText: 'Toàn văn\ndòng hai' }

  it('one openable section per entry: attribution, the address as plain text (not a link), and the full text in a focusable box', async () => {
    mount({ licenses: vi.fn(async () => ({ kind: 'ok' as const, view: { entries: [entry] } })) })
    const summary = await screen.findByText('Zipformer-vi (CC-BY-NC-SA-4.0), gói asr-vi')
    expect(summary.tagName).toBe('SUMMARY')
    expect(screen.getByText('Mô hình của các tác giả.')).toBeTruthy()
    expect(screen.getByText('Nguồn: https://example.org/model')).toBeTruthy()
    expect(screen.queryByRole('link')).toBeNull()
    const box = screen.getByLabelText('Toàn văn giấy phép của Zipformer-vi')
    expect(box.tabIndex).toBe(0)
    expect(box.textContent).toBe('Toàn văn\ndòng hai')
  })

  it('no entry: a plain sentence', async () => {
    mount()
    expect(await screen.findByText('Chưa có giấy phép nào để hiện.')).toBeTruthy()
  })

  it('unreachable: the sentence and a retry that reads licences only', async () => {
    const licenses = vi.fn().mockResolvedValueOnce(unreachable).mockResolvedValue({ kind: 'ok', view: { entries: [entry] } })
    const t = mount({ licenses })
    await screen.findByText('asr-vi 1.0.0')
    await click('Đọc giấy phép lại')
    expect(licenses).toHaveBeenCalledTimes(2)
    expect(t.managePacks.list).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(screen.getByText('Zipformer-vi (CC-BY-NC-SA-4.0), gói asr-vi')).toBeTruthy())
  })

  it.each([
    ['rejected', sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')],
    ['contract_violation', violation],
  ])('%s: the sentence', async (_k, result) => {
    mount({ licenses: vi.fn(async () => result) })
    await screen.findByText('asr-vi 1.0.0')
    expect(await screen.findByText(result.message)).toBeTruthy()
  })
})
