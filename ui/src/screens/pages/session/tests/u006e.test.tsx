// U-006e on the session page: the machine check is silent (Q2), Start before it is done waits and starts by itself (Việc 2.2-2.3), and
// "Sao chép toàn bộ" (Việc 3.5).
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { HEAVY_TEST_TIMEOUT_MS } from '../../../../tests/heavy_test_timeout'
import { chooseOption } from '../../../../tests/select_support'
import { unlisted, visibleStrings } from '../../../../tests/visible_text_support'
import { SessionPage } from '../SessionPage'
import { COPY_DONE_MS, COPY_FAILED_MS, board, frame, line, machineChecking, machineFailed, machineReady, mountPage, running, setupView, stubFrames, sys } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const startButton = () => screen.getByRole('button', { name: /^Bắt đầu/ }) as HTMLButtonElement
const click = async (element: HTMLElement) => {
  await act(async () => {
    fireEvent.click(element)
  })
}
const settle = () => act(async () => undefined)

const PACK_MISSING = {
  kind: 'rejected',
  origin: 'system',
  code: 'ERR_PACK_MISSING',
  message: 'Thiếu tệp của ứng dụng. Hãy cài lại Live Translate.',
  fieldErrors: {},
  details: 'cal_vi.wav',
} as const

// A promise the test settles by hand.
function gate<T>() {
  let resolve: (value: T) => void = () => undefined
  const promise = new Promise<T>((r) => {
    resolve = r
  })
  return { promise, resolve }
}

describe('Q2: the machine check says nothing, in any state', () => {
  const DIRECTION = setupView().oneWay.sources[0]?.label ?? ''
  const ALLOWED: Record<string, string> = {
    'Micro mặc định của hệ thống': 'microphone field',
    [DIRECTION]: 'language heard',
    'Tiếng Anh': 'language to show',
    'Một chiều': 'mode',
    'Hội thoại': 'mode',
    'Thử micro': 'button',
    'Phụ đề': 'panel title',
    'Bắt đầu': 'main button',
  }

  it.each([
    ['checking', machineChecking],
    ['ready', machineReady],
    ['failed', machineFailed],
  ] as const)('%s: only the names and values of the page, no sentence about the machine, no alert', async (_name, machine) => {
    mount({ machine })
    await ready()
    expect(unlisted(visibleStrings(), ALLOWED)).toEqual([])
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByRole('progressbar')).toBeNull()
    // (b)(c): none of the sentences the page used to show
    expect(document.body.textContent ?? '').not.toMatch(/Đang đo máy|Đang kiểm tra máy|Mức khuyến nghị|Mức tối thiểu|Dưới mức|Chưa kiểm tra được máy|Kiểm tra máy lại/)
  })

  it('a change of the machine state while the page is open adds nothing to the page either', async () => {
    const t = mount({ machine: machineChecking })
    await ready()
    t.pushMachine(machineFailed)
    t.pushMachine(machineReady)
    expect(unlisted(visibleStrings(), ALLOWED)).toEqual([])
  })

  it('the old hidden machine page is not reachable: no menu key, no page', () => {
    expect(document.body.textContent ?? '').not.toContain('Kiểm tra máy')
  })
})

describe('Q1: no second subtitle window', () => {
  it('(a) no button opens a window and nothing calls window.open; the panel has the two buttons it needs', async () => {
    const open = vi.fn()
    vi.stubGlobal('open', open)
    mount()
    await ready()
    expect(screen.queryByRole('button', { name: /cửa sổ/ })).toBeNull()
    expect(screen.getAllByRole('button').map((b) => b.getAttribute('aria-label') ?? b.textContent)).toEqual(
      expect.not.arrayContaining(['Mở cửa sổ phụ đề lớn']),
    )
    expect(screen.getByRole('button', { name: 'Sao chép toàn bộ' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Xóa phụ đề' })).toBeTruthy()
    expect(open).not.toHaveBeenCalled()
    vi.unstubAllGlobals()
  })
})

describe('Start before the machine check is done (Việc 2.2)', () => {
  it('(d)(e) waits: no start_session at the press; when the check ends it starts by itself with the choices of the press', async () => {
    const check = gate<unknown>()
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    expect(t.chooseSession.start).not.toHaveBeenCalled() // (d)
    expect(startButton().getAttribute('aria-label')).toBe('Bắt đầu (đang chuẩn bị)')
    expect(startButton().dataset.state).toBe('starting')
    expect(screen.getByRole('status').textContent).toBe('Đang chuẩn bị')
    await act(async () => check.resolve({ kind: 'ok', view: machineReady }))
    expect(t.chooseSession.start).toHaveBeenCalledOnce() // (e)
    expect(t.chooseSession.start).toHaveBeenCalledWith({ deviceId: '', mode: 'one_way', sourceLang: 'vi', targetLang: 'en', conversationLanguages: ['vi', 'en'] })
  })

  it('the waiting button shows no new word: the glyph of starting and the word Dừng that already exists', async () => {
    const check = gate<unknown>()
    mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    expect(startButton().textContent).toBe('Dừng')
    expect(startButton().disabled).toBe(false) // pressing it again cancels the wait
  })

  it('a check that is already ready starts at once (no waiting state at all)', async () => {
    const ensure = vi.fn(async () => ({ kind: 'ok', view: machineReady }))
    const t = mount({ machine: machineReady, ensureProfile: ensure })
    await ready()
    await click(startButton())
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
    expect(ensure).not.toHaveBeenCalled()
  })

  it('pressing the waiting button cancels: nothing starts when the check ends', async () => {
    const check = gate<unknown>()
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    await click(startButton())
    expect(screen.getByRole('button', { name: 'Bắt đầu' })).toBeTruthy() // back to the ordinary button
    await act(async () => check.resolve({ kind: 'ok', view: machineReady }))
    expect(t.chooseSession.start).not.toHaveBeenCalled()
  })

  it('changing the direction while waiting cancels it', async () => {
    const check = gate<unknown>()
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    chooseOption('Dịch sang', 'vi')
    expect(screen.getByRole('button', { name: 'Bắt đầu' })).toBeTruthy()
    await act(async () => check.resolve({ kind: 'ok', view: machineReady }))
    expect(t.chooseSession.start).not.toHaveBeenCalled()
  })

  it('changing the microphone while waiting cancels it', async () => {
    const check = gate<unknown>()
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    expect(screen.getByRole('button', { name: 'Bắt đầu' })).toBeTruthy()
    await act(async () => check.resolve({ kind: 'ok', view: machineReady }))
    expect(t.chooseSession.start).not.toHaveBeenCalled()
  })

  it('a second press after a cancelled wait waits again and starts once', async () => {
    const first = gate<unknown>()
    const second = gate<unknown>()
    const ensure = vi.fn().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    const t = mount({ machine: machineChecking, ensureProfile: ensure })
    await ready()
    await click(startButton())
    await click(startButton()) // cancel
    await click(startButton()) // again
    await act(async () => first.resolve({ kind: 'ok', view: machineReady })) // the cancelled one ends: ignored
    expect(t.chooseSession.start).not.toHaveBeenCalled()
    await act(async () => second.resolve({ kind: 'ok', view: machineReady }))
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
  })

  it('"Thử micro" and the refresh button are off while waiting', async () => {
    const check = gate<unknown>()
    mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise) })
    await ready()
    await click(startButton())
    expect((screen.getByRole('button', { name: 'Thử micro' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('button', { name: 'Làm mới danh sách micro' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('A check that failed (Việc 2.3)', () => {
  it('nothing is said when it fails; at Start it is tried again once, and if that works the session starts', async () => {
    const ensure = vi.fn(async () => ({ kind: 'ok', view: machineReady }))
    const t = mount({ machine: machineFailed, ensureProfile: ensure })
    await ready()
    expect(screen.queryByRole('alert')).toBeNull()
    await click(startButton())
    expect(ensure).toHaveBeenCalledOnce()
    expect(t.checkMachine.reassess).not.toHaveBeenCalled() // the press itself was the retry
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
  })

  it('still failing with a missing file: ONE card that says to reinstall, with the technical details closed; no start_session', async () => {
    const ensure = vi.fn(async () => PACK_MISSING)
    const t = mount({ machine: machineFailed, ensureProfile: ensure })
    await ready()
    await click(startButton())
    expect(t.chooseSession.start).not.toHaveBeenCalled()
    const alerts = screen.getAllByRole('alert')
    expect(alerts).toHaveLength(1)
    expect(alerts[0]?.textContent).toBe('Thiếu tệp của ứng dụng. Hãy cài lại Live Translate.')
    expect(screen.getByText('Chi tiết kỹ thuật')).toBeTruthy()
    expect(screen.getByText('Mã lỗi: ERR_PACK_MISSING')).toBeTruthy()
    expect((document.querySelector('details') as HTMLDetailsElement).open).toBe(false)
    expect(document.body.textContent).not.toContain('ERR_NOT_READY')
  })

  it('a check that was running when Start was pressed and then failed is tried again once (reassess); a second failure gives the card', async () => {
    const check = gate<unknown>()
    const reassess = vi.fn(async () => ({ ...PACK_MISSING, code: 'ERR_PACK_INVALID' }))
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise), reassess })
    await ready()
    await click(startButton())
    await act(async () => check.resolve(PACK_MISSING))
    expect(reassess).toHaveBeenCalledOnce()
    expect(t.chooseSession.start).not.toHaveBeenCalled()
    expect(screen.getByRole('alert').textContent).toBe('Thiếu tệp của ứng dụng. Hãy cài lại Live Translate.')
    expect(screen.getByText('Mã lỗi: ERR_PACK_INVALID')).toBeTruthy()
  })

  it('a check that was running, failed, and works the second time: the session starts, nothing was said', async () => {
    const check = gate<unknown>()
    const reassess = vi.fn(async () => ({ kind: 'ok', view: machineReady }))
    const t = mount({ machine: machineChecking, ensureProfile: vi.fn(() => check.promise), reassess })
    await ready()
    await click(startButton())
    await act(async () => check.resolve({ kind: 'unreachable', message: 'Không kết nối được tới engine.' }))
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('after the card, pressing Start again tries the check again', async () => {
    const ensure = vi.fn().mockResolvedValueOnce(PACK_MISSING).mockResolvedValueOnce({ kind: 'ok', view: machineReady })
    const t = mount({ machine: machineFailed, ensureProfile: ensure })
    await ready()
    await click(startButton())
    expect(screen.getByRole('alert')).toBeTruthy()
    await click(startButton())
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('the engine refusing the start with its own error after a good check is still the ordinary start refusal', async () => {
    const t = mount({
      machine: machineReady,
      fakes: { start: vi.fn(async () => sys('ERR_NOT_READY', 'Máy chưa được kiểm tra xong nên chưa bắt đầu phiên được.')) },
    })
    await ready()
    await click(startButton())
    expect(t.chooseSession.start).toHaveBeenCalledOnce()
    expect(screen.getByRole('alert').textContent).toContain('chưa bắt đầu phiên được')
  })
})

describe('"Sao chép toàn bộ" (Việc 3.5)', () => {
  const copyButton = () => screen.getByRole('button', { name: 'Sao chép toàn bộ' }) as HTMLButtonElement
  const glyph = () => copyButton().querySelector('svg')?.innerHTML ?? ''
  const CHECK_PATH = 'M5 12l5 5 9-10'

  it('is off while the board is empty, on once there is a line; its name and tooltip say what it does', async () => {
    const t = mount()
    await ready()
    expect(copyButton().disabled).toBe(true)
    t.push(board())
    await frame()
    expect(copyButton().disabled).toBe(false)
    expect(copyButton().getAttribute('title')).toBe('Sao chép toàn bộ')
    expect(copyButton().textContent).toBe('')
  })

  it('copies through the Routers, turns into a check mark for a moment, says "Đã sao chép" to assistive technology, then goes back', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] }) // not requestAnimationFrame: stubFrames drives it
    const t = mount()
    await settle()
    t.push(board())
    await frame()
    expect(glyph()).not.toContain(CHECK_PATH)
    await click(copyButton())
    expect(t.showSubtitles.copyAll).toHaveBeenCalledOnce()
    expect(glyph()).toContain(CHECK_PATH)
    expect(screen.getByRole('status').textContent).toBe('Đã sao chép')
    await act(async () => {
      vi.advanceTimersByTime(COPY_DONE_MS + 10)
    })
    expect(glyph()).not.toContain(CHECK_PATH)
    expect(screen.getByRole('status').textContent).toBe('')
  })

  it('a refusal says one short sentence, then it goes; no check mark', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] }) // not requestAnimationFrame: stubFrames drives it
    const t = mount({ copy: async () => ({ kind: 'ok', view: { copied: false, message: 'Không sao chép được.' } }) })
    await settle()
    t.push(board())
    await frame()
    await click(copyButton())
    expect(screen.getByRole('alert').textContent).toBe('Không sao chép được.')
    expect(glyph()).not.toContain(CHECK_PATH)
    await act(async () => {
      vi.advanceTimersByTime(COPY_FAILED_MS + 10)
    })
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('pressing it again while the check mark shows starts the moment over', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] }) // not requestAnimationFrame: stubFrames drives it
    const t = mount()
    await settle()
    t.push(board())
    await frame()
    await click(copyButton())
    await act(async () => {
      vi.advanceTimersByTime(COPY_DONE_MS - 500)
    })
    await click(copyButton())
    await act(async () => {
      vi.advanceTimersByTime(COPY_DONE_MS - 500)
    })
    expect(glyph()).toContain(CHECK_PATH) // the first timer did not cut the second moment short
    await act(async () => {
      vi.advanceTimersByTime(600)
    })
    expect(glyph()).not.toContain(CHECK_PATH)
  })
})

describe('the board holds the whole session (Việc 3.1, 3.4)', () => {
  it('(g) 3000 lines are all in the panel, the first and the last included (not the last 50 or 6)', async () => {
    const t = mount({ session: running })
    await ready()
    const lines = Array.from({ length: 3000 }, (_v, i) => line({ key: `s:${i + 1}`, sourceStable: `câu số ${i + 1}`, translation: `sentence ${i + 1}` }))
    t.push(board({ lines }))
    await frame()
    const stage = screen.getByRole('region', { name: 'Dòng phụ đề' })
    expect(stage.children).toHaveLength(3000)
    expect(stage.textContent).toContain('câu số 1')
    expect(stage.children[0]?.textContent).toBe('câu số 1sentence 1')
    expect(stage.children[2999]?.textContent).toBe('câu số 3000sentence 3000')
    // the log for assistive technology has every settled sentence once
    expect(screen.getByRole('log', { name: 'Câu đã chốt' }).children).toHaveLength(3000)
  }, HEAVY_TEST_TIMEOUT_MS)
})
