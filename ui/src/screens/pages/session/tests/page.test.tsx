import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { MachineView } from '../../../../logic/workflows/check_machine_ui/routers'
import type { OpenWindowView, ViewResult } from '../../../../logic/workflows/show_subtitles/routers'
import { optionTexts, chooseOption, selectedValue } from '../../../../tests/select_support'
import { SessionPage } from '../SessionPage'
import {
  FOLLOW_MS,
  MIC_BLOCKED_TEXT,
  SESSION,
  board,
  connection,
  frame,
  guide,
  idle,
  line,
  machineReady,
  mountPage,
  paint,
  probeView,
  running,
  setupView,
  settings,
  stubFrames,
  sys,
} from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}
const ready = () => screen.findByLabelText('Chọn micro')
// the lines as drawn; the same settled sentences are also in the log for screen readers (a second copy, hidden)
const stage = () => screen.getByRole('region', { name: 'Dòng phụ đề' })
const drawn = (text: string) => within(stage()).getByText(text)
const notDrawn = (text: string) => expect(within(stage()).queryByText(text)).toBeNull()

describe('opening the page (prepare)', () => {
  it('ok: two cards, the saved choices selected, Start enabled and no Stop button', async () => {
    mount()
    await ready()
    expect(optionTexts('Chọn micro')).toEqual(['Micro mặc định của hệ thống', 'USB Mic (WASAPI)'])
    expect(selectedValue('Chọn chiều dịch')).toBe('vi>en')
    expect(button('Bắt đầu').disabled).toBe(false)
    expect(screen.queryByRole('button', { name: 'Dừng' })).toBeNull()
    expect(screen.getByRole('heading', { level: 1, name: 'Mở phiên' })).toBeTruthy()
  })

  it('the controls are named (no card titles) and the page has no big visible title', async () => {
    mount()
    await ready()
    expect(screen.getByLabelText('Chọn chiều dịch')).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Micro' })).toBeNull() // U-006c: no card around the controls, no card title
    expect(screen.queryByRole('heading', { name: 'Chiều dịch' })).toBeNull()
    expect(screen.getByRole('heading', { level: 1 }).className).toBe('lt-visually-hidden')
  })

  it('rejected (system): the message is shown, no cards', async () => {
    mount({ fakes: { prepare: vi.fn(async () => sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.')) } })
    expect((await screen.findByRole('alert')).textContent).toBe('Engine báo lỗi nội bộ.')
    expect(screen.queryByLabelText('Chọn micro')).toBeNull()
  })

  it('unreachable: the message and a retry that calls prepare again, without typing anything', async () => {
    const prepare = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: setupView() })
    mount({ fakes: { prepare } })
    expect((await screen.findByRole('alert')).textContent).toContain('Không kết nối được tới engine.')
    await click('Thử lại')
    expect(prepare).toHaveBeenCalledTimes(2)
    expect(await ready()).toBeTruthy()
  })

  it('contract_violation: the message, no cards, and nothing that looks like success', async () => {
    mount({ fakes: { prepare: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) } })
    expect((await screen.findByRole('alert')).textContent).toBe('Engine trả về dữ liệu không đúng hợp đồng.')
    expect(screen.queryByLabelText('Chọn micro')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Bắt đầu' })).toBeNull()
  })

  it('shows a waiting note while it reads', () => {
    mount({ fakes: { prepare: vi.fn(() => new Promise(() => undefined)) } })
    expect(screen.getByText('Đang đọc danh sách micro và gói ngôn ngữ…').closest('[role="status"]')?.getAttribute('aria-busy')).toBe('true')
  })

  it('no recognition pack: the sentence of the logic tier instead of the direction list, Start disabled, and NO button to the hidden packs page', async () => {
    mount({
      fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: 'Chưa có gói nhận dạng giọng nói.' }) })) },
    })
    expect((await screen.findByRole('alert')).textContent).toBe('Chưa có gói nhận dạng giọng nói.')
    expect(screen.queryByLabelText('Chọn chiều dịch')).toBeNull()
    expect(button('Bắt đầu').disabled).toBe(true)
    expect(screen.queryByRole('button', { name: 'Mở trang Gói ngôn ngữ' })).toBeNull()
  })

  it('no recognition pack, packs page ON: the button to it appears and asks the app root to go there', async () => {
    const t = mount({
      packsEnabled: true,
      fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: 'Chưa có gói nhận dạng giọng nói.' }) })) },
    })
    await screen.findByRole('alert')
    await click('Mở trang Gói ngôn ngữ')
    expect(t.goTo).toHaveBeenCalledWith('packs')
  })

  it('a session that is already running: Stop in the place of Start, the running text, both lists locked', async () => {
    mount({ session: running })
    await ready()
    expect(screen.queryByRole('button', { name: 'Bắt đầu' })).toBeNull()
    expect(button('Dừng').disabled).toBe(false)
    expect(screen.getByText('Đang chạy: Tiếng Việt → Tiếng Anh')).toBeTruthy()
    expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByLabelText('Chọn chiều dịch') as HTMLButtonElement).disabled).toBe(true)
  })

  it('follows the session view when the engine ends the session by itself', async () => {
    const t = mount({ session: running })
    await ready()
    t.pushSession(idle)
    expect(button('Bắt đầu').disabled).toBe(false)
    expect(screen.queryByRole('button', { name: 'Dừng' })).toBeNull()
    expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(false)
  })
})

describe('probe the micro', () => {
  const fillMeter = () => document.querySelector('[data-mode="fill"]')
  const litBars = () => fillMeter()?.querySelectorAll('[class*="barLit"]').length ?? 0

  it('ok: the bars fill to the measured level and stay, the check mark is shown, the sentence is only for assistive technology, no alert', async () => {
    const t = mount()
    await ready()
    await click('Thử micro')
    expect(t.chooseSession.probe).toHaveBeenCalledWith({ deviceId: '' })
    await waitFor(() => expect(fillMeter()).not.toBeNull())
    expect(litBars()).toBe(Math.round(0.66 * 16))
    const sentence = screen.getByText('Micro thu được tiếng bình thường.')
    expect(sentence.className).toBe('lt-visually-hidden') // said, not drawn (S2)
    expect(sentence.getAttribute('role')).toBe('status')
    expect(screen.queryByRole('alert')).toBeNull()
    expect(document.querySelector('[data-mode="fill"] svg')).not.toBeNull() // the check mark
  })

  it.each([
    ['too_quiet', 'warning', 'Tiếng thu được quá nhỏ.'],
    ['digital_silence', 'problem', 'Micro không thu được chút tiếng nào.'],
  ] as const)('%s: its advice is shown as an alert (not only by colour)', async (status, severity, text) => {
    mount({ fakes: { probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ status, severity, statusText: text, levelFraction: null, levelText: null }) })) } })
    await ready()
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toBe(text)
    expect(litBars()).toBe(0) // nothing was measured: no lit bar
  })

  it('a suspected low-quality micro from the probe is the ONE light line under the strip (a polite status, not an alert)', async () => {
    mount({ fakes: { probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ qualityNote: 'Micro có vẻ chất lượng thấp.' }) })) } })
    await ready()
    await click('Thử micro')
    expect((await screen.findByText('Micro có vẻ chất lượng thấp.')).closest('[role="status"]')).not.toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('open_failed and a probe refused with ERR_DEVICE_UNAVAILABLE: the ONE microphone card, no code, no technical details (U-006d)', async () => {
    for (const answer of [
      { kind: 'ok', view: probeView({ status: 'open_failed', severity: 'problem', statusText: 'x', levelFraction: null, levelText: null, guide }) },
      sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.'),
    ]) {
      const t = mount({ fakes: { probe: vi.fn(async () => answer) } })
      await ready()
      await click('Thử micro')
      const alert = await screen.findByRole('alert')
      expect(within(alert).getByText('Không mở được micro')).toBeTruthy()
      expect(within(alert).getByText(MIC_BLOCKED_TEXT)).toBeTruthy()
      expect(screen.queryByText('Chi tiết kỹ thuật')).toBeNull()
      expect(litBars()).toBe(0)
      t.unmount()
    }
  })

  it('unreachable: repeats the probe of the same micro on request', async () => {
    const probe = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: probeView() })
    mount({ fakes: { probe } })
    await ready()
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    await click('Thử micro')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử micro lại')
    expect(probe).toHaveBeenNthCalledWith(2, { deviceId: 'WASAPI||USB Mic' })
    await waitFor(() => expect(fillMeter()).not.toBeNull())
  })

  it('contract_violation: the message, no meter', async () => {
    mount({ fakes: { probe: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) } })
    await ready()
    await click('Thử micro')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(fillMeter()).toBeNull()
  })

  it('the old reminder under the button is gone', async () => {
    mount()
    await ready()
    expect(screen.queryByText('Hãy nói bình thường trong lúc thử.')).toBeNull()
  })
})

describe('refresh the micro list', () => {
  it('ok: the new list and selection', async () => {
    const refreshDevices = vi.fn(async () => ({
      kind: 'ok',
      view: { devices: [{ id: '', label: 'Micro mặc định của hệ thống' }, { id: 'MME||New Mic', label: 'New Mic (MME)' }], selectedDeviceId: '' },
    }))
    mount({ fakes: { refreshDevices } })
    await ready()
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    await click('Làm mới danh sách micro')
    expect(refreshDevices).toHaveBeenCalledWith('WASAPI||USB Mic')
    await waitFor(() => expect(optionTexts('Chọn micro')).toContain('New Mic (MME)'))
  })

  it('unreachable: the message and a retry', async () => {
    const refreshDevices = vi.fn(async () => ({ kind: 'unreachable', message: 'Không kết nối được tới engine.' }))
    mount({ fakes: { refreshDevices } })
    await ready()
    await click('Làm mới danh sách micro')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Làm mới lại')
    expect(refreshDevices).toHaveBeenCalledTimes(2)
  })
})

describe('the one main button: Start, Starting, Stop', () => {
  it('ok: sends the draft, stays on the page (no page switch), says nothing about where the subtitles are', async () => {
    const t = mount()
    await ready()
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    chooseOption('Chọn chiều dịch', 'vi>vi')
    await click('Bắt đầu')
    expect(t.chooseSession.start).toHaveBeenCalledWith({ deviceId: 'WASAPI||USB Mic', directionId: 'vi>vi' })
    expect(t.goTo).not.toHaveBeenCalled()
    expect(screen.queryByText(/Phiên đã bắt đầu/)).toBeNull()
    expect(screen.queryByText(/ở trang/)).toBeNull()
  })

  it('while the call runs the button says "Đang khởi động…", is locked, and cannot start twice; then it becomes Stop in the same place', async () => {
    let release: (v: unknown) => void = () => undefined
    const start = vi.fn(() => new Promise((r) => (release = r)))
    const t = mount({ fakes: { start } })
    await ready()
    await click('Bắt đầu')
    const starting = button('Bắt đầu (đang khởi động)')
    expect(starting.dataset.state).toBe('starting')
    expect(starting.disabled).toBe(true)
    expect(starting.getAttribute('aria-busy')).toBe('true')
    fireEvent.click(starting)
    expect(start).toHaveBeenCalledTimes(1)
    expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(true)
    await act(async () => release({ kind: 'ok', view: running }))
    t.pushSession(running)
    expect(button('Dừng').disabled).toBe(false)
    expect(screen.queryByRole('button', { name: /đang khởi động/ })).toBeNull()
  })

  it('the label is tied to the call, not to a timer: a call that takes long keeps it, a call that ends removes it at once', async () => {
    vi.useFakeTimers()
    try {
      let release: (v: unknown) => void = () => undefined
      const start = vi.fn(() => new Promise((r) => (release = r)))
      mount({ fakes: { start } })
      await act(async () => undefined)
      await act(async () => {
        fireEvent.click(button('Bắt đầu'))
      })
      await act(async () => {
        vi.advanceTimersByTime(60_000)
      })
      expect(button('Bắt đầu (đang khởi động)')).toBeTruthy()
      await act(async () => release(sysRejected()))
      expect(button('Bắt đầu').disabled).toBe(false)
    } finally {
      vi.useRealTimers()
    }
  })

  it('Start is disabled when there is no direction to start with', async () => {
    mount({ fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: 'Chưa có gói.' }) })) } })
    await screen.findByRole('alert')
    expect(button('Bắt đầu').disabled).toBe(true)
  })

  it('rejected (input): the sentence is at the field and the draft is kept', async () => {
    const start = vi.fn(async () => ({
      kind: 'rejected',
      origin: 'input',
      code: 'INPUT_FORMAT',
      message: 'Dữ liệu nhập chưa hợp lệ.',
      fieldErrors: { directionId: 'Giá trị không nằm trong danh sách cho phép.' },
    }))
    const t = mount({ fakes: { start } })
    await ready()
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    await click('Bắt đầu')
    expect((await screen.findByText('Giá trị không nằm trong danh sách cho phép.')).id).toBe('directionId-error')
    expect(screen.getByLabelText('Chọn chiều dịch').getAttribute('aria-invalid')).toBe('true')
    expect(selectedValue('Chọn micro')).toBe('WASAPI||USB Mic')
    expect(t.goTo).not.toHaveBeenCalled()
  })

  it('rejected (system): the message, the draft kept, the button is Start again, nothing says the session started', async () => {
    mount({ fakes: { start: vi.fn(async () => sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.')) } })
    await ready()
    await click('Bắt đầu')
    const alert = await screen.findByRole('alert')
    expect(within(alert).getByText(MIC_BLOCKED_TEXT)).toBeTruthy() // the microphone card; no red block, no code (U-006d T4)
    expect(screen.queryByText('Chi tiết kỹ thuật')).toBeNull()
    expect(screen.queryByText(/Phiên đã bắt đầu/)).toBeNull()
    expect(selectedValue('Chọn chiều dịch')).toBe('vi>en')
    expect(button('Bắt đầu').disabled).toBe(false)
    expect(button('Bắt đầu').dataset.state).toBe('error') // the warning triangle, not only the sentence
  })

  it('unreachable: a retry sends the same draft again without typing it again', async () => {
    const start = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: running })
    mount({ fakes: { start } })
    await ready()
    chooseOption('Chọn chiều dịch', 'vi>vi')
    await click('Bắt đầu')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử bắt đầu lại')
    expect(start).toHaveBeenNthCalledWith(2, { deviceId: '', directionId: 'vi>vi' })
  })

  it('contract_violation: the message, never presented as started', async () => {
    mount({ fakes: { start: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) } })
    await ready()
    await click('Bắt đầu')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(screen.queryByText(/Phiên đã bắt đầu/)).toBeNull()
  })
})

const sysRejected = () => sys('ERR_INTERNAL', 'Lỗi.')

describe('stop', () => {
  const stopped = (text = 'Đã dừng phiên.') => vi.fn(async () => ({ kind: 'ok', view: { text } }))

  it('ok: nothing is written about the stop (U-006c S8: no count, no sentence); the state goes back to idle', async () => {
    const t = mount({ fakes: { stop: stopped() }, session: running })
    await ready()
    await click('Dừng')
    expect(t.chooseSession.stop).toHaveBeenCalled()
    expect(screen.queryByText(/đã chốt/)).toBeNull()
    expect(screen.queryByText(/Đã dừng phiên/)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('while stopping the button shows it is busy and cannot be pressed again', async () => {
    let release: (v: unknown) => void = () => undefined
    const stop = vi.fn(() => new Promise((r) => (release = r)))
    mount({ fakes: { stop }, session: running })
    await ready()
    await click('Dừng')
    expect(button('Dừng').disabled).toBe(true)
    expect(button('Dừng').getAttribute('aria-busy')).toBe('true')
    await act(async () => release({ kind: 'ok', view: { text: 'x' } }))
  })

  it('rejected (system): the sentence of the code', async () => {
    mount({ fakes: { stop: vi.fn(async () => sys('ERR_NOT_FOUND', 'Không còn phiên nào đang chạy với mã này.')) }, session: running })
    await ready()
    await click('Dừng')
    expect((await screen.findByRole('alert')).textContent).toBe('Không còn phiên nào đang chạy với mã này.')
  })

  it('unreachable: stop can be repeated', async () => {
    const stop = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: { text: 'Đã dừng phiên.' } })
    mount({ fakes: { stop }, session: running })
    await ready()
    await click('Dừng')
    await screen.findByText('Không kết nối được tới engine.')
    await click('Thử dừng lại')
    expect(stop).toHaveBeenCalledTimes(2)
    await waitFor(() => expect(screen.queryByText('Không kết nối được tới engine.')).toBeNull())
  })

  it('contract_violation: the message and no "stopped" sentence', async () => {
    mount({ fakes: { stop: vi.fn(async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' })) }, session: running })
    await ready()
    await click('Dừng')
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
    expect(screen.queryByText(/Đã dừng phiên/)).toBeNull()
  })
})

describe('machine profile (Q9): shown only when it matters', () => {
  const view = (over: Partial<MachineView>): MachineView => ({ ...machineReady, ...over })

  it('checking: a waiting note with the text the workflow chose', async () => {
    mount({ machine: view({ status: 'checking', severity: 'idle', tierText: null, sourceText: null, adviceTexts: [], progressText: 'Đang đo máy (khoảng 20-60 giây)…' }) })
    expect(await screen.findByText('Đang đo máy (khoảng 20-60 giây)…')).toBeTruthy()
  })

  it('ready and fine: nothing about the machine is shown, not the tier, not the source, not the advice', async () => {
    mount()
    await ready()
    expect(screen.queryByText('Mức khuyến nghị')).toBeNull()
    expect(screen.queryByText('Đã đo trên máy này')).toBeNull()
    expect(screen.queryByText('Cắm sạc để máy chạy nhanh hơn.')).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it.each([['caution'], ['problem']] as const)('%s: ONE warning with the tier and the advice that was prepared', async (severity) => {
    mount({ machine: view({ severity, tierText: 'Dưới mức tối thiểu', adviceTexts: ['Đóng bớt chương trình khác.', 'Cắm sạc.'] }) })
    await ready()
    const alerts = screen.getAllByRole('alert')
    expect(alerts).toHaveLength(1)
    expect(alerts[0]?.textContent).toContain('Dưới mức tối thiểu')
    expect(alerts[0]?.textContent).toContain('Đóng bớt chương trình khác. Cắm sạc.')
  })

  it('failed: the failure sentence in a warning and a retry that asks for the profile again', async () => {
    const ensureProfile = vi.fn(async () => ({ kind: 'ok', view: machineReady }))
    mount({
      machine: view({ status: 'failed', severity: 'problem', tierText: null, sourceText: null, adviceTexts: [], failureText: 'Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy.' }),
      ensureProfile,
    })
    await ready()
    expect(screen.getAllByRole('alert').map((a) => a.textContent)[0]).toContain('Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn nên chưa đo được máy.')
    await click('Kiểm tra máy lại')
    expect(ensureProfile).toHaveBeenCalledOnce()
  })

  it('idle: nothing is shown', async () => {
    mount({ machine: view({ status: 'idle', severity: 'idle', tierText: null, sourceText: null, adviceTexts: [] }) })
    await ready()
    expect(screen.queryByText('Mức khuyến nghị')).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })
})

describe('keyboard and labels', () => {
  it('the lists are comboboxes with a name, the actions are real buttons', async () => {
    mount()
    await ready()
    expect(screen.getByRole('combobox', { name: 'Chọn micro' })).toBeTruthy()
    expect(screen.getByRole('combobox', { name: 'Chọn chiều dịch' })).toBeTruthy()
    for (const name of ['Thử micro', 'Làm mới danh sách micro', 'Bắt đầu', 'Xóa phụ đề', 'Mở cửa sổ phụ đề lớn']) expect(button(name).tagName).toBe('BUTTON')
  })

  it('unmounting unsubscribes from the session, the machine state and the subtitles', async () => {
    const t = mount()
    await ready()
    t.unmount()
    // the set-up hook and the subtitle hook each follow the session
    expect(t.chooseSession.subscribeSession).toHaveBeenCalledTimes(2)
    expect(t.unsubscribeBoard).toHaveBeenCalledOnce()
  })
})

describe('the Windows microphone permission (plan U-004 L1-L3, redesigned in U-006a)', () => {
  const blockedProbe = () =>
    vi.fn(async () => ({
      kind: 'ok',
      view: probeView({ status: 'digital_silence', severity: 'problem', statusText: 'Micro không thu được chút tiếng nào.', levelFraction: null, levelText: null, guide }),
    }))

  it.each([['digital_silence'], ['open_failed']] as const)('%s: one warning - title, sentence, the button, and the steps closed under "Làm thủ công"', async () => {
    mount({ fakes: { probe: blockedProbe() } })
    await ready()
    await click('Thử micro')
    const alert = await screen.findByRole('alert')
    expect(within(alert).getByText('Không mở được micro')).toBeTruthy()
    expect(within(alert).getByText('Micro không thu được chút tiếng nào.')).toBeTruthy()
    const details = alert.querySelector('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    expect(within(details).getByText('Làm thủ công')).toBeTruthy()
    expect(within(within(details).getByRole('list')).getAllByRole('listitem')).toHaveLength(guide.steps.length)
    expect(within(details).queryByText(/trình duyệt/)).toBeNull() // the note about the browser is gone (U-006d)
  })

  it('in a browser the button is the link to the Windows page, without a referrer', async () => {
    mount({ fakes: { probe: blockedProbe() } })
    await ready()
    await click('Thử micro')
    const link = (await screen.findByRole('link', { name: 'Mở cài đặt quyền micro' })) as HTMLAnchorElement
    expect(link.getAttribute('href')).toBe('ms-settings:privacy-microphone')
    expect(link.getAttribute('rel')).toContain('noopener')
  })

  it('in the application window the button asks the bridge to open the Windows page', async () => {
    const t = mount({ fakes: { probe: blockedProbe() }, native: { available: true } })
    await ready()
    await click('Thử micro')
    await screen.findByRole('alert')
    expect(screen.queryByRole('link')).toBeNull()
    await click('Mở cài đặt quyền micro')
    expect(t.native.mocks.openMicrophoneSettings).toHaveBeenCalledOnce()
  })

  it('the bridge fails to open it: our own sentence is shown beside the warning', async () => {
    mount({
      fakes: { probe: blockedProbe() },
      native: { available: true, openMicrophoneSettings: async () => ({ kind: 'unreachable', message: 'Không mở được Cài đặt Windows.' }) },
    })
    await ready()
    await click('Thử micro')
    await screen.findByRole('alert')
    await click('Mở cài đặt quyền micro')
    expect(await screen.findByText('Không mở được Cài đặt Windows.')).toBeTruthy()
  })

  it('a probe that is fine shows no warning and no link', async () => {
    mount()
    await ready()
    await click('Thử micro')
    await waitFor(() => expect(document.querySelector('[data-mode="fill"]')).not.toBeNull())
    expect(screen.queryByRole('link')).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('mic_silent during a session comes with the same warning', async () => {
    const t = mount()
    await ready()
    t.push(board({ noticeText: 'Micro đang im lặng.', noticeSeverity: 'warning', noticeGuide: guide, micTrouble: { text: 'Micro đang im lặng.', guide } }))
    await frame()
    const alert = screen.getAllByRole('alert').find((a) => a.textContent?.includes('Micro đang im lặng.'))
    expect(alert).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Mở cài đặt quyền micro' })).toBeTruthy()
  })

  it('a notice of the session without a guide is a plain notice', async () => {
    const t = mount()
    await ready()
    t.push(board({ noticeText: 'Mất micro, đang chờ kết nối lại.', noticeSeverity: 'warning', micTrouble: { text: 'Mất micro, đang chờ kết nối lại.', guide: null } }))
    await frame()
    expect(screen.getByText('Mất micro, đang chờ kết nối lại.')).toBeTruthy()
    expect(screen.queryByRole('link')).toBeNull()
  })

  it('the page never asks the browser for the microphone', async () => {
    const getUserMedia = vi.fn()
    Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia }, configurable: true })
    mount()
    await ready()
    await click('Thử micro')
    expect(getUserMedia).not.toHaveBeenCalled()
  })
})

describe('the Phụ đề panel: what is painted', () => {
  it('empty: one dim glyph and NO instruction sentence (S2); the region keeps its name; then the final source line and its translation', async () => {
    const t = mount()
    notDrawn('Xin chào.')
    expect(screen.queryByText(/Bấm Bắt đầu/)).toBeNull()
    expect(screen.queryByText(/phụ đề hiện ở đây/)).toBeNull()
    const group = screen.getByRole('group', { name: 'Các dòng phụ đề' })
    const glyph = group.querySelector('svg')
    expect(glyph).not.toBeNull()
    expect(glyph?.closest('[aria-hidden="true"]')).not.toBeNull()
    t.push(board())
    await frame()
    expect(drawn('Xin chào.')).toBeTruthy()
    expect(drawn('Hello.')).toBeTruthy()
    expect(group.querySelector('svg')).toBeNull() // the glyph is gone once there is a line
  })

  it('the old sentence that names the set-up page is gone', async () => {
    mount()
    expect(screen.queryByText(/Chuẩn bị phiên/)).toBeNull()
  })

  it('the tentative part of a line is a separate element from the stable part', async () => {
    const t = mount()
    t.push(board({ lines: [line({ sourceStable: 'xin chào', sourceTentative: ' các', sourceFinal: false, translation: null })] }))
    await frame()
    const stable = drawn('xin chào')
    const tentative = drawn('các')
    expect(stable).not.toBe(tentative)
    expect(stable.parentElement).toBe(tentative.parentElement)
  })

  it('screen readers: the lines are drawn only (aria-hidden); the log exists from the start and holds the SETTLED sentences only (S5)', async () => {
    const t = mount()
    const log = () => screen.getByRole('log', { name: 'Câu đã chốt' })
    expect(log().textContent).toBe('')
    expect(stage().getAttribute('aria-live')).toBeNull() // no second announcement of the same lines
    t.push(
      board({
        lines: [line({ key: 'a', sourceStable: 'đã chốt', translation: null }), line({ key: 'b', sourceStable: 'đang nói', sourceFinal: false, translation: null })],
      }),
    )
    await frame()
    expect(within(log()).getByText('đã chốt')).toBeTruthy()
    expect(within(log()).queryByText('đang nói')).toBeNull() // a tentative text is never read out
    expect(drawn('đang nói').closest('[aria-hidden="true"]')).not.toBeNull()
    expect(drawn('đã chốt').closest('[aria-hidden="true"]')).not.toBeNull()
  })

  it('show_source_line = false hides the source once there is a translation, but never leaves a line empty', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok', view: settings({ showSourceLine: false }) }) })
    await act(async () => undefined)
    t.push(board({ lines: [line({ key: 'a', sourceStable: 'có bản dịch', translation: 'translated' }), line({ key: 'b', sourceStable: 'chưa dịch', translation: null })] }))
    await frame()
    notDrawn('có bản dịch')
    expect(drawn('translated')).toBeTruthy()
    expect(drawn('chưa dịch')).toBeTruthy()
  })

  it('font scale and theme come from the settings: a dark scope and --subtitle-scale on the lines', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok', view: settings({ theme: 'dark', fontScale: 2 }) }) })
    await act(async () => undefined)
    t.push(board())
    await frame()
    expect(stage().style.getPropertyValue('--subtitle-scale')).toBe('2')
    expect(stage().closest('[data-theme]')?.getAttribute('data-theme')).toBe('dark')
  })

  it('a theme that follows the system is a scope of its own, so the application itself stays dark', async () => {
    const t = mount()
    await act(async () => undefined)
    t.push(board())
    await frame()
    expect(stage().closest('[data-theme]')?.getAttribute('data-theme')).toBe('system')
  })

  it('an ended phase is not shown as a warning badge (it is information)', async () => {
    const t = mount()
    t.push(board({ phase: 'ended', phaseText: 'Phiên đã dừng' }))
    await frame()
    notDrawn('▲')
  })
})

describe('painting and acknowledging (plan Q1)', () => {
  it('boards that arrive in the same animation frame are merged: only the newest is painted', async () => {
    const t = mount()
    t.push(board({ lines: [line({ sourceStable: 'bản cũ', translation: null })], paintTarget: { seq: 1, sessionId: SESSION } }))
    t.push(board({ lines: [line({ sourceStable: 'bản mới', translation: null })], paintTarget: { seq: 2, sessionId: SESSION } }))
    await frame()
    notDrawn('bản cũ')
    expect(drawn('bản mới')).toBeTruthy()
  })

  it('NOTHING is acknowledged before the browser has painted: not on receipt, not on commit, only two frames later', async () => {
    const t = mount()
    t.push(board())
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    await frame()
    expect(drawn('Xin chào.')).toBeTruthy()
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    await frame()
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    await frame()
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledTimes(1)
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledWith({ seq: 5, sessionId: SESSION })
  })

  it('merged boards are not acknowledged one by one: the highest seq that was painted is', async () => {
    const t = mount()
    t.push(board({ paintTarget: { seq: 1, sessionId: SESSION } }))
    t.push(board({ paintTarget: { seq: 2, sessionId: SESSION } }))
    t.push(board({ paintTarget: { seq: 3, sessionId: SESSION } }))
    await paint()
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledTimes(1)
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledWith({ seq: 3, sessionId: SESSION })
  })

  it('a later board is acknowledged on its own; the same seq is never acknowledged twice', async () => {
    const t = mount()
    t.push(board({ paintTarget: { seq: 5, sessionId: SESSION } }))
    await paint()
    t.push(board({ paintTarget: { seq: 5, sessionId: SESSION }, lines: [] }))
    await paint()
    t.push(board({ paintTarget: { seq: 9, sessionId: SESSION } }))
    await paint()
    expect(t.showSubtitles.acknowledgeRendered.mock.calls.map((c) => (c as unknown as [{ seq: number }])[0].seq)).toEqual([5, 9])
  })

  it('a board without a paint target (no frame yet) acknowledges nothing', async () => {
    const t = mount()
    t.push(board({ lines: [], paintTarget: null }))
    await paint()
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
  })

  it('leaving the page before the frames pass acknowledges nothing and unsubscribes', async () => {
    const t = mount()
    t.push(board())
    await frame()
    t.unmount()
    await frame()
    await frame()
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    expect(t.unsubscribeBoard).toHaveBeenCalledOnce()
  })

  it('D3: two boards with the same paint target before the first acknowledgement give ONE acknowledgement', async () => {
    const t = mount()
    t.push(board({ paintTarget: { seq: 5, sessionId: SESSION } }))
    await frame()
    t.push(board({ lines: [line({ sourceStable: 'câu khác' })], paintTarget: { seq: 5, sessionId: SESSION } }))
    await frame()
    await frame()
    await frame()
    await frame()
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledTimes(1)
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledWith({ seq: 5, sessionId: SESSION })
  })
})

describe('settings result kinds', () => {
  it('rejected (system): the sentence is shown and the subtitles use the fallback look', async () => {
    const t = mount({ settings: async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_INTERNAL', message: 'Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.', fieldErrors: {} }) })
    t.push(board())
    await frame()
    expect((await screen.findByRole('alert')).textContent).toBe('Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.')
    expect(drawn('Xin chào.')).toBeTruthy()
    expect(screen.getByRole('region', { name: 'Dòng phụ đề' }).style.getPropertyValue('--subtitle-scale')).toBe('1')
  })

  it('unreachable: the sentence and a retry that reads the settings again', async () => {
    const load = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: settings({ fontScale: 3 }) })
    const t = mount({ settings: load })
    await screen.findByText('Không kết nối được tới engine.')
    await act(async () => {
      fireEvent.click(button('Đọc cài đặt lại'))
    })
    expect(load).toHaveBeenCalledTimes(2)
    t.push(board())
    await frame()
    expect(screen.getByRole('region', { name: 'Dòng phụ đề' }).style.getPropertyValue('--subtitle-scale')).toBe('3')
  })

  it('contract_violation: the message, never taken as a valid setting', async () => {
    mount({ settings: async () => ({ kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }) })
    expect((await screen.findByRole('alert')).textContent).toContain('không đúng hợp đồng')
  })

  it('ok: no notice', async () => {
    mount()
    await act(async () => undefined)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('a setting confirmed elsewhere (the settings page, same tab) is applied at once without reading again', async () => {
    const t = mount()
    await act(async () => undefined)
    t.push(board())
    await frame()
    const region = () => screen.getByRole('region', { name: 'Dòng phụ đề' })
    expect(region().style.getPropertyValue('--subtitle-scale')).toBe('1')
    t.pushSettings(settings({ theme: 'dark', fontScale: 1.33, showSourceLine: false }))
    expect(region().style.getPropertyValue('--subtitle-scale')).toBe('1.33')
    expect(region().closest('[data-theme]')?.getAttribute('data-theme')).toBe('dark')
    expect(screen.queryByText('Xin chào.')).toBeNull()
    expect(t.load).toHaveBeenCalledTimes(1)
  })
})

describe('the buttons of the Phụ đề panel', () => {
  it('"Mở cửa sổ phụ đề lớn" (an icon with a name) asks Routers; an opened window says nothing', async () => {
    const t = mount()
    fireEvent.click(button('Mở cửa sổ phụ đề lớn'))
    expect(t.showSubtitles.openSubtitlesOnlyWindow).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(button('Mở cửa sổ phụ đề lớn').getAttribute('title')).toBe('Mở cửa sổ phụ đề lớn')
  })

  it('a window the browser blocked: the sentence that tells what to do, and a try again', async () => {
    const open = vi.fn(() => ({ kind: 'ok' as const, view: { opened: false, message: 'Trình duyệt đã chặn cửa sổ mới.' } }))
    mount({ open })
    fireEvent.click(button('Mở cửa sổ phụ đề lớn'))
    expect((await screen.findByRole('alert')).textContent).toBe('Trình duyệt đã chặn cửa sổ mới.')
    fireEvent.click(button('Mở cửa sổ phụ đề lớn'))
    expect(open).toHaveBeenCalledTimes(2)
  })

  it.each([
    ['rejected', { kind: 'rejected', origin: 'system', code: 'X', message: 'Không mở được.', fieldErrors: {} }, 'Không mở được.'],
    ['unreachable', { kind: 'unreachable', message: 'Không kết nối được tới engine.' }, 'Không kết nối được tới engine.'],
    ['contract_violation', { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }, 'Engine trả về dữ liệu không đúng hợp đồng.'],
  ] as const)('a %s result is shown as an alert', async (_n, result, text) => {
    mount({ open: () => result as unknown as ViewResult<OpenWindowView> })
    fireEvent.click(button('Mở cửa sổ phụ đề lớn'))
    expect((await screen.findByRole('alert')).textContent).toContain(text)
  })

  it('"Xóa phụ đề" is disabled while there are no lines and calls clear otherwise', async () => {
    const t = mount()
    expect(button('Xóa phụ đề').disabled).toBe(true)
    t.push(board())
    await frame()
    expect(button('Xóa phụ đề').disabled).toBe(false)
    fireEvent.click(button('Xóa phụ đề'))
    expect(t.showSubtitles.clear).toHaveBeenCalledOnce()
  })
})

describe('connection', () => {
  // U-006b R5: a lost connection is said by the dialog over the whole window (the app root), not by this page.
  it('a connection that is not open adds no warning to the page (the dialog of the app root says it)', async () => {
    mount({ connection: connection({ phase: 'reconnecting', severity: 'working', phaseLabel: 'Đang nối lại', statusMessage: null }) })
    await act(async () => undefined)
    expect(screen.queryByRole('alert')).toBeNull()
    expect(document.body.textContent).not.toContain('Đang nối lại')
  })

  it('an open connection shows no warning', async () => {
    mount()
    await act(async () => undefined)
    expect(screen.queryByRole('alert')).toBeNull()
  })
})

describe('the measurement label and the session the engine reports', () => {
  it('a running session that writes text to the log is labelled in the panel header; the label follows the session', async () => {
    const t = mount({ session: { ...idle, recordsText: true } })
    expect(screen.getByText('Đang ghi chữ để đo')).toBeTruthy()
    t.pushSession(idle)
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
    t.pushSession({ ...idle, recordsText: true })
    expect(screen.getByText('Đang ghi chữ để đo')).toBeTruthy()
  })

  // U-006b A5: a session that another window started (this page did not press Start) is labelled the same way
  it('a session started by another window that writes text is labelled; when it stops the label goes (an always-hidden and an always-shown label both fail)', async () => {
    const t = mount({ session: { running: true, recordsText: true, runningText: 'Đang chạy: Tiếng Việt → Tiếng Anh', canStart: false, canStop: true } })
    expect(screen.getByText('Đang ghi chữ để đo')).toBeTruthy()
    t.pushSession({ ...idle, running: false, recordsText: false })
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('a session started by another window that does NOT write text has no label', async () => {
    mount({ session: { running: true, recordsText: false, runningText: 'Đang chạy: Tiếng Việt → Tiếng Anh', canStart: false, canStop: true } })
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('no label for a session that does not write text', async () => {
    mount()
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  it('a page opened on an open connection reads the running session once; not while the connection is down', async () => {
    const open = mount()
    await act(async () => undefined)
    expect(open.chooseSession.readSession).toHaveBeenCalledTimes(1)
    open.unmount()
    const down = mount({ connection: connection({ phase: 'reconnecting', phaseLabel: 'Đang nối lại' }) })
    await act(async () => undefined)
    expect(down.chooseSession.readSession).not.toHaveBeenCalled()
  })
})

describe('the panel follows the newest line (FollowScroll through the page)', () => {
  it('the scrolling region is named and reachable by keyboard; the long wait is the layer configuration', async () => {
    mount()
    const region = screen.getByRole('group', { name: 'Các dòng phụ đề' })
    expect(region.getAttribute('tabindex')).toBe('0')
    expect(FOLLOW_MS).toBe(10_000)
  })
})
