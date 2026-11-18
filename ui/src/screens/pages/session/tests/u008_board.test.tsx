// U-008 step 2: no "read in" choice any more; the board is told whether the session is a conversation; a conversation draws one card per
// turn (what was said, then each translation with a tag and a colour); the buttons of the language heard sit at the top of the
// Subtitles panel. Routers faked; the logic tier has its own tests.
import { act, cleanup, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ListenOptionView, SessionView } from '../../../../logic/workflows/choose_session/routers'
import { SessionPage } from '../SessionPage'
import { board, frame, line, mountPage, running, settings, stubFrames } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const options = (n = 2): ListenOptionView[] =>
  [
    { laneId: 1, language: 'vi', label: 'Tiếng Việt', ready: true, listening: true },
    { laneId: 2, language: 'en', label: 'Tiếng Anh', ready: true, listening: false },
    { laneId: 3, language: 'fr', label: 'Tiếng Pháp', ready: true, listening: false },
  ].slice(0, n)

const conversation = (n = 2, languages = ['vi', 'en', 'fr'].slice(0, n)): SessionView => ({
  ...running,
  runningText: 'Đang chạy: hội thoại',
  listenOptions: options(n),
  listeningText: 'Đang nghe: Tiếng Việt.',
  sessionLanguages: languages,
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const panel = () => screen.getByRole('region', { name: 'Phụ đề' })
const push = async (t: ReturnType<typeof mount>, b: ReturnType<typeof board>) => {
  t.push(b)
  await frame()
}
const turns = () => Array.from(document.querySelectorAll('[data-turn="true"]'))

const viLine = (over = {}) => line({ key: 's:1', sourceStable: 'Xin chào.', sourceLang: 'vi', spokenLabel: 'Tiếng Việt', translationRows: [{ lang: 'en', label: 'Tiếng Anh', tag: 'EN', text: 'Hello.', order: 1 }], ...over })
const enLine = (over = {}) => line({ key: 's:2', sourceStable: 'How are you?', sourceLang: 'en', spokenLabel: 'Tiếng Anh', translationRows: [{ lang: 'vi', label: 'Tiếng Việt', tag: 'VI', text: 'Bạn khỏe không?', order: 0 }], startMs: 3000, ...over })

describe('"Đọc phụ đề bằng" is gone', () => {
  it('a running conversation has no group for the language the subtitles are read in', async () => {
    mount({ session: conversation() })
    await ready()
    expect(screen.queryByRole('radiogroup', { name: 'Đọc phụ đề bằng' })).toBeNull()
    expect(document.body.textContent ?? '').not.toContain('Đọc phụ đề bằng')
  })
})

describe('the board is told what kind of session runs', () => {
  it('a running conversation: the languages of the session in lane order', async () => {
    const t = mount({ session: conversation() })
    await ready()
    expect(t.showSubtitles.setConversation).toHaveBeenLastCalledWith(['vi', 'en'])
  })

  it('a running one-way session (one listening option): an empty list', async () => {
    const t = mount({ session: { ...running, listenOptions: options(1), sessionLanguages: ['vi', 'en'] } })
    await ready()
    expect(t.showSubtitles.setConversation).toHaveBeenLastCalledWith([])
  })

  it('nothing is told while no session runs (an ended conversation keeps its cards)', async () => {
    const t = mount()
    await ready()
    expect(t.showSubtitles.setConversation).not.toHaveBeenCalled()
  })

  it('the same languages pushed again do not tell the board again', async () => {
    const t = mount({ session: conversation() })
    await ready()
    const calls = t.showSubtitles.setConversation.mock.calls.length
    t.pushSession({ ...conversation() })
    expect(t.showSubtitles.setConversation.mock.calls.length).toBe(calls)
  })
})

describe('a conversation draws one card per turn', () => {
  it('the language spoken, what was said, and under it the translation with its tag; the cards follow the order of the board', async () => {
    const t = mount()
    await ready()
    await push(t, board({ conversation: true, lines: [viLine(), enLine()] }))
    expect(turns()).toHaveLength(2)
    const first = turns()[0] as HTMLElement
    expect(within(first).getByText('Tiếng Việt')).toBeTruthy()
    expect(within(first).getByText('Xin chào.')).toBeTruthy()
    expect(within(first).getByText('EN')).toBeTruthy()
    expect(within(first).getByText('Hello.')).toBeTruthy()
    // source above translation
    const text = first.textContent ?? ''
    expect(text.indexOf('Xin chào.')).toBeLessThan(text.indexOf('Hello.'))
    expect(((turns()[1] as HTMLElement).textContent ?? '').includes('How are you?')).toBe(true)
  })

  it('both lines are shown whatever the one-way setting "show the source line" says', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok' as const, view: settings({ showSourceLine: false }) }) })
    await ready()
    await act(async () => undefined)
    await push(t, board({ conversation: true, lines: [viLine()] }))
    expect(within(turns()[0] as HTMLElement).getByText('Xin chào.')).toBeTruthy()
    expect(within(turns()[0] as HTMLElement).getByText('Hello.')).toBeTruthy()
  })

  it('a turn with no translation yet is its source alone: no empty row, no placeholder', async () => {
    const t = mount()
    await ready()
    await push(t, board({ conversation: true, lines: [viLine({ translationRows: [] })] }))
    const card = turns()[0] as HTMLElement
    expect(card.querySelectorAll('p')).toHaveLength(1)
    expect(card.textContent).not.toContain('EN')
  })

  it('three languages: the card holds N-1 translation rows, each with its tag, and a language keeps the same colour slot in every card', async () => {
    const t = mount()
    await ready()
    const rows = [
      { lang: 'en', label: 'Tiếng Anh', tag: 'EN', text: 'Hello.', order: 1 },
      { lang: 'fr', label: 'Tiếng Pháp', tag: 'FR', text: 'Bonjour.', order: 2 },
    ]
    const second = enLine({ translationRows: [{ lang: 'vi', label: 'Tiếng Việt', tag: 'VI', text: 'Chào.', order: 0 }, { lang: 'fr', label: 'Tiếng Pháp', tag: 'FR', text: 'Salut.', order: 2 }] })
    await push(t, board({ conversation: true, lines: [viLine({ translationRows: rows }), second] }))
    const first = turns()[0] as HTMLElement
    expect(first.querySelectorAll('[data-lang-slot]')).toHaveLength(2)
    const slotOf = (card: HTMLElement, tag: string) => Array.from(card.querySelectorAll('[data-lang-slot]')).find((p) => p.textContent?.startsWith(tag))?.getAttribute('data-lang-slot')
    expect(slotOf(first, 'EN')).not.toBe(slotOf(first, 'FR'))
    expect(slotOf(first, 'FR')).toBe(slotOf(turns()[1] as HTMLElement, 'FR'))
  })

  it('a card whose source is not final is hidden from assistive technology; the settled sentence is read once in the log, with who spoke and each translation', async () => {
    const t = mount()
    await ready()
    await push(t, board({ conversation: true, lines: [viLine(), enLine({ sourceFinal: false, sourceStable: 'How', sourceTentative: ' are', translationRows: [] })] }))
    const log = screen.getByRole('log', { name: 'Câu đã chốt' })
    expect(log.textContent).toContain('Tiếng Việt: Xin chào.')
    expect(log.textContent).toContain('Tiếng Anh: Hello.')
    expect(log.textContent).not.toContain('How')
    for (const card of turns()) expect(card.getAttribute('aria-hidden')).toBe('true')
  })

  it('a one-way board stays as it was: lines, no cards', async () => {
    const t = mount()
    await ready()
    await push(t, board({ conversation: false, lines: [line()] }))
    expect(turns()).toHaveLength(0)
    expect(screen.getAllByText('Xin chào.').length).toBeGreaterThan(0)
  })
})

describe('the buttons of the language heard are at the top of the Subtitles panel', () => {
  // U-014: the language buttons moved from the subtitle panel to the collapsed strip of the running session, above the panel.
  it('in the collapsed strip of the running session (above the panel), every language has its button, the heard one pressed', async () => {
    mount({ session: conversation() })
    await ready()
    const group = screen.getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    const strip = screen.getByRole('group', { name: 'Phiên đang chạy' })
    expect(strip.contains(group)).toBe(true)
    expect(panel().contains(group)).toBe(false)
    expect(group.compareDocumentPosition(panel()) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    const buttons = within(group).getAllByRole('button')
    expect(buttons.length).toBe(conversation().listenOptions.length)
    expect(buttons.filter((b) => b.getAttribute('aria-pressed') === 'true').length).toBe(1)
  })

  it('the language heard is named in words and pressed in the buttons', async () => {
    mount({ session: conversation() })
    await ready()
    const strip = screen.getByRole('group', { name: 'Phiên đang chạy' })
    expect(within(strip).getByText('Đang nghe: Tiếng Việt.')).toBeTruthy()
    expect(within(strip).getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('true')
  })

  it('not shown with one language, or when no session runs', async () => {
    mount({ session: { ...running, listenOptions: options(1) } })
    await ready()
    expect(screen.queryByRole('group', { name: 'Ngôn ngữ đang nghe' })).toBeNull()
    cleanup()
    mount()
    await ready()
    expect(screen.queryByRole('group', { name: 'Ngôn ngữ đang nghe' })).toBeNull()
  })
})

describe('a one-way board is the board of v1', () => {
  it('the new fields of a line (rows, who spoke) change nothing in what a one-way board draws', async () => {
    const t = mount()
    await ready()
    const plain = line({ spokenLabel: null, translationRows: [] })
    await push(t, board({ conversation: false, lines: [plain] }))
    const without = panel().innerHTML
    await push(t, board({ conversation: false, lines: [line({ spokenLabel: 'Tiếng Việt', translationRows: [{ lang: 'en', label: 'Tiếng Anh', tag: 'EN', text: 'Hello.', order: 1 }] })] }))
    expect(panel().innerHTML).toBe(without)
    expect(without).toContain('Xin chào.')
    expect(without).toContain('Hello.')
    expect(without).not.toContain('data-turn')
  })
})
