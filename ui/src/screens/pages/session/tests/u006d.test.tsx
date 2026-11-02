// U-006d: what the page says about the microphone comes from two facts (the last "Thử micro", the last "Bắt đầu"), never from the
// order of the clicks (H1-H3, H8); the "window blocked" sentence is a fact about the last attempt (H5).
import { act, cleanup, fireEvent, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProbeView, SessionView, ViewResult } from '../../../../logic/workflows/choose_session/routers'
import type { OpenWindowView, ViewResult as WindowViewResult } from '../../../../logic/workflows/show_subtitles/routers'
import { chooseOption } from '../../../../tests/select_support'
import { NO_MIC_FACTS, micFactsReducer, micIssueOf, type MicEvent, type MicFacts } from '../mic_access'
import { recordStateOf } from '../record_state'
import { SessionPage } from '../SessionPage'
import { MIC_BLOCKED_TEXT, guide, mountPage, probeView, running, settings, stubFrames, sys } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

// ---- the facts, as the two operations can answer ----
const openFailed: ViewResult<ProbeView> = { kind: 'ok', view: probeView({ status: 'open_failed', severity: 'problem', statusText: 'x', levelFraction: null, levelText: null, guide }) }
const silent: ViewResult<ProbeView> = { kind: 'ok', view: probeView({ status: 'digital_silence', severity: 'problem', statusText: 'Micro không thu được chút tiếng nào.', levelFraction: null, levelText: null, guide }) }
const probeOk: ViewResult<ProbeView> = { kind: 'ok', view: probeView() }
const tooQuiet: ViewResult<ProbeView> = { kind: 'ok', view: probeView({ status: 'too_quiet', severity: 'warning', statusText: 'Tiếng thu được quá nhỏ.' }) }
const micRefused = sys('ERR_DEVICE_UNAVAILABLE', 'Không mở được micro đã chọn.') as ViewResult<SessionView>
const conflict = sys('ERR_CONFLICT', 'Đang có một phiên chạy rồi.') as ViewResult<SessionView>
const started: ViewResult<SessionView> = { kind: 'ok', view: running }

const BLOCKED = { text: MIC_BLOCKED_TEXT, guide }

// the state of the page after a list of events, as far as the microphone is concerned
function after(...events: MicEvent[]) {
  const facts: MicFacts = events.reduce(micFactsReducer, NO_MIC_FACTS)
  const issue = micIssueOf(facts, BLOCKED)
  const button = recordStateOf({ starting: false, session: null, startResult: facts.start, board: null })
  return { facts, issue: issue === null ? null : issue.kind, button }
}
const probe = (result: ViewResult<ProbeView>): MicEvent => ({ type: 'probe_done', result })
const start = (result: ViewResult<SessionView>): MicEvent => ({ type: 'start_done', result })

describe('the facts and what clears them (the table of plan Việc 1)', () => {
  it('the same two facts give the same card and the same button, whichever came first', () => {
    for (const [a, b] of [
      [probe(openFailed), start(micRefused)],
      [start(micRefused), probe(openFailed)],
    ]) {
      const r = after(a as MicEvent, b as MicEvent)
      expect(r.issue).toBe('cannot_open')
      expect(r.button).toBe('error')
    }
    // one card even when both operations found the same thing: the issue is one value, not a list
    expect(micIssueOf(after(probe(openFailed), start(micRefused)).facts, BLOCKED)).toEqual({ kind: 'cannot_open', text: MIC_BLOCKED_TEXT, guide })
  })

  it('each failure alone: a card (or none for a refusal that is not about the microphone)', () => {
    expect(after(probe(openFailed))).toMatchObject({ issue: 'cannot_open', button: 'idle' })
    expect(after(probe(silent))).toMatchObject({ issue: 'silent', button: 'idle' })
    expect(after(start(micRefused))).toMatchObject({ issue: 'cannot_open', button: 'error' })
    expect(after(start(conflict))).toMatchObject({ issue: null, button: 'error' })
    expect(after(probe(tooQuiet))).toMatchObject({ issue: null, button: 'idle' }) // a light note, not the card
  })

  it('"cannot open" outranks "silent" when both are found', () => {
    expect(after(probe(silent), start(micRefused)).issue).toBe('cannot_open')
  })

  it('permission turned on again: a probe that opens ends a start refused by the microphone (H2)', () => {
    for (const opened of [probeOk, tooQuiet]) expect(after(start(micRefused), probe(opened))).toMatchObject({ issue: null, button: 'idle' })
    // a probe that did not open leaves it
    expect(after(start(micRefused), probe(silent))).toMatchObject({ issue: 'cannot_open', button: 'error' })
  })

  it('a probe that opens does NOT end a refusal of another kind (H8)', () => {
    expect(after(start(conflict), probe(probeOk))).toMatchObject({ button: 'error' })
    expect(after(start(conflict), probe(openFailed))).toMatchObject({ issue: 'cannot_open', button: 'error' })
  })

  it('a start that works ends the probe failures; a refused start does not touch the probe', () => {
    expect(after(probe(openFailed), start(started))).toMatchObject({ issue: null, button: 'idle', facts: { probe: null } })
    expect(after(probe(silent), start(conflict))).toMatchObject({ issue: 'silent', button: 'error' })
    expect(after(probe(openFailed), start(micRefused)).issue).toBe('cannot_open')
  })

  it('a new probe replaces the old one, a new start replaces the old one', () => {
    expect(after(probe(openFailed), probe(probeOk)).issue).toBeNull()
    expect(after(probe(openFailed), probe(silent)).issue).toBe('silent')
    expect(after(start(micRefused), start(conflict))).toMatchObject({ issue: null, button: 'error' })
  })

  it('another microphone or a refreshed list ends the findings about the old one; another direction ends only a refusal that is not about the microphone', () => {
    expect(after(probe(openFailed), start(micRefused), { type: 'device_changed' })).toMatchObject({ issue: null, button: 'idle' })
    expect(after(probe(silent), start(conflict), { type: 'device_changed' })).toMatchObject({ issue: null, button: 'idle' })
    expect(after(probe(openFailed), start(micRefused), { type: 'devices_refreshed' })).toMatchObject({ issue: null, button: 'idle' })
    expect(after(probe(silent), { type: 'devices_refreshed' }).issue).toBeNull()
    expect(after(start(conflict), { type: 'devices_refreshed' }).button).toBe('error') // not about the list
    expect(after(start(conflict), { type: 'direction_changed' }).button).toBe('idle')
    expect(after(start(micRefused), { type: 'direction_changed' })).toMatchObject({ issue: 'cannot_open', button: 'error' })
    expect(after(probe(openFailed), { type: 'direction_changed' }).issue).toBe('cannot_open')
  })

  it('a probe that is fine survives a refresh and a refused start (its level is still true)', () => {
    expect(after(probe(probeOk), { type: 'devices_refreshed' }).facts.probe).toBe(probeOk)
    expect(after(probe(probeOk), start(conflict)).facts.probe).toBe(probeOk)
  })

  it('stopping forgets the start result', () => {
    expect(after(start(conflict), { type: 'stop_begun' }).button).toBe('idle')
  })
})

// ---- the page ----
const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(button(name))
  })
}
const ready = () => screen.findByLabelText('Chọn micro')
// the cards that say the microphone cannot be used
const cards = () => screen.queryAllByRole('alert').filter((a) => within(a).queryByText('Không mở được micro') !== null)
const politeText = () => screen.getAllByRole('status').map((s) => s.textContent ?? '')

describe('the microphone card on the page (H1-H4)', () => {
  const probeFails = () => vi.fn(async () => openFailed)
  const startRefused = () => vi.fn(async () => micRefused)

  it('Thử micro then Bắt đầu, and Bắt đầu then Thử micro: ONE card both ways, the button in error, no red block, no technical details', async () => {
    for (const order of [['Thử micro', 'Bắt đầu'], ['Bắt đầu', 'Thử micro']]) {
      mount({ fakes: { probe: probeFails(), start: startRefused() } })
      await ready()
      for (const name of order) await click(name as string)
      expect(cards()).toHaveLength(1)
      expect(within(cards()[0] as HTMLElement).getByText(MIC_BLOCKED_TEXT)).toBeTruthy()
      expect(screen.queryAllByRole('alert')).toHaveLength(1) // nothing else is shouting
      expect(screen.queryByText('Chi tiết kỹ thuật')).toBeNull()
      expect(screen.queryByText(/ERR_DEVICE_UNAVAILABLE|Mã lỗi|PortAudio/)).toBeNull()
      expect(button('Bắt đầu').dataset.state).toBe('error')
      cleanup()
    }
  })

  it('the card has one sentence naming both causes, the button, and four manual steps; none of the old long sentences', async () => {
    mount({ fakes: { start: startRefused() } })
    await ready()
    await click('Bắt đầu')
    const card = cards()[0] as HTMLElement
    expect(card.textContent).toContain('Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra.')
    expect(within(card).getByRole('link', { name: 'Mở cài đặt quyền micro' })).toBeTruthy()
    expect(within(card).getAllByRole('listitem')).toHaveLength(4)
    expect(within(card).getByText('Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới.')).toBeTruthy()
    const all = document.body.textContent ?? ''
    for (const gone of ['Hãy chọn micro khác hoặc rút ra cắm lại.', 'Quyền micro của trình duyệt không liên quan', 'kiểm tra quyền micro của Windows', 'Không mở được micro đã chọn']) {
      expect(all).not.toContain(gone)
    }
  })

  it('permission turned on again: the probe works, the card goes and the button is Start again (H2)', async () => {
    const probe = vi.fn(async () => probeOk)
    mount({ fakes: { probe, start: startRefused() } })
    await ready()
    await click('Bắt đầu')
    expect(cards()).toHaveLength(1)
    await click('Thử micro')
    expect(cards()).toHaveLength(0)
    expect(screen.queryAllByRole('alert')).toHaveLength(0)
    expect(button('Bắt đầu').dataset.state).not.toBe('error')
  })

  it('a refusal of another kind survives a probe (H8), and the microphone card does not hide it', async () => {
    const start = vi.fn(async () => conflict)
    mount({ fakes: { start, probe: vi.fn(async () => probeOk) } })
    await ready()
    await click('Bắt đầu')
    await click('Thử micro')
    expect(screen.getByRole('alert').textContent).toContain('Đang có một phiên chạy rồi.')
    expect(button('Bắt đầu').dataset.state).toBe('error')
    expect(cards()).toHaveLength(0)
  })

  it('a refusal of another kind keeps its technical details (only the microphone branch drops them)', async () => {
    mount({ fakes: { start: vi.fn(async () => ({ ...conflict, details: 'x' })) } })
    await ready()
    await click('Bắt đầu')
    expect(screen.getByText('Chi tiết kỹ thuật')).toBeTruthy()
  })

  it('another microphone ends the card; so does the refresh button', async () => {
    mount({ fakes: { start: startRefused() } })
    await ready()
    await click('Bắt đầu')
    expect(cards()).toHaveLength(1)
    chooseOption('Chọn micro', 'WASAPI||USB Mic')
    expect(cards()).toHaveLength(0)
    await click('Bắt đầu')
    expect(cards()).toHaveLength(1)
    await click('Làm mới danh sách micro')
    expect(cards()).toHaveLength(0)
  })

  it('silence uses the same place with its own sentence; the card for "cannot open" wins when both are found', async () => {
    mount({ fakes: { probe: vi.fn(async () => silent), start: startRefused() } })
    await ready()
    await click('Thử micro')
    expect(cards()).toHaveLength(1)
    expect(cards()[0]?.textContent).toContain('Micro không thu được chút tiếng nào.')
    await click('Bắt đầu')
    expect(cards()).toHaveLength(1)
    expect(cards()[0]?.textContent).toContain(MIC_BLOCKED_TEXT)
  })

  it('a start that works clears a probe card (the session runs)', async () => {
    mount({ fakes: { probe: probeFails(), start: vi.fn(async () => started) } })
    await ready()
    await click('Thử micro')
    expect(cards()).toHaveLength(1)
    await click('Bắt đầu')
    expect(cards()).toHaveLength(0)
  })

  it('what is read aloud is the notice now in force, not one that has ended', async () => {
    const probe = vi.fn(async () => probeOk)
    mount({ fakes: { probe, start: startRefused() } })
    await ready()
    await click('Bắt đầu')
    expect(politeText()).toContain(MIC_BLOCKED_TEXT)
    await click('Thử micro') // the probe opens: the refusal is over
    expect(politeText()).not.toContain(MIC_BLOCKED_TEXT)
    expect(politeText()).toContain('Micro thu được tiếng bình thường.')
  })

  it('a probe in progress keeps the old finding until it answers (nothing flickers)', async () => {
    let finish: (v: ViewResult<ProbeView>) => void = () => undefined
    const probe = vi.fn().mockResolvedValueOnce(openFailed).mockImplementationOnce(() => new Promise<ViewResult<ProbeView>>((r) => (finish = r)))
    mount({ fakes: { probe } })
    await ready()
    await click('Thử micro')
    expect(cards()).toHaveLength(1)
    await click('Thử micro')
    expect(cards()).toHaveLength(1)
    await act(async () => finish(probeOk))
    expect(cards()).toHaveLength(0)
  })
})

describe('the sentence "window blocked" (H5)', () => {
  const blocked = { kind: 'ok', view: { opened: false, message: 'Trình duyệt đã chặn cửa sổ mới.' } } as WindowViewResult<OpenWindowView>
  const opened = { kind: 'ok', view: { opened: true, message: null } } as WindowViewResult<OpenWindowView>
  const notice = () => screen.queryByText('Trình duyệt đã chặn cửa sổ mới.')

  it('blocked: the sentence; opened again: gone', async () => {
    const answers = [blocked, opened]
    const t = mount({ open: () => answers.shift() ?? opened })
    await ready()
    await click('Mở cửa sổ phụ đề lớn')
    expect(notice()).not.toBeNull()
    await click('Mở cửa sổ phụ đề lớn')
    expect(notice()).toBeNull()
    expect(t.showSubtitles.openSubtitlesOnlyWindow).toHaveBeenCalledTimes(2)
  })

  it('a window that opens says nothing, and a blocked sentence goes when the tab is shown again', async () => {
    const t = mount({ open: () => blocked })
    await ready()
    await click('Mở cửa sổ phụ đề lớn')
    expect(notice()).not.toBeNull()
    t.pushSettings(settings()) // the logic tier says so when the tab is shown again
    expect(notice()).toBeNull()
  })

  it('leaving the page and coming back: nothing is left of it', async () => {
    const t = mount({ open: () => blocked })
    await ready()
    await click('Mở cửa sổ phụ đề lớn')
    expect(notice()).not.toBeNull()
    t.unmount()
    mount({ open: () => opened })
    await ready()
    expect(notice()).toBeNull()
  })
})


describe('what is read aloud while two things are true', () => {
  it('a good probe and then a start refused by the microphone: the card sentence is read, not the old "all is well"', async () => {
    mount({ fakes: { probe: vi.fn(async () => probeOk), start: vi.fn(async () => micRefused) } })
    await ready()
    await click('Thử micro')
    expect(politeText()).toContain('Micro thu được tiếng bình thường.')
    await click('Bắt đầu')
    expect(politeText()).toContain(MIC_BLOCKED_TEXT)
    expect(politeText()).not.toContain('Micro thu được tiếng bình thường.')
  })
})
