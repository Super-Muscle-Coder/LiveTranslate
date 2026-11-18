// U-014: the settings block of a running session collapses into one strip; it opens again when the session ends, for any reason.
// Whether it is collapsed comes from the session state of the engine (the session view), never from a variable of the page.
import { act, cleanup, fireEvent, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ListenOptionView, SessionView } from '../../../../logic/workflows/choose_session/routers'
import { SessionPage } from '../SessionPage'
import { pairSummary } from '../language_summary'
import { board, frame, idle, mountPage, openSettings, running, setupView, stubFrames, sys } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const strip = () => screen.queryByRole('group', { name: 'Phiên đang chạy' })
const startButton = () => screen.queryByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement | null
const stopButton = () => screen.getByRole('button', { name: 'Dừng' }) as HTMLButtonElement
const arrow = () => screen.getByRole('button', { name: /cấu hình phiên/ })
const press = async (el: HTMLElement) => {
  await act(async () => {
    fireEvent.click(el)
  })
}

const options = (): ListenOptionView[] => [
  { laneId: 1, language: 'vi', label: 'Tiếng Việt', ready: true, listening: true },
  { laneId: 2, language: 'en', label: 'Tiếng Anh', ready: true, listening: false },
]
const oneWayRunning: SessionView = { ...running, sessionLanguages: ['vi', 'en'] }
const conversationRunning: SessionView = { ...running, runningText: 'Đang chạy: hội thoại', listenOptions: options(), listeningText: 'Đang nghe: Tiếng Việt.', sessionLanguages: ['vi', 'en'] }

describe('collapse after Start', () => {
  it('a Start that succeeds collapses the block; the focus goes to Stop', async () => {
    const t = mount()
    await ready()
    expect(strip()).toBeNull()
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(strip()).not.toBeNull()
    expect(startButton()).toBeNull()
    expect(document.activeElement).toBe(stopButton())
  })

  it('a Start that is refused leaves the block open', async () => {
    mount({ fakes: { start: vi.fn(async () => sys('ERR_MIC_BUSY', 'Micro đang bận.')) } })
    await ready()
    await press(startButton() as HTMLButtonElement)
    expect(strip()).toBeNull()
    expect(screen.queryByRole('button', { name: 'Bắt đầu' })).not.toBeNull()
  })
})

describe('open again when the session ends, whatever the reason', () => {
  const reasons: [string, ReturnType<typeof board> | null][] = [
    ['Stop pressed', null],
    ['the microphone is lost', board({ phase: 'ended', lines: [], noticeText: 'Mất micro.', noticeSeverity: 'problem' })],
    ['the audio source ended', board({ phase: 'ended', lines: [], noticeText: 'Phiên đã dừng vì nguồn âm thanh kết thúc.', noticeSeverity: 'warning' })],
    ['an engine error', board({ phase: 'ended', lines: [], noticeText: 'Phiên đã dừng vì có lỗi.', noticeSeverity: 'problem' })],
    ['stopped from another window', null],
  ]
  for (const [reason, ended] of reasons) {
    it(reason, async () => {
      const t = mount({ session: oneWayRunning })
      await ready()
      expect(strip()).not.toBeNull()
      if (reason === 'Stop pressed') await press(stopButton())
      if (ended !== null) t.push(ended)
      t.pushSession(idle)
      await frame()
      expect(strip()).toBeNull()
      expect(startButton()).not.toBeNull()
      expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(false)
      // the reason that is there is told beside the open settings (a plain Stop has none)
      if (ended?.noticeText != null) expect(screen.getByText(ended.noticeText)).toBeTruthy()
    })
  }

  it('a block that the person had opened by hand is not left open after the next Start', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    await openSettings()
    t.pushSession(idle)
    t.pushSession(oneWayRunning)
    expect(screen.queryByLabelText('Chọn micro')).not.toBeNull()
    expect(arrow().getAttribute('aria-expanded')).toBe('false')
  })
})

describe('what the strip holds', () => {
  it('one way: the microphone, the bars, the pair of languages built from the codes, Stop, the arrow; no language buttons', async () => {
    mount({ session: oneWayRunning })
    await ready()
    const bar = strip() as HTMLElement
    expect(within(bar).getByLabelText('Chọn micro')).toBeTruthy()
    expect(within(bar).getByText(pairSummary(['vi', 'en']))).toBeTruthy()
    expect(bar.querySelector('[data-mode="activity"], [data-mode="fill"]')).not.toBeNull()
    expect(within(bar).getByRole('button', { name: 'Dừng' })).toBeTruthy()
    expect(within(bar).getByRole('button', { name: 'Xem cấu hình phiên' })).toBeTruthy()
    expect(within(bar).queryByRole('group', { name: 'Ngôn ngữ đang nghe' })).toBeNull()
    expect(screen.queryByRole('radio', { name: 'Một chiều' })).toBeNull()
  })

  it('conversation: the microphone, the bars, the language buttons, Stop; the pair is not drawn', async () => {
    mount({ session: conversationRunning })
    await ready()
    const bar = strip() as HTMLElement
    const group = within(bar).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    expect(within(group).getAllByRole('button').length).toBe(2)
    expect(within(bar).getByRole('button', { name: 'Dừng' })).toBeTruthy()
    expect(within(bar).queryByText(pairSummary(['vi', 'en']))).toBeNull()
  })

  it('the lane buttons of the strip change the language heard and show the one heard; Space goes round while collapsed', async () => {
    const t = mount({ session: conversationRunning })
    await ready()
    const group = within(strip() as HTMLElement).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    expect(within(group).getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('true')
    await press(within(group).getByRole('button', { name: 'Nghe Tiếng Anh' }))
    expect(t.chooseSession.pressLane).toHaveBeenCalledWith(2)
    t.pushSession({ ...conversationRunning, listenOptions: options().map((o) => ({ ...o, listening: o.laneId === 2 })), listeningText: 'Đang nghe: Tiếng Anh.' })
    expect(within(group).getByRole('button', { name: 'Nghe Tiếng Anh' }).getAttribute('aria-pressed')).toBe('true')
    expect(within(group).getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('false')
    act(() => {
      fireEvent.keyDown(document.body, { key: ' ' })
    })
    expect(t.chooseSession.pressNext).toHaveBeenCalledTimes(1)
    act(() => {
      fireEvent.keyDown(document.body, { key: '2' })
    })
    expect(t.chooseSession.pressPosition).toHaveBeenCalledWith(2)
  })
})

describe('the arrow', () => {
  it('opens the settings of the running session read-only and closes them again; aria-expanded follows', async () => {
    mount({ session: conversationRunning })
    await ready()
    expect(arrow().getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryByRole('button', { name: 'Thử micro' })).toBeNull()
    await openSettings()
    expect(arrow().getAttribute('aria-expanded')).toBe('true')
    expect(arrow().getAttribute('aria-label')).toBe('Thu gọn cấu hình phiên')
    expect((screen.getByRole('button', { name: 'Thử micro' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('radio', { name: 'Hội thoại' }) as HTMLButtonElement).disabled).toBe(true)
    await press(arrow())
    expect(arrow().getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryByRole('button', { name: 'Thử micro' })).toBeNull()
  })

  it('nothing else opens or closes it: a new line, a notice and a lane press leave it as it is', async () => {
    const t = mount({ session: conversationRunning })
    await ready()
    t.push(board({ noticeText: 'Máy xử lý không kịp.', noticeSeverity: 'warning' }))
    await frame()
    expect(arrow().getAttribute('aria-expanded')).toBe('false')
    await openSettings()
    t.push(board())
    await frame()
    await press(within(strip() as HTMLElement).getByRole('button', { name: 'Nghe Tiếng Anh' }))
    expect(arrow().getAttribute('aria-expanded')).toBe('true')
  })
})

describe('reload in the middle of a session', () => {
  it('the block is collapsed from the first paint: the engine session state says so, the open form is never drawn', async () => {
    const drawn: string[] = []
    const observer = new MutationObserver(() => {
      if (startButton() !== null) drawn.push('Bắt đầu')
    })
    observer.observe(document.body, { childList: true, subtree: true })
    mount({ session: oneWayRunning, fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ session: oneWayRunning }) })) } })
    await ready()
    observer.disconnect()
    expect(strip()).not.toBeNull()
    expect(drawn).toEqual([])
    expect(startButton()).toBeNull()
  })
})
