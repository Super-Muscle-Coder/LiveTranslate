import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ConnectionView } from '../../../../logic/workflows/connect_engine/routers'
import type { SettingsView } from '../../../../logic/workflows/manage_settings_ui/routers'
import type { OpenWindowView, SubtitleBoardView, SubtitleLineView, ViewResult } from '../../../../logic/workflows/show_subtitles/routers'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { SubtitlesOnlyPage } from '../../subtitles_only/SubtitlesOnlyPage'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { SubtitleViewPage } from '../SubtitleViewPage'

const SESSION = 's20261025T090000-a1b2'

// A manual animation-frame clock: nothing runs until the test says a frame has passed.
let queue: Map<number, FrameRequestCallback>
let nextId: number
function stubFrames() {
  queue = new Map()
  nextId = 0
  vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
    nextId += 1
    queue.set(nextId, cb)
    return nextId
  })
  vi.stubGlobal('cancelAnimationFrame', (id: number) => queue.delete(id))
}
const frame = () =>
  act(() => {
    const due = [...queue.values()]
    queue.clear()
    for (const cb of due) cb(0)
  })

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const line = (over: Partial<SubtitleLineView> = {}): SubtitleLineView => ({
  key: `${SESSION}:1`,
  sourceStable: 'Xin chào.',
  sourceTentative: '',
  sourceFinal: true,
  translation: 'Hello.',
  sourceLang: 'vi',
  translationLang: 'en',
  ...over,
})

const board = (over: Partial<SubtitleBoardView> = {}): SubtitleBoardView => ({
  lines: [line()],
  phase: 'running',
  phaseText: 'Đang nghe',
  noticeText: null,
  noticeSeverity: null,
  noticeGuide: null,
  paintTarget: { seq: 5, sessionId: SESSION },
  ...over,
})

const settings = (over: Partial<SettingsView> = {}): SettingsView => ({
  uiLanguage: 'vi',
  fontScale: 1,
  fontScaleText: '100%',
  theme: 'system',
  showSourceLine: true,
  measurementMode: false,
  glossaryEnabled: true,
  canSmaller: true,
  canLarger: true,
  selection: { sourceLang: 'vi', targetLang: 'en', deviceName: null, hostApi: null, measurementMode: false },
  ...over,
})

const connection = (over: Partial<ConnectionView> = {}): ConnectionView => ({
  phase: 'open',
  severity: 'ok',
  phaseLabel: 'Đã kết nối',
  statusMessage: null,
  clientIdText: 'x',
  framesReceivedText: '0',
  lastSeqText: '—',
  clockOffsetText: '—',
  roundTripText: '—',
  sessionText: '—',
  violationsText: '0',
  canConnect: false,
  canDisconnect: true,
  ...over,
})

type Opts = {
  settings?: () => Promise<ViewResult<SettingsView>>
  open?: () => ViewResult<OpenWindowView>
  connection?: ConnectionView
  page?: 'view' | 'only'
  recordsText?: boolean
}

function mount(opts: Opts = {}) {
  let push: (b: SubtitleBoardView) => void = () => undefined
  const unsubscribe = vi.fn()
  const showSubtitles = {
    subscribe: vi.fn((l: (b: SubtitleBoardView) => void) => {
      push = l
      return unsubscribe
    }),
    acknowledgeRendered: vi.fn(() => ({ kind: 'ok', view: { sent: true } })),
    openSubtitlesOnlyWindow: vi.fn(opts.open ?? (() => ({ kind: 'ok' as const, view: { opened: true, message: null } }))),
    clear: vi.fn(() => ({ kind: 'ok' as const, view: board({ lines: [] }) })),
  }
  const load = vi.fn(opts.settings ?? (async () => ({ kind: 'ok' as const, view: settings() })))
  let pushSettings: (v: SettingsView) => void = () => undefined
  let pushSession: (recordsText: boolean) => void = () => undefined
  const readSession = vi.fn(async () => ({ kind: 'ok' as const, view: { running: false, recordsText: false } }))
  const routers = {
    showSubtitles,
    manageSettings: {
      load,
      subscribe: vi.fn((l: (v: SettingsView) => void) => {
        pushSettings = l
        return () => undefined
      }),
    },
    chooseSession: {
      readSession: readSession,
      subscribeSession: vi.fn((l: (v: { recordsText: boolean }) => void) => {
        pushSession = (recordsText) => l({ recordsText })
        l({ recordsText: opts.recordsText ?? false })
        return () => undefined
      }),
    },
    connectEngine: { subscribeState: vi.fn((l: (c: ConnectionView) => void) => (l(opts.connection ?? connection()), () => undefined)) },
    nativeDialogs: fakeNativeDialogs().routers,
  } as unknown as LogicRouters
  const Page = opts.page === 'only' ? SubtitlesOnlyPage : SubtitleViewPage
  const utils = render(
    <LogicContext.Provider value={routers}>
      <Page />
    </LogicContext.Provider>,
  )
  return {
    showSubtitles,
    readSession,
    load,
    unsubscribe,
    push: (b: SubtitleBoardView) => act(() => push(b)),
    pushSettings: (v: SettingsView) => act(() => pushSettings(v)),
    pushSession: (recordsText: boolean) => act(() => pushSession(recordsText)),
    ...utils,
  }
}

// Applying a board takes one animation frame; acknowledging it takes two more after the commit.
const paint = async () => {
  await frame()
  await frame()
  await frame()
}

describe('what is painted', () => {
  it('shows the final source line and its translation, and nothing before the first board', async () => {
    const t = mount()
    expect(screen.queryByText('Xin chào.')).toBeNull()
    expect(screen.getByText(/Chưa có phụ đề/)).toBeTruthy()
    t.push(board())
    await frame()
    expect(screen.getByText('Xin chào.')).toBeTruthy()
    expect(screen.getByText('Hello.')).toBeTruthy()
    expect(screen.queryByText(/Chưa có phụ đề/)).toBeNull()
  })

  it('the tentative part of a line is a separate element from the stable part', async () => {
    const t = mount()
    t.push(board({ lines: [line({ sourceStable: 'xin chào', sourceTentative: ' các', sourceFinal: false, translation: null })] }))
    await frame()
    const stable = screen.getByText('xin chào')
    const tentative = screen.getByText('các')
    expect(stable).not.toBe(tentative)
    expect(stable.parentElement).toBe(tentative.parentElement)
  })

  it('only settled lines are exposed to screen readers: the tentative one is aria-hidden', async () => {
    const t = mount()
    t.push(
      board({
        lines: [
          line({ key: 'a', sourceStable: 'đã chốt', translation: null }),
          line({ key: 'b', sourceStable: 'đang nói', sourceFinal: false, translation: null }),
        ],
      }),
    )
    await frame()
    expect(screen.getByText('đã chốt').closest('[aria-hidden]')).toBeNull()
    expect(screen.getByText('đang nói').closest('[aria-hidden="true"]')).not.toBeNull()
    expect(screen.getByRole('region', { name: 'Phụ đề' }).getAttribute('aria-live')).toBe('polite')
  })

  it('show_source_line = false hides the source once there is a translation, but never leaves a line empty', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok', view: settings({ showSourceLine: false }) }) })
    await act(async () => undefined)
    t.push(
      board({
        lines: [line({ key: 'a', sourceStable: 'có bản dịch', translation: 'translated' }), line({ key: 'b', sourceStable: 'chưa dịch', translation: null })],
      }),
    )
    await frame()
    expect(screen.queryByText('có bản dịch')).toBeNull()
    expect(screen.getByText('translated')).toBeTruthy()
    expect(screen.getByText('chưa dịch')).toBeTruthy()
  })

  it('font scale and theme come from the settings: a dark scope and --subtitle-scale', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok', view: settings({ theme: 'dark', fontScale: 2 }) }) })
    await act(async () => undefined)
    t.push(board())
    await frame()
    const region = screen.getByRole('region', { name: 'Phụ đề' })
    expect(region.style.getPropertyValue('--subtitle-scale')).toBe('2')
    expect(region.closest('[data-theme]')?.getAttribute('data-theme')).toBe('dark')
  })

  it('the phase and the latest notice are shown; a problem notice is an alert', async () => {
    const t = mount()
    t.push(board({ phase: 'ended', phaseText: 'Phiên đã dừng', noticeText: 'Nhận dạng giọng nói bị lỗi nên phiên đã dừng.', noticeSeverity: 'problem' }))
    await frame()
    expect(screen.getByText('Phiên đã dừng')).toBeTruthy()
    expect(screen.getByRole('alert').textContent).toBe('Nhận dạng giọng nói bị lỗi nên phiên đã dừng.')
  })

  it('an info notice is polite status text, not an alert', async () => {
    const t = mount()
    t.push(board({ noticeText: 'Đang nghe. Hãy bắt đầu nói.', noticeSeverity: 'info' }))
    await frame()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByText('Đang nghe. Hãy bắt đầu nói.')).toBeTruthy()
  })
})

describe('painting and acknowledging (plan Q1)', () => {
  it('boards that arrive in the same animation frame are merged: only the newest is painted', async () => {
    const t = mount()
    t.push(board({ lines: [line({ sourceStable: 'bản cũ', translation: null })], paintTarget: { seq: 1, sessionId: SESSION } }))
    t.push(board({ lines: [line({ sourceStable: 'bản mới', translation: null })], paintTarget: { seq: 2, sessionId: SESSION } }))
    await frame()
    expect(screen.queryByText('bản cũ')).toBeNull()
    expect(screen.getByText('bản mới')).toBeTruthy()
  })

  it('NOTHING is acknowledged before the browser has painted: not on receipt, not on commit, only two frames later', async () => {
    const t = mount()
    t.push(board())
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled() // received
    await frame() // committed (React rendered it)
    expect(screen.getByText('Xin chào.')).toBeTruthy()
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    await frame() // first animation frame after the commit
    expect(t.showSubtitles.acknowledgeRendered).not.toHaveBeenCalled()
    await frame() // second one: the frame is on screen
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
    t.push(board({ paintTarget: { seq: 5, sessionId: SESSION }, lines: [] })) // e.g. after clear(): nothing new to report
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
    expect(t.unsubscribe).toHaveBeenCalledOnce()
  })
})

describe('settings result kinds', () => {
  it('rejected (system): the sentence is shown and the subtitles use the fallback look', async () => {
    const t = mount({ settings: async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_INTERNAL', message: 'Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.', fieldErrors: {} }) })
    t.push(board())
    await frame()
    expect((await screen.findByRole('alert')).textContent).toBe('Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt.')
    expect(screen.getByText('Xin chào.')).toBeTruthy()
    expect(screen.getByRole('region', { name: 'Phụ đề' }).style.getPropertyValue('--subtitle-scale')).toBe('1')
  })

  it('unreachable: the sentence and a retry that reads the settings again', async () => {
    const load = vi
      .fn()
      .mockResolvedValueOnce({ kind: 'unreachable', message: 'Không kết nối được tới engine.' })
      .mockResolvedValue({ kind: 'ok', view: settings({ fontScale: 3 }) })
    const t = mount({ settings: load })
    await screen.findByText('Không kết nối được tới engine.')
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Đọc cài đặt lại' }))
    })
    expect(load).toHaveBeenCalledTimes(2)
    t.push(board())
    await frame()
    expect(screen.getByRole('region', { name: 'Phụ đề' }).style.getPropertyValue('--subtitle-scale')).toBe('3')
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
})

describe('the buttons of the subtitle page', () => {
  it('"Mở cửa sổ chỉ phụ đề" asks Routers; an opened window says nothing', async () => {
    const t = mount()
    fireEvent.click(screen.getByRole('button', { name: 'Mở cửa sổ chỉ phụ đề' }))
    expect(t.showSubtitles.openSubtitlesOnlyWindow).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('a window the browser blocked: the sentence that tells what to do, and a button to try again', async () => {
    const open = vi.fn(() => ({ kind: 'ok' as const, view: { opened: false, message: 'Trình duyệt đã chặn cửa sổ mới.' } }))
    mount({ open })
    fireEvent.click(screen.getByRole('button', { name: 'Mở cửa sổ chỉ phụ đề' }))
    expect((await screen.findByRole('alert')).textContent).toBe('Trình duyệt đã chặn cửa sổ mới.')
    fireEvent.click(screen.getByRole('button', { name: 'Mở cửa sổ chỉ phụ đề' }))
    expect(open).toHaveBeenCalledTimes(2)
  })

  it.each([
    ['rejected', { kind: 'rejected', origin: 'system', code: 'X', message: 'Không mở được.', fieldErrors: {} }, 'Không mở được.'],
    ['unreachable', { kind: 'unreachable', message: 'Không kết nối được tới engine.' }, 'Không kết nối được tới engine.'],
    ['contract_violation', { kind: 'contract_violation', message: 'Engine trả về dữ liệu không đúng hợp đồng.' }, 'Engine trả về dữ liệu không đúng hợp đồng.'],
  ] as const)('a %s result is shown as an alert', async (_n, result, text) => {
    mount({ open: () => result as unknown as ViewResult<OpenWindowView> })
    fireEvent.click(screen.getByRole('button', { name: 'Mở cửa sổ chỉ phụ đề' }))
    expect((await screen.findByRole('alert')).textContent).toContain(text)
  })

  it('"Xóa phụ đề" is disabled while there are no lines and calls clear otherwise', async () => {
    const t = mount()
    const clear = () => screen.getByRole('button', { name: 'Xóa phụ đề' }) as HTMLButtonElement
    expect(clear().disabled).toBe(true)
    t.push(board())
    await frame()
    expect(clear().disabled).toBe(false)
    fireEvent.click(clear())
    expect(t.showSubtitles.clear).toHaveBeenCalledOnce()
  })
})

describe('connection', () => {
  it('a connection that is not open is announced above the subtitles', async () => {
    mount({ connection: connection({ phase: 'reconnecting', severity: 'working', phaseLabel: 'Đang nối lại', statusMessage: null }) })
    expect((await screen.findByRole('alert')).textContent).toContain('Đang nối lại')
  })

  it('an open connection shows no warning', async () => {
    mount()
    await act(async () => undefined)
    expect(screen.queryByRole('alert')).toBeNull()
  })
})

describe('the subtitles-only window', () => {
  it('shows the subtitles and the status, and none of the controls', async () => {
    const t = mount({ page: 'only' })
    t.push(board({ noticeText: 'Mất micro, đang chờ kết nối lại.', noticeSeverity: 'warning' }))
    await frame()
    expect(screen.getByText('Xin chào.')).toBeTruthy()
    expect(screen.getByText('Mất micro, đang chờ kết nối lại.')).toBeTruthy()
    expect(screen.queryByRole('button')).toBeNull()
    expect(screen.queryByRole('heading')).toBeNull()
  })

  it('acknowledges what it painted, like the main window (its own client_id is the engine side of this)', async () => {
    const t = mount({ page: 'only' })
    t.push(board({ paintTarget: { seq: 12, sessionId: SESSION } }))
    await paint()
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledWith({ seq: 12, sessionId: SESSION })
  })

  it('takes the theme from the settings for the whole window', async () => {
    const t = mount({ page: 'only', settings: async () => ({ kind: 'ok', view: settings({ theme: 'light' }) }) })
    await act(async () => undefined)
    t.push(board())
    await frame()
    expect(document.querySelector('[data-theme="light"]')).not.toBeNull()
  })

  it('a connection that is not open is announced here too (this window has no header)', async () => {
    mount({ page: 'only', connection: connection({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', statusMessage: 'Kết nối này đã bị thay thế.' }) })
    expect((await screen.findByRole('alert')).textContent).toContain('Kết nối này đã bị thay thế.')
  })
})

describe('U-003: settings changes, the measurement label and the duplicate acknowledgement guard', () => {
  it('a setting confirmed elsewhere (the settings page, same tab) is applied at once without reading again', async () => {
    const t = mount()
    await act(async () => undefined)
    t.push(board())
    await frame()
    const region = () => screen.getByRole('region', { name: 'Phụ đề' })
    expect(region().style.getPropertyValue('--subtitle-scale')).toBe('1')
    t.pushSettings(settings({ theme: 'dark', fontScale: 1.33, showSourceLine: false }))
    expect(region().style.getPropertyValue('--subtitle-scale')).toBe('1.33')
    expect(region().closest('[data-theme]')?.getAttribute('data-theme')).toBe('dark')
    expect(screen.queryByText('Xin chào.')).toBeNull() // source line hidden now that a translation exists
    expect(t.load).toHaveBeenCalledTimes(1)
  })

  it('a running session that writes text to the log is labelled in the status bar; the label follows the session', async () => {
    const t = mount({ recordsText: true })
    expect(screen.getByText('Đang ghi chữ để đo')).toBeTruthy()
    t.pushSession(false)
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
    t.pushSession(true)
    expect(screen.getByText('Đang ghi chữ để đo')).toBeTruthy()
  })

  it('no label for a session that does not write text', async () => {
    mount()
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })

  // D3 (audit U-002): the guard inside the animation frame. Two boards with the same paint target arrive before the first
  // one is acknowledged; the same seq must not be reported twice.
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

describe('plan U-004 H6: the label comes from the session the engine reports, in both windows', () => {
  it('a page opened on an open connection reads the running session once', async () => {
    const t = mount({})
    await act(async () => undefined)
    expect(t.readSession).toHaveBeenCalledTimes(1)
  })

  it('no read while the connection is not open', async () => {
    const t = mount({ connection: connection({ phase: 'reconnecting', phaseLabel: 'Đang nối lại' }) })
    await act(async () => undefined)
    expect(t.readSession).not.toHaveBeenCalled()
  })

  it('the subtitles-only window shows the label too, and the main page shows it when the session says so', async () => {
    const only = mount({ page: 'only', recordsText: true })
    expect(await screen.findByText('Đang ghi chữ để đo')).toBeTruthy()
    only.unmount()
    const main = mount({ recordsText: true })
    expect(await screen.findByText('Đang ghi chữ để đo')).toBeTruthy()
    main.unmount()
    mount({ page: 'only', recordsText: false })
    expect(screen.queryByText('Đang ghi chữ để đo')).toBeNull()
  })
})

describe('plan U-004 L1: mic_silent comes with the Windows permission guide, in both windows', () => {
  const guide = {
    title: 'Cho phép ứng dụng máy tính dùng micro',
    steps: ['Mở Cài đặt của Windows.'],
    linkLabel: 'Mở trang Micro trong Cài đặt Windows',
    linkHref: 'ms-settings:privacy-microphone',
    note: 'Quyền micro của trình duyệt không liên quan.',
  }
  const silent = board({ noticeText: 'Micro đang im lặng.', noticeSeverity: 'warning', noticeGuide: guide })

  it.each([['main'], ['only']] as const)('%s window: the guide is under the notice', async (which) => {
    const t = mount(which === 'only' ? { page: 'only' } : {})
    t.push(silent)
    await frame()
    expect(screen.getByText(guide.title)).toBeTruthy()
    expect((screen.getByRole('link', { name: guide.linkLabel }) as HTMLAnchorElement).getAttribute('href')).toBe('ms-settings:privacy-microphone')
  })

  it('a notice without a guide shows none', async () => {
    const t = mount()
    t.push(board({ noticeText: 'Mất micro, đang chờ kết nối lại.', noticeSeverity: 'warning' }))
    await frame()
    expect(screen.getByText('Mất micro, đang chờ kết nối lại.')).toBeTruthy()
    expect(screen.queryByRole('link')).toBeNull()
  })
})
