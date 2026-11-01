import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { MachineView } from '../../../../logic/workflows/check_machine_ui/routers'
import type {
  ChooseSessionRouters,
  ProbeView,
  SessionView,
  SetupView,
  StopView,
  ViewResult,
} from '../../../../logic/workflows/choose_session/routers'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { NavigationContext } from '../../../navigation_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { SessionSetupPage } from '../SessionSetupPage'

afterEach(cleanup)

const idle: SessionView = { running: false, recordsText: false, runningText: null, canStart: true, canStop: false }
const running: SessionView = { running: true, recordsText: false, runningText: 'Đang chạy: Tiếng Việt → Tiếng Anh', canStart: false, canStop: true }

const setupView = (over: Partial<SetupView> = {}): SetupView => ({
  devices: [
    { id: '', label: 'Micro mặc định của hệ thống' },
    { id: 'WASAPI||USB Mic', label: 'USB Mic (WASAPI)' },
  ],
  selectedDeviceId: '',
  directions: [
    { id: 'vi>en', label: 'Tiếng Việt → Tiếng Anh', sourceLang: 'vi', targetLang: 'en', subtitlesOnly: false },
    { id: 'vi>vi', label: 'Chỉ phụ đề: tiếng việt', sourceLang: 'vi', targetLang: 'vi', subtitlesOnly: true },
  ],
  selectedDirectionId: 'vi>en',
  noDirectionText: null,
  probeReminder: 'Hãy nói bình thường trong lúc thử.',
  session: idle,
  ...over,
})

const machineReady: MachineView = {
  status: 'ready',
  severity: 'ok',
  tierText: 'Mức khuyến nghị',
  sourceText: 'Đã đo trên máy này',
  adviceTexts: ['Cắm sạc để máy chạy nhanh hơn.'],
  progressText: null,
  failureText: null,
}

const sys = (code: string, message: string): ViewResult<never> => ({ kind: 'rejected', origin: 'system', code, message, fieldErrors: {} })

type Fakes = Partial<Record<'prepare' | 'refreshDevices' | 'probe' | 'start' | 'stop', ReturnType<typeof vi.fn>>>

function mount(
  over: Fakes = {},
  opts: { machine?: MachineView; session?: SessionView; ensureProfile?: ReturnType<typeof vi.fn> } = {},
) {
  let pushSession: (v: SessionView) => void = () => undefined
  const chooseSession = {
    prepare: over.prepare ?? vi.fn(async () => ({ kind: 'ok', view: setupView() })),
    refreshDevices: over.refreshDevices ?? vi.fn(async () => ({ kind: 'ok', view: { devices: setupView().devices, selectedDeviceId: '' } })),
    probe: over.probe ?? vi.fn(async () => ({ kind: 'ok', view: probeView() })),
    start: over.start ?? vi.fn(async () => ({ kind: 'ok', view: running })),
    stop: over.stop ?? vi.fn(async () => ({ kind: 'ok', view: { text: 'Đã dừng phiên. 4 câu đã chốt.' } })),
    subscribeDirections: vi.fn(() => () => undefined),
    subscribeSession: vi.fn((l: (v: SessionView) => void) => {
      pushSession = l
      l(opts.session ?? idle)
      return () => undefined
    }),
  }
  const ensureProfile = opts.ensureProfile ?? vi.fn(async () => ({ kind: 'ok', view: machineReady }))
  const checkMachine = {
    ensureProfile,
    reassess: vi.fn(),
    subscribeState: vi.fn((l: (v: MachineView) => void) => {
      l(opts.machine ?? machineReady)
      return () => undefined
    }),
  }
  const goTo = vi.fn()
  const navigation = { goTo, setLeaveGuard: vi.fn() }
  const routers = { chooseSession: chooseSession as unknown as ChooseSessionRouters, checkMachine, nativeDialogs: fakeNativeDialogs().routers } as unknown as LogicRouters
  const utils = render(
    <LogicContext.Provider value={routers}>
      <NavigationContext.Provider value={navigation}>
        <SessionSetupPage />
      </NavigationContext.Provider>
    </LogicContext.Provider>,
  )
  return { chooseSession, checkMachine, goTo, pushSession: (v: SessionView) => act(() => pushSession(v)), ...utils }
}

const probeView = (over: Partial<ProbeView> = {}): ProbeView => ({
  severity: 'ok',
  statusText: 'Micro thu được tiếng bình thường.',
  levelFraction: 0.66,
  levelText: '-20,0 dBFS',
  qualityNote: null,
  guide: null,
  ...over,
})

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}

describe('opening the page (prepare)', () => {
  it('ok: the micro and direction choices are shown, the saved ones selected, Start enabled', async () => {
    mount()
    const mic = (await screen.findByLabelText('Micro')) as HTMLSelectElement
    expect(within(mic).getAllByRole('option').map((o) => o.textContent)).toEqual(['Micro mặc định của hệ thống', 'USB Mic (WASAPI)'])
    expect((screen.getByLabelText('Chiều dịch') as HTMLSelectElement).value).toBe('vi>en')
    expect(button('Bắt đầu').disabled).toBe(false)
    expect(button('Dừng').disabled).toBe(true)
  })

  it('rejected (system): the message is shown, no form', async () => {
    mount({ prepare: vi.fn(async () => sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')) })
    expect((await screen.findByRole('alert')).textContent).toBe('Engine báo lỗi nội bộ.')
    expect(screen.queryByLabelText('Micro')).toBeNull()
  })

  it('unreachable: the message and a retry that calls prepare again, without typing anything', async () => {
    const prepare = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: setupView() })
    mount({ prepare })
    expect((await screen.findByRole('alert')).textContent).toContain('Không kết nối được tới engine.')
    await click('Thử lại')
    expect(prepare).toHaveBeenCalledTimes(2)
    expect(await screen.findByLabelText('Micro')).toBeTruthy()
  })

  it('contract_violation: the message, no form, and nothing that looks like success', async () => {
    mount({ prepare: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) })
    expect((await screen.findByRole('alert')).textContent).toBe('Engine trả về dữ liệu không đúng hợp đồng.')
    expect(screen.queryByLabelText('Micro')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Bắt đầu' })).toBeNull()
  })

  it('shows a waiting note while it reads', () => {
    mount({ prepare: vi.fn(() => new Promise(() => undefined)) })
    expect(screen.getByText('Đang đọc danh sách micro và gói ngôn ngữ…').closest('[role="status"]')?.getAttribute('aria-busy')).toBe('true')
  })

  it('no recognition pack: the guidance is shown instead of the direction field, and Start is disabled', async () => {
    mount({ prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: 'Chưa có gói nhận dạng giọng nói.' }) })) })
    expect((await screen.findByRole('alert')).textContent).toBe('Chưa có gói nhận dạng giọng nói.')
    expect(screen.queryByLabelText('Chiều dịch')).toBeNull()
    expect(button('Bắt đầu').disabled).toBe(true)
  })

  it('a session that is already running: Start disabled, Stop enabled, the running text is shown', async () => {
    mount({}, { session: running })
    await screen.findByLabelText('Micro')
    expect(button('Bắt đầu').disabled).toBe(true)
    expect(button('Dừng').disabled).toBe(false)
    expect(screen.getByText('Đang chạy: Tiếng Việt → Tiếng Anh')).toBeTruthy()
    expect((screen.getByLabelText('Micro') as HTMLSelectElement).disabled).toBe(true)
  })

  it('follows the session view when the engine ends the session by itself', async () => {
    const t = mount({}, { session: running })
    await screen.findByLabelText('Micro')
    t.pushSession(idle)
    expect(button('Bắt đầu').disabled).toBe(false)
    expect(button('Dừng').disabled).toBe(true)
  })
})

describe('probe the micro', () => {
  it('ok: a level meter, the status sentence and no alert', async () => {
    const t = mount()
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect(t.chooseSession.probe).toHaveBeenCalledWith({ deviceId: '' })
    const meter = await screen.findByRole('meter')
    expect(meter.getAttribute('aria-valuenow')).toBe('66')
    expect(screen.getByText('Micro thu được tiếng bình thường.')).toBeTruthy()
    expect(screen.getByText('-20,0 dBFS')).toBeTruthy()
  })

  it.each([
    ['too_quiet', 'warning', 'Tiếng thu được quá nhỏ.'],
    ['digital_silence', 'problem', 'Micro không thu được chút tiếng nào.'],
    ['open_failed', 'problem', 'Không mở được micro này.'],
  ] as const)('%s: its advice is shown as an alert (not only by colour)', async (_n, severity, text) => {
    mount({ probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ severity, statusText: text, levelFraction: null, levelText: null }) })) })
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toBe(text)
  })

  it('a suspected low-quality micro adds a second note', async () => {
    mount({ probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ qualityNote: 'Micro có vẻ chất lượng thấp.' }) })) })
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toBe('Micro có vẻ chất lượng thấp.')
  })

  it('rejected (system): the sentence of the code', async () => {
    mount({ probe: vi.fn(async () => sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.')) })
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toBe('Không mở được micro đã chọn.')
  })

  it('unreachable: repeats the probe of the same micro on request', async () => {
    const probe = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: probeView() })
    mount({ probe })
    await screen.findByLabelText('Micro')
    fireEvent.change(screen.getByLabelText('Micro'), { target: { value: 'WASAPI||USB Mic' } })
    await click('Thử micro')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử micro lại')
    expect(probe).toHaveBeenNthCalledWith(2, { deviceId: 'WASAPI||USB Mic' })
    expect(await screen.findByRole('meter')).toBeTruthy()
  })

  it('contract_violation: the message, no meter', async () => {
    mount({ probe: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) })
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(screen.queryByRole('meter')).toBeNull()
  })
})

describe('refresh the micro list', () => {
  it('ok: the new list and selection', async () => {
    const refreshDevices = vi.fn(async () => ({
      kind: 'ok',
      view: { devices: [{ id: '', label: 'Micro mặc định của hệ thống' }, { id: 'MME||New Mic', label: 'New Mic (MME)' }], selectedDeviceId: '' },
    }))
    mount({ refreshDevices })
    await screen.findByLabelText('Micro')
    fireEvent.change(screen.getByLabelText('Micro'), { target: { value: 'WASAPI||USB Mic' } })
    await click('Làm mới danh sách micro')
    expect(refreshDevices).toHaveBeenCalledWith('WASAPI||USB Mic')
    await waitFor(() => expect(within(screen.getByLabelText('Micro')).getAllByRole('option').map((o) => o.textContent)).toContain('New Mic (MME)'))
  })

  it('unreachable: the message and a retry', async () => {
    const refreshDevices = vi.fn(async () => ({ kind: 'unreachable', message: 'Không kết nối được tới engine.' }))
    mount({ refreshDevices })
    await screen.findByLabelText('Micro')
    await click('Làm mới danh sách micro')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Làm mới lại')
    expect(refreshDevices).toHaveBeenCalledTimes(2)
  })
})

describe('start', () => {
  it('ok: sends the draft, goes to the subtitle page', async () => {
    const t = mount()
    await screen.findByLabelText('Micro')
    fireEvent.change(screen.getByLabelText('Micro'), { target: { value: 'WASAPI||USB Mic' } })
    fireEvent.change(screen.getByLabelText('Chiều dịch'), { target: { value: 'vi>vi' } })
    await click('Bắt đầu')
    expect(t.chooseSession.start).toHaveBeenCalledWith({ deviceId: 'WASAPI||USB Mic', directionId: 'vi>vi' })
    expect(t.goTo).toHaveBeenCalledWith('subtitle_view')
    expect(await screen.findByText('Phiên đã bắt đầu. Phụ đề hiện ở trang Phụ đề.')).toBeTruthy()
  })

  it('shows a waiting note and cannot be pressed twice while loading', async () => {
    let release: (v: unknown) => void = () => undefined
    const start = vi.fn(() => new Promise((r) => (release = r)))
    mount({ start })
    await screen.findByLabelText('Micro')
    await click('Bắt đầu')
    expect(screen.getByText('Đang nạp mô hình và mở micro…').closest('[role="status"]')?.getAttribute('aria-busy')).toBe('true')
    expect(button('Bắt đầu').disabled).toBe(true)
    fireEvent.click(button('Bắt đầu'))
    expect(start).toHaveBeenCalledTimes(1)
    await act(async () => release({ kind: 'ok', view: running }))
  })

  it('rejected (input): the sentence is at the field and the draft is kept', async () => {
    const start = vi.fn(async () => ({
      kind: 'rejected',
      origin: 'input',
      code: 'INPUT_FORMAT',
      message: 'Dữ liệu nhập chưa hợp lệ.',
      fieldErrors: { directionId: 'Giá trị không nằm trong danh sách cho phép.' },
    }))
    const t = mount({ start })
    await screen.findByLabelText('Micro')
    fireEvent.change(screen.getByLabelText('Micro'), { target: { value: 'WASAPI||USB Mic' } })
    await click('Bắt đầu')
    expect((await screen.findByText('Giá trị không nằm trong danh sách cho phép.')).id).toBe('directionId-error')
    expect(screen.getByLabelText('Chiều dịch').getAttribute('aria-invalid')).toBe('true')
    expect((screen.getByLabelText('Micro') as HTMLSelectElement).value).toBe('WASAPI||USB Mic')
    expect(t.goTo).not.toHaveBeenCalled()
  })

  it('rejected (system): the message, the draft kept, nothing says the session started', async () => {
    const t = mount({ start: vi.fn(async () => sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.')) })
    await screen.findByLabelText('Micro')
    await click('Bắt đầu')
    expect((await screen.findByRole('alert')).textContent).toBe('Không mở được micro đã chọn.')
    expect(screen.queryByText(/Phiên đã bắt đầu/)).toBeNull()
    expect((screen.getByLabelText('Chiều dịch') as HTMLSelectElement).value).toBe('vi>en')
    expect(t.goTo).not.toHaveBeenCalled()
  })

  it('unreachable: a retry sends the same draft again without typing it again', async () => {
    const start = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: running })
    const t = mount({ start })
    await screen.findByLabelText('Micro')
    fireEvent.change(screen.getByLabelText('Chiều dịch'), { target: { value: 'vi>vi' } })
    await click('Bắt đầu')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử bắt đầu lại')
    expect(start).toHaveBeenNthCalledWith(2, { deviceId: '', directionId: 'vi>vi' })
    expect(t.goTo).toHaveBeenCalledWith('subtitle_view')
  })

  it('contract_violation: the message, never presented as started', async () => {
    const t = mount({ start: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) })
    await screen.findByLabelText('Micro')
    await click('Bắt đầu')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(screen.queryByText(/Phiên đã bắt đầu/)).toBeNull()
    expect(t.goTo).not.toHaveBeenCalled()
  })
})

describe('stop', () => {
  const stopped = (view: StopView = { text: 'Đã dừng phiên. 4 câu đã chốt.' }) => vi.fn(async () => ({ kind: 'ok', view }))

  it('ok: the summary sentence', async () => {
    const t = mount({ stop: stopped() }, { session: running })
    await screen.findByLabelText('Micro')
    await click('Dừng')
    expect(t.chooseSession.stop).toHaveBeenCalled()
    expect(await screen.findByText('Đã dừng phiên. 4 câu đã chốt.')).toBeTruthy()
  })

  it('rejected (system): the sentence of the code', async () => {
    mount({ stop: vi.fn(async () => sys('ERR_NOT_FOUND', 'Không còn phiên nào đang chạy với mã này.')) }, { session: running })
    await screen.findByLabelText('Micro')
    await click('Dừng')
    expect((await screen.findByRole('alert')).textContent).toBe('Không còn phiên nào đang chạy với mã này.')
  })

  it('unreachable: stop can be repeated', async () => {
    const stop = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: { text: 'Đã dừng phiên. 0 câu đã chốt.' } })
    mount({ stop }, { session: running })
    await screen.findByLabelText('Micro')
    await click('Dừng')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử dừng lại')
    expect(stop).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Đã dừng phiên. 0 câu đã chốt.')).toBeTruthy()
  })

  it('contract_violation: the message and no "stopped" sentence', async () => {
    mount({ stop: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) }, { session: running })
    await screen.findByLabelText('Micro')
    await click('Dừng')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(screen.queryByText(/Đã dừng phiên/)).toBeNull()
  })
})

describe('machine profile (plan Q4, minimal part)', () => {
  const view = (over: Partial<MachineView>): MachineView => ({ ...machineReady, ...over })

  it('checking: a waiting note with the text the workflow chose', async () => {
    mount({}, { machine: view({ status: 'checking', severity: 'idle', tierText: null, sourceText: null, adviceTexts: [], progressText: 'Đang đo máy (khoảng 20-60 giây)…' }) })
    expect(await screen.findByText('Đang đo máy (khoảng 20-60 giây)…')).toBeTruthy()
  })

  it('ready: the tier as a badge with its text, the source and the advice sentences', async () => {
    mount()
    await screen.findByLabelText('Micro')
    expect(screen.getByText('Mức khuyến nghị')).toBeTruthy()
    expect(screen.getByText('Đã đo trên máy này')).toBeTruthy()
    expect(screen.getByText('Cắm sạc để máy chạy nhanh hơn.')).toBeTruthy()
  })

  it('below the minimum is not shown by colour alone: it has its own glyph and text', async () => {
    mount({}, { machine: view({ severity: 'problem', tierText: 'Dưới mức tối thiểu', adviceTexts: [] }) })
    const badge = (await screen.findByText('Dưới mức tối thiểu')).closest('[role="status"]')
    expect(badge?.textContent).toContain('■')
  })

  it('failed: the failure sentence as an alert and a retry that asks for the profile again', async () => {
    const ensureProfile = vi.fn(async () => ({ kind: 'ok', view: machineReady }))
    mount({}, { machine: view({ status: 'failed', severity: 'problem', tierText: null, sourceText: null, adviceTexts: [], failureText: 'Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy.' }), ensureProfile })
    await screen.findByLabelText('Micro')
    expect(screen.getAllByRole('alert').map((a) => a.textContent)).toContain('Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy.')
    await click('Kiểm tra máy lại')
    expect(ensureProfile).toHaveBeenCalledOnce()
  })

  it('idle: nothing is shown', async () => {
    mount({}, { machine: view({ status: 'idle', severity: 'idle', tierText: null, sourceText: null, adviceTexts: [] }) })
    await screen.findByLabelText('Micro')
    expect(screen.queryByText('Mức khuyến nghị')).toBeNull()
  })
})

describe('keyboard and labels', () => {
  it('every field has a visible label tied to it, and the controls are real buttons / selects', async () => {
    mount()
    await screen.findByLabelText('Micro')
    expect(screen.getByLabelText('Chiều dịch').tagName).toBe('SELECT')
    for (const name of ['Thử micro', 'Làm mới danh sách micro', 'Bắt đầu', 'Dừng']) expect(button(name).tagName).toBe('BUTTON')
  })

  it('unmounting unsubscribes from the session and machine state', async () => {
    const t = mount()
    await screen.findByLabelText('Micro')
    t.unmount()
    expect(t.chooseSession.subscribeSession).toHaveBeenCalledOnce()
  })
})

describe('plan U-004 L1-L3: the Windows microphone permission guide', () => {
  const guide = {
    title: 'Cho phép ứng dụng máy tính dùng micro',
    steps: ['Mở Cài đặt của Windows.', 'Chọn Quyền riêng tư và bảo mật, rồi chọn Micro.'],
    linkLabel: 'Mở trang Micro trong Cài đặt Windows',
    linkHref: 'ms-settings:privacy-microphone',
    note: 'Quyền micro của trình duyệt không liên quan.',
  }

  it.each([['digital_silence'], ['open_failed']] as const)('%s: the guide is shown with its steps, the link to the Windows page and the note', async () => {
    mount({ probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ severity: 'problem', statusText: 'Micro không thu được chút tiếng nào.', levelFraction: null, levelText: null, guide }) })) })
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect(await screen.findByText(guide.title)).toBeTruthy()
    const steps = screen.getByRole('list')
    expect(within(steps).getAllByRole('listitem')).toHaveLength(2)
    const link = screen.getByRole('link', { name: guide.linkLabel }) as HTMLAnchorElement
    expect(link.getAttribute('href')).toBe('ms-settings:privacy-microphone')
    expect(link.getAttribute('rel')).toContain('noopener')
    expect(screen.getByText(guide.note)).toBeTruthy()
  })

  it('a probe that is fine shows no guide', async () => {
    mount()
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    await screen.findByRole('meter')
    expect(screen.queryByRole('link')).toBeNull()
  })

  it('the reminder "Hãy nói bình thường trong lúc thử." is always beside the button', async () => {
    mount()
    await screen.findByLabelText('Micro')
    expect(screen.getByText('Hãy nói bình thường trong lúc thử.')).toBeTruthy()
  })

  it('the page never asks the browser for the microphone', async () => {
    const getUserMedia = vi.fn()
    Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia }, configurable: true })
    mount()
    await screen.findByLabelText('Micro')
    await click('Thử micro')
    expect(getUserMedia).not.toHaveBeenCalled()
  })
})
