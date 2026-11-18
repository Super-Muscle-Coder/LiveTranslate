// U-006c S2 (plan Việc 5.2 and 6.1): the text a person sees on the session page, state by state, against an allowlist.
// The allowlist says WHY each string is there: a name of a control, a value, a warning that needs an action, or subtitle content.
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { unlisted, visibleStrings } from '../../../../tests/visible_text_support'
import { SessionPage } from '../SessionPage'
import { pairSummary } from '../language_summary'
import { MIC_BLOCKED_TEXT, board, frame, guide, idle, line, mountPage, probeView, running, setupView, stubFrames, sys } from './support'
import type { MountOptions } from './support'

beforeEach(() => {
  stubFrames()
  // the clock chip of a running session (U-015) reads the time: fixed at the second the fake session began
  vi.spyOn(Date, 'now').mockReturnValue(Date.UTC(2026, 10, 18, 9, 0, 0))
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const press = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}

// The direction label comes from the fake setup; read it instead of guessing.
const DIRECTION = setupView().oneWay.sources[0]?.label ?? ''

// Always on this page: names of controls and the values of the two fields.
const BASE: Record<string, string> = {
  '00:00:00': '(value) the clock of the running session, U-015',
  'Micro mặc định của hệ thống': '(value) the microphone field',
  [DIRECTION]: '(value) the language heard',
  'Tiếng Anh': '(value) the language to show',
  'Một chiều': '(name) mode, U-007a Q1',
  'Hội thoại': '(name) mode, U-007a Q1',
  'Thử micro': '(name) button',
  'Phụ đề': '(name) title of the subtitle panel',
}
const IDLE: Record<string, string> = { ...BASE, 'Bắt đầu': '(name) the main button' }
// U-014: the strip of a running session writes the languages as a sign (built by pairSummary from the codes, never typed here)
const SESSION_PAIR = pairSummary([setupView().selectedSourceLang, setupView().selectedTargetLang])
const RUNNING: Record<string, string> = { ...BASE, Dừng: '(name) the main button', [SESSION_PAIR]: '(value) the languages of the running session, U-014' }

describe('visible text of the session page, by state', () => {
  it('idle', async () => {
    mount()
    await ready()
    expect(unlisted(visibleStrings(), IDLE)).toEqual([])
  })

  it('starting', async () => {
    mount({ fakes: { start: vi.fn(() => new Promise(() => undefined)) } })
    await ready()
    await press('Bắt đầu')
    expect(unlisted(visibleStrings(), IDLE)).toEqual([])
  })

  it('listening, with the ordinary notices of a session (ready, recovered, dropped audio...) drawn as nothing', async () => {
    const t = mount({ session: running })
    await ready()
    for (const text of ['Đang nghe. Hãy bắt đầu nói.', 'Micro đã hoạt động trở lại.', 'Máy xử lý không kịp nên đã bỏ một đoạn âm thanh.']) {
      t.push(board({ lines: [], noticeText: text, noticeSeverity: text.startsWith('Máy') ? 'warning' : 'info' }))
      await frame()
      expect(unlisted(visibleStrings(), RUNNING)).toEqual([])
    }
  })

  it('nosound: the one short sentence with the way out', async () => {
    const t = mount({ session: running })
    await ready()
    const text = 'Mất micro, đang chờ kết nối lại.'
    t.push(board({ lines: [], micTrouble: { text, guide: null }, noticeText: text, noticeSeverity: 'warning' }))
    await frame()
    expect(unlisted(visibleStrings(), { ...RUNNING, [text]: '(warning that needs action) the microphone is lost' })).toEqual([])
  })

  it('error: a start refused by the microphone is the one microphone card (U-006d: no red block, no code, no technical details)', async () => {
    mount({ fakes: { start: vi.fn(async () => sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.')) } })
    await ready()
    await press('Bắt đầu')
    const allow = {
      ...IDLE,
      [guide.title]: '(warning title)',
      [MIC_BLOCKED_TEXT]: '(warning that needs action) the two possible causes in one sentence',
      [guide.linkLabel]: '(name) the one button',
      'Làm thủ công': '(name) closed disclosure; the steps inside are not drawn while it is closed',
    }
    const shown = visibleStrings()
    expect(unlisted(shown, allow)).toEqual([])
    expect(shown.join(' ')).not.toMatch(/Chi tiết kỹ thuật|ERR_DEVICE_UNAVAILABLE|Mã lỗi/)
  })

  it('stopped: no sentence, no count; the page is the idle page and the subtitles stay', async () => {
    const t = mount({ session: running })
    await ready()
    t.push(board({ lines: [line()] }))
    await frame()
    await press('Dừng')
    t.pushSession(idle)
    await act(async () => undefined)
    const allow = { ...IDLE, 'Xin chào.': '(content) a subtitle', 'Hello.': '(content) its translation' }
    expect(unlisted(visibleStrings(), allow)).toEqual([])
  })

  it('empty board: one glyph and no sentence', async () => {
    mount()
    await ready()
    expect(unlisted(visibleStrings(), IDLE)).toEqual([])
    expect(visibleStrings().join(' ')).not.toMatch(/Bấm Bắt đầu|phụ đề hiện ở đây/)
  })

  it('the probe: ok says nothing in words (check mark and bars)', async () => {
    mount()
    await ready()
    await press('Thử micro')
    expect(unlisted(visibleStrings(), IDLE)).toEqual([])
  })

  it('the probe: the microphone is blocked - the warning of the Windows permission', async () => {
    mount({
      fakes: {
        probe: vi.fn(async () => ({
          kind: 'ok',
          view: probeView({ status: 'digital_silence', severity: 'problem', statusText: 'Micro không thu được chút tiếng nào.', levelFraction: 0.05, guide }),
        })),
      },
    })
    await ready()
    await press('Thử micro')
    const allow = {
      ...IDLE,
      'Micro không thu được chút tiếng nào.': '(warning that needs action)',
      [guide.title]: '(warning title)',
      [guide.linkLabel]: '(name) the one button',
      'Làm thủ công': '(name) closed disclosure',
    }
    expect(unlisted(visibleStrings(), allow)).toEqual([])
  })

  it('no direction: the sentence that says what is missing (needs action)', async () => {
    mount({ fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ oneWay: { sources: [], targets: {} }, selectedSourceLang: '', selectedTargetLang: '', noLanguageText: 'Chưa có gói nhận dạng giọng nói.' }) })) } })
    await screen.findByRole('alert')
    const allow: Record<string, string> = { ...IDLE, 'Chưa có gói nhận dạng giọng nói.': '(warning that needs action)' }
    delete allow[DIRECTION]
    expect(unlisted(visibleStrings(), allow)).toEqual([])
  })

  it('a poor microphone: one light line with its sentence', async () => {
    const t = mount({ session: running })
    await ready()
    const hint = 'Micro có vẻ chất lượng thấp. Thử micro có dây.'
    t.push(board({ lines: [], lowQuality: hint }))
    await frame()
    expect(unlisted(visibleStrings(), { ...RUNNING, [hint]: '(light line with an action) the microphone looks poor' })).toEqual([])
  })
})
