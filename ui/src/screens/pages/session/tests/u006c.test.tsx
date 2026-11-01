// U-006c, the session page: the state of the one main button (plan Việc 2), the bars (S4), the words that are left out (S2/S8)
// and what the subtitle board does with new words (Việc 3).
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionPage } from '../SessionPage'
import { SPEECH_HOLD_MS, board, frame, guide, line, mountPage, probeView, running, stubFrames, sys } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const record = () => document.querySelector('button[data-state]') as HTMLButtonElement
const meter = () => document.querySelector('[data-mode]') as HTMLElement
const stage = () => screen.getByRole('region', { name: 'Dòng phụ đề' })
const press = async (el: HTMLElement) => {
  await act(async () => {
    fireEvent.click(el)
  })
}
const trouble = { text: 'Mất micro, đang chờ kết nối lại.', guide: null }

describe('the state of the main button (idle / starting / listening / nosound / error)', () => {
  it('idle: no session; Start with the microphone glyph', async () => {
    mount()
    await ready()
    expect(record().dataset.state).toBe('idle')
    expect(record().textContent).toBe('Bắt đầu')
  })

  it('starting: from the press until the engine answers; the name says so, the word stays "Bắt đầu"', async () => {
    let release: (v: unknown) => void = () => undefined
    mount({ fakes: { start: vi.fn(() => new Promise((r) => (release = r))) } })
    await ready()
    await press(record())
    expect(record().dataset.state).toBe('starting')
    expect(record().textContent).toBe('Bắt đầu')
    expect(record().disabled).toBe(true)
    await act(async () => release(sys('ERR_INTERNAL', 'Lỗi.')))
    expect(record().dataset.state).toBe('error')
  })

  it('listening: a session runs; Stop', async () => {
    mount({ session: running })
    await ready()
    expect(record().dataset.state).toBe('listening')
    expect(record().textContent).toBe('Dừng')
  })

  it('nosound: mic_silent / mic_lost while running; it is still Stop (the session can be ended), and it goes back to listening on mic_recovered', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ micTrouble: trouble, noticeText: trouble.text, noticeSeverity: 'warning' }))
    await frame()
    expect(record().dataset.state).toBe('nosound')
    expect(record().textContent).toBe('Dừng')
    expect(screen.getByRole('button', { name: 'Dừng (không có tiếng)' })).toBe(record())
    expect(screen.getByRole('alert').textContent).toBe(trouble.text) // one short sentence
    t.push(board({ micTrouble: null, noticeText: 'Micro đã hoạt động trở lại.', noticeSeverity: 'info' }))
    await frame()
    expect(record().dataset.state).toBe('listening')
    expect(screen.queryByRole('alert')).toBeNull()
    expect(document.body.textContent).not.toContain('Micro đã hoạt động trở lại.') // an ordinary notice is not drawn (S2)
  })

  it('error: a refused start', async () => {
    mount({ fakes: { start: vi.fn(async () => sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.')) } })
    await ready()
    await press(record())
    expect(record().dataset.state).toBe('error')
    expect(record().textContent).toBe('Bắt đầu') // it can be pressed again
    expect(record().disabled).toBe(false)
  })

  it('error: a session that ended with a problem (no session runs, the notice is a problem)', async () => {
    const t = mount()
    await ready()
    t.push(board({ phase: 'ended', phaseText: 'Phiên đã dừng', noticeText: 'Nhận dạng giọng nói bị lỗi nên phiên đã dừng.', noticeSeverity: 'problem' }))
    await frame()
    expect(record().dataset.state).toBe('error')
    expect(screen.getByText('Nhận dạng giọng nói bị lỗi nên phiên đã dừng.')).toBeTruthy()
  })

  it('an ordinary end (no problem) is idle, with no sentence', async () => {
    const t = mount()
    await ready()
    t.push(board({ phase: 'ended', phaseText: 'Phiên đã dừng', noticeText: 'Phiên dịch đã dừng.', noticeSeverity: 'info' }))
    await frame()
    expect(record().dataset.state).toBe('idle')
    expect(screen.queryByText('Phiên dịch đã dừng.')).toBeNull()
  })

  it('a mic problem does not show nosound when no session runs', async () => {
    const t = mount()
    await ready()
    t.push(board({ micTrouble: trouble }))
    await frame()
    expect(record().dataset.state).toBe('idle')
  })

  it('every state has a different glyph', async () => {
    const t = mount()
    await ready()
    const glyphs = new Map<string, string>()
    glyphs.set('idle', record().innerHTML)
    t.pushSession(running)
    await act(async () => undefined)
    glyphs.set('listening', record().innerHTML)
    t.push(board({ micTrouble: trouble }))
    await frame()
    glyphs.set('nosound', record().innerHTML)
    expect(new Set(glyphs.values()).size).toBe(3)
  })
})

describe('the bars of the control strip (S4): speech indicator in a session, level after "Thử micro"', () => {
  const activity = () => meter().dataset.active
  const speak = async (t: ReturnType<typeof mount>, count: number) => {
    t.push(board({ speechCount: count }))
    await frame()
  }

  it('rest while a session runs and nobody speaks', async () => {
    mount({ session: running })
    await ready()
    expect(meter().dataset.mode).toBe('activity')
    expect(activity()).toBe('false')
  })

  it('lit when source text arrives, and rests again after the hold time (fake clock)', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const t = mount({ session: running })
    await act(async () => undefined)
    await speak(t, 0)
    await speak(t, 1)
    expect(activity()).toBe('true')
    await act(async () => {
      vi.advanceTimersByTime(SPEECH_HOLD_MS - 1)
    })
    expect(activity()).toBe('true')
    await act(async () => {
      vi.advanceTimersByTime(2)
    })
    expect(activity()).toBe('false')
  })

  it('new text inside the hold time keeps it lit for the hold time after the LAST text', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const t = mount({ session: running })
    await act(async () => undefined)
    await speak(t, 0)
    await speak(t, 1)
    await act(async () => {
      vi.advanceTimersByTime(SPEECH_HOLD_MS - 200)
    })
    await speak(t, 2)
    await act(async () => {
      vi.advanceTimersByTime(SPEECH_HOLD_MS - 200)
    })
    expect(activity()).toBe('true')
    await act(async () => {
      vi.advanceTimersByTime(300)
    })
    expect(activity()).toBe('false')
  })

  it('a board that changes without new source text (a translation, a notice, the same count) does not light it', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ speechCount: 0, noticeText: 'x', noticeSeverity: 'info' }))
    await frame()
    t.push(board({ speechCount: 0, lines: [line({ translation: 'Hello.' })] }))
    await frame()
    expect(activity()).toBe('false')
  })

  it('the count that was already there when the page opened is not speech; a change after it is', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ speechCount: 40 }))
    await frame()
    expect(activity()).toBe('false')
    await speak(t, 41)
    expect(activity()).toBe('true')
  })

  it('no session: source text does not light the bars', async () => {
    const t = mount()
    await ready()
    await speak(t, 5)
    expect(meter().dataset.mode).toBe('activity')
    expect(activity()).toBe('false')
  })

  it('it is never called a level: its name says speech, not loudness', async () => {
    mount({ session: running })
    await ready()
    expect(document.body.textContent).not.toMatch(/mức âm|dBFS|to nhỏ/i)
  })

  it.each([
    ['ok', 'ok', false],
    ['digital_silence', 'problem', true],
    ['too_quiet', 'warning', true],
    ['open_failed', 'problem', true],
  ] as const)('"Thử micro", status %s: the bars fill and stay, an icon beside them, warn=%s', async (status, severity, warn) => {
    mount({
      fakes: {
        probe: vi.fn(async () => ({
          kind: 'ok',
          view: probeView({ status, severity, statusText: 'Câu của ' + status, levelFraction: 0.5, levelText: '-30,0 dBFS', guide: status === 'ok' ? null : guide }),
        })),
      },
    })
    await ready()
    await press(screen.getByRole('button', { name: 'Thử micro' }))
    await waitFor(() => expect(meter().dataset.mode).toBe('fill'))
    expect(meter().className.includes('warn')).toBe(warn)
    expect(meter().querySelector('svg')).not.toBeNull()
    expect(meter().querySelectorAll('[class*="barLit"]')).toHaveLength(8)
    // the level text is not drawn
    expect(screen.queryByText('-30,0 dBFS')).toBeNull()
  })

  it('"Thử micro" icons differ by status', async () => {
    const icons: string[] = []
    for (const status of ['ok', 'digital_silence', 'too_quiet', 'open_failed'] as const) {
      const { unmount } = mount({ fakes: { probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ status, severity: status === 'ok' ? 'ok' : 'warning', levelFraction: 0.3 }) })) } })
      await ready()
      await press(screen.getByRole('button', { name: 'Thử micro' }))
      await waitFor(() => expect(meter().dataset.mode).toBe('fill'))
      icons.push(meter().querySelector('svg')?.innerHTML ?? '')
      unmount()
      cleanup()
    }
    expect(new Set(icons).size).toBe(4)
  })

  it('the fill is dropped when a session starts: the bars are then the speech indicator', async () => {
    const t = mount()
    await ready()
    await press(screen.getByRole('button', { name: 'Thử micro' }))
    await waitFor(() => expect(meter().dataset.mode).toBe('fill'))
    await press(record())
    t.pushSession(running)
    await act(async () => undefined)
    expect(meter().dataset.mode).toBe('activity')
  })
})

describe('the words that are left out (S2, S8, C-1 of the U-006b audit)', () => {
  const gone = [
    /Phiên dịch đã dừng/,
    /Đã dừng phiên/,
    /câu đã chốt/,
    /Đang nghe\. Hãy bắt đầu nói/,
    /Bấm Bắt đầu rồi nói/,
    /Micro thu được tiếng bình thường/,
    /Hãy nói bình thường trong lúc thử/,
  ]

  it('stopping a session leaves no sentence at all; the assistive text says "Đã dừng"', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ noticeText: 'Đang nghe. Hãy bắt đầu nói.', noticeSeverity: 'info' }))
    await frame()
    await press(screen.getByRole('button', { name: 'Dừng' }))
    t.pushSession({ ...running, running: false, runningText: null, canStart: true, canStop: false })
    await act(async () => undefined)
    const visible = Array.from(document.querySelectorAll('body *')).filter((el) => el.children.length === 0 && el.closest('.lt-visually-hidden') === null && el.closest('[aria-hidden="true"]') === null)
    const words = visible.map((el) => el.textContent ?? '').join(' | ')
    for (const g of gone) expect(words).not.toMatch(g)
    expect(screen.getByRole('status').textContent).toBe('Đã dừng')
    expect(screen.getByRole('status').className).toBe('lt-visually-hidden')
  })

  it('no ordinary text anywhere on the idle page: only names and values', async () => {
    mount()
    await ready()
    for (const g of gone) expect(document.body.textContent ?? '').not.toMatch(g)
  })

  it('the state is told to assistive technology in words: starting, running, no sound', async () => {
    let release: (v: unknown) => void = () => undefined
    const t = mount({ fakes: { start: vi.fn(() => new Promise((r) => (release = r))) } })
    await ready()
    await press(record())
    expect(screen.getByRole('status').textContent).toBe('Đang khởi động')
    await act(async () => release({ kind: 'ok', view: running }))
    t.pushSession(running)
    await act(async () => undefined)
    expect(screen.getByRole('status').textContent).toBe(running.runningText)
    t.push(board({ micTrouble: trouble }))
    await frame()
    expect(screen.getByRole('status').textContent).toBe(trouble.text)
  })

  it('the tool buttons of the panel are icons with a name and a tooltip', async () => {
    mount()
    await ready()
    for (const name of ['Xóa phụ đề', 'Mở cửa sổ phụ đề lớn', 'Làm mới danh sách micro']) {
      const button = screen.getByRole('button', { name })
      expect(button.textContent).toBe('')
      expect(button.getAttribute('title')).toBe(name)
    }
  })
})

describe('the subtitle board: new words, a stable start, room for two rows (Việc 3)', () => {
  const fresh = () => Array.from(stage().querySelectorAll('[data-fresh="true"]')).map((s) => s.textContent)

  it('the sentence being spoken: the stable part is plain, the rest is dim; the new words are fresh once', async () => {
    const t = mount()
    await ready()
    t.push(board({ lines: [line({ sourceStable: 'xin', sourceTentative: ' ch', sourceFinal: false, translation: null })] }))
    await frame()
    expect(fresh()).toEqual([]) // the first board seen is the starting point
    t.push(board({ lines: [line({ sourceStable: 'xin', sourceTentative: ' chào các', sourceFinal: false, translation: null })] }))
    await frame()
    expect(fresh()).toEqual(['ào các'])
    const animating = stage().querySelector('[data-fresh]')
    const dim = within(stage()).getByText('ào các')
    expect(dim.className).toContain('tentative')
    expect(within(stage()).getByText('xin').className).not.toContain('tentative')
    t.push(board({ lines: [line({ sourceStable: 'xin chào', sourceTentative: ' các', sourceFinal: false, translation: null })] }))
    await frame()
    expect(stage().querySelector('[data-fresh]')).toBe(animating) // the same text with another boundary: the same element, nothing replays
  })

  it('a corrected sentence replays nothing', async () => {
    const t = mount()
    await ready()
    t.push(board({ lines: [line({ sourceStable: '', sourceTentative: 'xin chào', sourceFinal: false, translation: null })] }))
    await frame()
    t.push(board({ lines: [line({ sourceStable: '', sourceTentative: 'sin chào các', sourceFinal: false, translation: null })] }))
    await frame()
    expect(fresh()).toEqual([])
  })

  it('only the last line keeps room for two rows', async () => {
    const t = mount()
    await ready()
    t.push(board({ lines: [line({ key: 'a', sourceStable: 'một', translation: null }), line({ key: 'b', sourceStable: 'hai', translation: null })] }))
    await frame()
    expect(within(stage()).getByText('một').closest('p')?.className).not.toContain('room')
    expect(within(stage()).getByText('hai').closest('p')?.className).toContain('room')
  })

  it('the log for screen readers takes settled sentences only, once each, and not the tentative text', async () => {
    const t = mount()
    await ready()
    t.push(board({ lines: [line({ key: 'a', sourceStable: 'đã chốt', translation: 'settled' }), line({ key: 'b', sourceStable: 'đang', sourceTentative: ' nói', sourceFinal: false, translation: null })] }))
    await frame()
    const log = screen.getByRole('log', { name: 'Câu đã chốt' })
    expect(log.textContent).toContain('đã chốt')
    expect(log.textContent).toContain('settled')
    expect(log.textContent).not.toContain('đang')
    expect(log.querySelectorAll('p')).toHaveLength(1)
  })
})

describe('the light line for a poor microphone (V2): one line, by priority, off when the session stops', () => {
  const hint = 'Micro có vẻ chất lượng thấp. Thử micro có dây.'
  const status = () => screen.queryByText(hint)

  it('a running session with low_quality_microphone: the sentence is a polite status with a glyph, not an alert', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ lowQuality: hint, noticeText: hint, noticeSeverity: 'warning' }))
    await frame()
    expect(status()?.closest('[role="status"]')).not.toBeNull()
    expect(status()?.querySelector('svg') ?? status()?.closest('p')?.querySelector('svg')).not.toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('the three other warnings stay hidden', async () => {
    const t = mount({ session: running })
    await ready()
    for (const text of ['Máy xử lý không kịp nên đã bỏ một đoạn âm thanh.', 'Đang dùng đường dịch dự phòng; bản dịch có thể kém hơn.', 'Máy đang quá tải: tạm dừng chữ hiện dần, chỉ hiện câu đã chốt.']) {
      t.push(board({ noticeText: text, noticeSeverity: 'warning' }))
      await frame()
      expect(document.body.textContent).not.toContain(text)
    }
  })

  it('priority: no sound beats a poor microphone; an error beats both; only one line at a time', async () => {
    const t = mount({ session: running })
    await ready()
    const trouble = { text: 'Mất micro, đang chờ kết nối lại.', guide: null }
    t.push(board({ lowQuality: hint, micTrouble: trouble }))
    await frame()
    expect(screen.getByRole('alert').textContent).toBe(trouble.text)
    expect(status()).toBeNull()
    t.push(board({ lowQuality: hint, micTrouble: trouble, noticeSeverity: 'problem', noticeText: 'Nhận dạng giọng nói bị lỗi nên phiên đã dừng.' }))
    await frame()
    expect(screen.getByRole('alert').textContent).toBe('Nhận dạng giọng nói bị lỗi nên phiên đã dừng.')
    expect(screen.queryAllByRole('alert')).toHaveLength(1)
    expect(status()).toBeNull()
  })

  it('the board clears it when the session stops, and the line goes', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ lowQuality: hint }))
    await frame()
    expect(status()).not.toBeNull()
    t.push(board({ lowQuality: null, phase: 'ended' }))
    await frame()
    expect(status()).toBeNull()
  })

  it('the probe note and the session note share the one line (no second sentence)', async () => {
    const t = mount({ fakes: { probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ qualityNote: hint }) })) } })
    await ready()
    await press(screen.getByRole('button', { name: 'Thử micro' }))
    await screen.findByText(hint)
    t.push(board({ lowQuality: hint }))
    await frame()
    expect(screen.getAllByText(hint)).toHaveLength(1)
  })
})

