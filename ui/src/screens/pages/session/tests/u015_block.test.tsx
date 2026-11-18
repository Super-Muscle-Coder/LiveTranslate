// U-015 (replaces the U-014 collapse tests): the settings block of the session is ONE tree with two states, the strip of a running session is
// exactly one row, there is no arrow and no "Đang nghe" sentence, and the choreography between the states follows the plan (D-G).
// Whether it is compact comes from the session state of the engine, never from a variable of the page.
import { readFileSync } from 'node:fs'
import { act, cleanup, fireEvent, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ListenOptionView, SessionView } from '../../../../logic/workflows/choose_session/routers'
import { SessionPage } from '../SessionPage'
import { pairSummary } from '../language_summary'
import { board, frame, idle, mountPage, running, setupView, stubFrames, sys } from './support'
import type { MountOptions } from './support'

// --- the motion tokens, read from tokens.css itself, and a recording stand-in for Element.animate ---------------------------------------------
const TOKENS = new Map<string, string>()
for (const m of readFileSync('src/kit/tokens/tokens.css', 'utf8').matchAll(/--base-morph-([a-z-]+):\s*([^;]+);/g)) {
  const name = m[1] as string
  const value = (m[2] as string).trim()
  const alias = name === 'ease' ? '--ease-morph' : name === 'lift' || name === 'enter-shift' ? `--distance-morph-${name}` : `--duration-morph-${name}`
  TOKENS.set(alias, value)
}
const ms = (alias: string): number => Number.parseFloat(TOKENS.get(alias) ?? 'NaN')

type Played = { target: HTMLElement; keyframes: Keyframe[]; delay: number; duration: number; cancel: ReturnType<typeof vi.fn> }
let played: Played[] = []
let slotLeft: Record<string, [number, number]> = {}
let lineCount = 1

function installMotion(reduced = false) {
  played = []
  lineCount = 1
  const realComputed = window.getComputedStyle.bind(window)
  vi.stubGlobal('getComputedStyle', (el: Element, pseudo?: string | null) => {
    const real = realComputed(el, pseudo)
    return new Proxy(real, {
      get(target, prop) {
        if (prop === 'getPropertyValue') return (name: string) => (name.startsWith('--') ? (TOKENS.get(name) ?? '') : target.getPropertyValue(name))
        const value = Reflect.get(target, prop) as unknown
        return typeof value === 'function' ? (value as (...a: unknown[]) => unknown).bind(target) : value
      },
    })
  })
  vi.stubGlobal('matchMedia', (query: string) => ({ matches: reduced && query.includes('reduce'), media: query, addEventListener: () => undefined, removeEventListener: () => undefined, addListener: () => undefined, removeListener: () => undefined }))
  Element.prototype.animate = vi.fn(function (this: HTMLElement, keyframes: Keyframe[], options: KeyframeAnimationOptions) {
    const entry: Played = { target: this, keyframes, delay: Number(options.delay ?? 0), duration: Number(options.duration ?? 0), cancel: vi.fn() }
    played.push(entry)
    return { cancel: entry.cancel, finished: Promise.resolve() } as unknown as Animation
  }) as never
  // where the three parts that stay are: the layout of each state puts them somewhere else
  slotLeft = { device: [10, 10], meter: [400, 300], end: [800, 520] }
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
    const slot = (this as HTMLElement).dataset?.slot
    const block = this.closest('[data-layout]')
    const compact = block?.getAttribute('data-layout') === 'compact'
    // the cluster (the parent of the microphone's place) is one line high; the microphone is 255 px wide when compact, 437 px in the form
    if (block !== null && this.querySelector(':scope > [data-slot="device"]') !== null) return new DOMRect(0, 0, 800, lineCount * 44)
    const pair = slot !== undefined ? slotLeft[slot] : undefined
    if (pair === undefined || block === null) return new DOMRect(0, 0, 0, 0)
    return new DOMRect(compact ? pair[1] : pair[0], 0, slot === 'device' ? (compact ? 255 : 437) : 10, 44)
  })
}

beforeEach(() => {
  stubFrames()
  installMotion()
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  delete (Element.prototype as { animate?: unknown }).animate
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const strip = () => screen.queryByRole('group', { name: 'Phiên đang chạy' })
const layout = () => (document.querySelector('[data-compact-bar]') as HTMLElement).dataset.layout
const startButton = () => screen.queryByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement | null
const stopButton = () => screen.getByRole('button', { name: 'Dừng' }) as HTMLButtonElement
const meterNode = () => document.querySelector('[data-mode="activity"], [data-mode="fill"]') as HTMLElement
const foldInner = () => document.querySelector('[data-fold-inner]') as HTMLElement
const press = async (el: HTMLElement) => {
  await act(async () => {
    fireEvent.click(el)
  })
}
const on = (selector: string) => played.filter((p) => p.target.matches(selector))

const options = (): ListenOptionView[] => [
  { laneId: 1, language: 'vi', label: 'Tiếng Việt', ready: true, listening: true },
  { laneId: 2, language: 'en', label: 'Tiếng Anh', ready: true, listening: false },
  { laneId: 3, language: 'ru', label: 'Tiếng Nga', ready: true, listening: false },
]
const oneWayRunning: SessionView = { ...running, sessionLanguages: ['vi', 'en'] }
const conversationRunning: SessionView = { ...running, runningText: 'Đang chạy: hội thoại', listenOptions: options(), listeningText: 'Đang nghe: Tiếng Việt.', sessionLanguages: ['vi', 'en', 'ru'] }

describe('A: one tree', () => {
  it('the microphone, the bars and the Start / Stop button are the very same elements before and after Start, and after Stop', async () => {
    const t = mount()
    await ready()
    const mic = screen.getByLabelText('Chọn micro')
    const button = startButton() as HTMLButtonElement
    const bars = meterNode()
    await press(button)
    t.pushSession(oneWayRunning)
    expect(layout()).toBe('compact')
    expect(screen.getByLabelText('Chọn micro')).toBe(mic)
    expect(stopButton()).toBe(button)
    expect(meterNode()).toBe(bars)
    t.pushSession(idle)
    await frame()
    expect(layout()).toBe('expanded')
    expect(screen.getByLabelText('Chọn micro')).toBe(mic)
    expect(startButton()).toBe(button)
    expect(meterNode()).toBe(bars)
  })

  it('the block is not two branches: the open form is in the tree while compact (folded and inert), not drawn from nothing when it opens', async () => {
    mount({ session: oneWayRunning })
    await ready()
    expect(foldInner().hasAttribute('inert')).toBe(true)
    expect(foldInner().querySelector('[role="radiogroup"]')).not.toBeNull()
    expect(foldInner().querySelector('button[aria-label="Hội thoại"], [role="radio"]')).not.toBeNull()
  })
})

describe('Start, and the end of a session', () => {
  it('a Start that succeeds makes the block compact; the focus goes to Stop at once', async () => {
    const t = mount()
    await ready()
    expect(strip()).toBeNull()
    expect(layout()).toBe('expanded')
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(strip()).not.toBeNull()
    expect(startButton()).toBeNull()
    expect(document.activeElement).toBe(stopButton())
  })

  it('a Start that is refused leaves the block open and plays nothing', async () => {
    mount({ fakes: { start: vi.fn(async () => sys('ERR_MIC_BUSY', 'Micro đang bận.')) } })
    await ready()
    await press(startButton() as HTMLButtonElement)
    expect(strip()).toBeNull()
    expect(layout()).toBe('expanded')
    expect(played).toEqual([])
  })

  const reasons: [string, ReturnType<typeof board> | null][] = [
    ['Stop pressed', null],
    ['the microphone is lost', board({ phase: 'ended', lines: [], noticeText: 'Mất micro.', noticeSeverity: 'problem' })],
    ['the audio source ended', board({ phase: 'ended', lines: [], noticeText: 'Phiên đã dừng vì nguồn âm thanh kết thúc.', noticeSeverity: 'warning' })],
    ['an engine error', board({ phase: 'ended', lines: [], noticeText: 'Phiên đã dừng vì có lỗi.', noticeSeverity: 'problem' })],
    ['stopped from another window', null],
  ]
  for (const [reason, ended] of reasons) {
    it(`E: the block opens again, with the same motion, when the session ends: ${reason}`, async () => {
      const t = mount({ session: oneWayRunning })
      await ready()
      expect(strip()).not.toBeNull()
      played = []
      if (reason === 'Stop pressed') await press(stopButton())
      if (ended !== null) t.push(ended)
      t.pushSession(idle)
      await frame()
      expect(strip()).toBeNull()
      expect(layout()).toBe('expanded')
      expect(startButton()).not.toBeNull()
      expect((screen.getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(false)
      expect(foldInner().hasAttribute('inert')).toBe(false)
      expect(on('[data-fold]').length).toBe(1) // the fold opens by its own animation whatever the reason
      // the reason that is there is told beside the open settings (a plain Stop has none)
      if (ended?.noticeText != null) expect(screen.getByText(ended.noticeText)).toBeTruthy()
    })
  }
})

describe('B: the compact row is one row', () => {
  it('one way: the microphone (locked), the bars, the pair built from the codes, Stop; no sentence, no arrow, no language buttons', async () => {
    mount({ session: oneWayRunning })
    await ready()
    const bar = strip() as HTMLElement
    expect((within(bar).getByLabelText('Chọn micro') as HTMLButtonElement).disabled).toBe(true)
    expect(within(bar).getByText(pairSummary(['vi', 'en']))).toBeTruthy()
    expect(bar.querySelector('[data-mode="activity"], [data-mode="fill"]')).not.toBeNull()
    expect(within(bar).getByRole('button', { name: 'Dừng' })).toBeTruthy()
    expect(within(bar).queryByRole('group', { name: 'Ngôn ngữ đang nghe' })).toBeNull()
    expect(screen.queryByRole('button', { name: /cấu hình phiên/ })).toBeNull()
    expect(document.body.textContent ?? '').not.toMatch(/Đang nghe: /)
  })

  it('conversation: the microphone, the bars, a button for each language, Stop LAST in the row; the pair is not drawn; no "Đang nghe" sentence', async () => {
    mount({ session: conversationRunning })
    await ready()
    const bar = strip() as HTMLElement
    const group = within(bar).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    expect(within(group).getAllByRole('button').length).toBe(3)
    const stop = within(bar).getByRole('button', { name: 'Dừng' })
    expect(bar.lastElementChild?.contains(stop)).toBe(true)
    expect(within(bar).queryByText(pairSummary(['vi', 'en']))).toBeNull()
    expect(screen.queryByText('Đang nghe: Tiếng Việt.')).toBeNull()
    expect(document.body.textContent ?? '').not.toMatch(/Đang nghe: Tiếng Việt\.\s*Đang nghe/)
  })

  it('the lane buttons of the row change the language heard and show the one heard; Space goes round, 1-9 choose', async () => {
    const t = mount({ session: conversationRunning })
    await ready()
    const group = within(strip() as HTMLElement).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    expect(within(group).getByRole('button', { name: 'Nghe Tiếng Việt' }).getAttribute('aria-pressed')).toBe('true')
    await press(within(group).getByRole('button', { name: 'Nghe Tiếng Anh' }))
    expect(t.chooseSession.pressLane).toHaveBeenCalledWith(2)
    t.pushSession({ ...conversationRunning, listenOptions: options().map((o) => ({ ...o, listening: o.laneId === 2 })) })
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

  it('a refusal to change the language is told UNDER the row, not inside it', async () => {
    const t = mount({ session: conversationRunning })
    await ready()
    t.chooseSession.pressLane.mockResolvedValueOnce({ kind: 'rejected', origin: 'system', code: 'ERR_CONFLICT', message: 'Ngôn ngữ này chưa sẵn sàng.', fieldErrors: {} } as never)
    const bar = strip() as HTMLElement
    await press(within(bar).getByRole('button', { name: 'Nghe Tiếng Anh' }))
    const notice = screen.getByText('Ngôn ngữ này chưa sẵn sàng.')
    expect(bar.contains(notice)).toBe(false)
    expect(bar.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('the part of the strip never shrinks: its parts are given the no-shrink rule in the style of the bar', () => {
    // jsdom has no layout: that the parts keep their size is shown by the pictures of the capture (results/ui/u015_*); here only that the rule is written
    const css = readFileSync('src/kit/components/CompactBar/CompactBar.module.css', 'utf8')
    expect(css).toMatch(/\.slot\s*\{[^}]*flex:\s*0 0 auto/)
    expect(css).toMatch(/\.end\s*\{[^}]*flex:\s*0 0 auto/)
  })
})

describe('C: nothing opens the running settings by hand', () => {
  it('there is no arrow, no peek, at any time of a session', async () => {
    const t = mount({ session: conversationRunning })
    await ready()
    t.push(board({ noticeText: 'Máy xử lý không kịp.', noticeSeverity: 'warning' }))
    await frame()
    expect(screen.queryByRole('button', { name: /cấu hình phiên/ })).toBeNull()
    expect(layout()).toBe('compact')
    expect(foldInner().hasAttribute('inert')).toBe(true)
  })
})

describe('G: no motion', () => {
  it('a page loaded in the middle of a session is compact from the first paint: nothing is played, the open form is never drawn as a form', async () => {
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
    expect(played).toEqual([])
  })

  it('prefers-reduced-motion: the state changes at once, no animation is started (Start and Stop)', async () => {
    cleanup()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    installMotion(true)
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(layout()).toBe('compact')
    t.pushSession(idle)
    await frame()
    expect(layout()).toBe('expanded')
    expect(played).toEqual([])
  })
})

describe('D: the choreography of Start (overlapping phases, tokens only)', () => {
  const start = async (session: SessionView) => {
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    played = []
    t.pushSession(session)
    return t
  }

  it('rows and the two buttons fade first, the three parts slide, the new part comes in, the fold closes last; every number is a token', async () => {
    await start(oneWayRunning)
    const rows = played.filter((p) => p.target.parentElement?.matches('[data-fold-content] > *'))
    expect(rows).toHaveLength(2)
    for (const row of rows) {
      expect(row.delay).toBe(0)
      expect(row.duration).toBe(ms('--duration-morph-fade'))
    }
    const extra = on('[data-slot="extra"]')
    expect(extra).toHaveLength(2)
    for (const e of extra) expect([e.delay, e.duration]).toEqual([0, ms('--duration-morph-fade')])
    const slides = on('[data-slot="device"], [data-slot="meter"], [data-slot="end"]').filter((p) => String(p.keyframes[0]?.transform ?? '').startsWith('translate('))
    expect(slides.map((s) => s.target.dataset.slot).sort()).toEqual(['end', 'meter'])
    for (const s of slides) expect([s.delay, s.duration]).toEqual([0, ms('--duration-morph-slide')])
    expect(slides.find((s) => s.target.dataset.slot === 'end')?.keyframes[0]?.transform).toBe('translate(280px, 0px)') // 800 -> 520
    const enter = on('[data-slot="enter"]')
    expect(enter).toHaveLength(2) // the pair of languages and the clock, one after the other
    expect([enter[0]?.delay, enter[0]?.duration]).toEqual([ms('--duration-morph-enter-delay'), ms('--duration-morph-enter')])
    expect(enter[1]?.delay).toBe(ms('--duration-morph-enter-delay') + ms('--duration-morph-enter-stagger'))
    // they come in from the left, never from beyond the right edge
    expect(enter[0]?.keyframes[0]?.transform).toBe('translateX(calc(var(--distance-morph-enter-shift) * -1))')
    const fold = on('[data-fold]')
    expect(fold).toHaveLength(1)
    expect([fold[0]?.delay, fold[0]?.duration]).toEqual([ms('--duration-morph-fold-delay'), ms('--duration-morph-fold')])
    expect(fold[0]?.keyframes).toEqual([{ gridTemplateRows: '1fr' }, { gridTemplateRows: '0fr' }])
    // the order in time: fade ends before the fold ends; the fold is the last to end
    const end = (p: Played) => p.delay + p.duration
    expect(Math.max(...played.map(end))).toBe(end(fold[0] as Played))
    // only transform, opacity (and visibility held for the fade) and the one grid-template-rows are animated
    const props = new Set(played.flatMap((p) => p.keyframes.flatMap((k) => Object.keys(k))))
    // Start: transform and opacity (visibility held for the fade) and the one grid-template-rows; no width, no clip
    expect([...props].sort()).toEqual(['gridTemplateRows', 'opacity', 'transform', 'visibility'])
  })

  it('the one Start button turns into Stop in place: its glyph and word fade in over the fade token; it is not replaced', async () => {
    const t = mount()
    await ready()
    const button = startButton() as HTMLButtonElement
    await press(button)
    played = []
    t.pushSession(oneWayRunning)
    const morph = played.filter((p) => p.target.parentElement === button)
    expect(morph.length).toBe(2)
    for (const m of morph) expect([m.delay, m.duration]).toEqual([0, ms('--duration-morph-fade')])
    expect(stopButton()).toBe(button)
  })

  it('the language buttons come in one after the other, a token step apart', async () => {
    await start(conversationRunning)
    const buttons = played.filter((p) => p.target.matches('[data-choice-toggles] > button'))
    expect(buttons.map((b) => b.delay)).toEqual([0, 1, 2].map((i) => ms('--duration-morph-enter-delay') + i * ms('--duration-morph-enter-stagger')))
  })

  it('the numbers are the plan numbers (±20 % is allowed after the capture; the final ones are in the report)', () => {
    expect(ms('--duration-morph-slide')).toBeGreaterThanOrEqual(240 * 0.8)
    expect(ms('--duration-morph-slide')).toBeLessThanOrEqual(240 * 1.2)
    expect(ms('--duration-morph-fold-delay') + ms('--duration-morph-fold')).toBeLessThanOrEqual(380 * 1.2)
    expect(TOKENS.get('--ease-morph')).toBe('cubic-bezier(0.2, 0, 0, 1)')
  })
})

describe('E: the choreography of Stop (shorter, top to bottom)', () => {
  it('the fold opens first, the rows fade in one after the other, the two buttons later, the parts slide back; the reason comes last', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    played = []
    t.push(board({ phase: 'ended', lines: [], noticeText: 'Phiên đã dừng vì có lỗi.', noticeSeverity: 'problem' }))
    await frame()
    played = []
    t.pushSession(idle)
    await frame()
    const fold = on('[data-fold]')[0] as Played
    expect([fold.delay, fold.duration]).toEqual([0, ms('--duration-morph-open-fold')])
    expect(fold.keyframes).toEqual([{ gridTemplateRows: '0fr' }, { gridTemplateRows: '1fr' }])
    const rows = played.filter((p) => p.target.parentElement?.matches('[data-fold-content] > *'))
    expect(rows.map((r) => r.delay)).toEqual([ms('--duration-morph-open-row-delay'), ms('--duration-morph-open-row-delay') + ms('--duration-morph-open-row-step')])
    const extras = on('[data-slot="extra"]')
    expect(extras.map((e) => e.delay)).toEqual([ms('--duration-morph-open-extras-delay'), ms('--duration-morph-open-extras-delay')])
    const slides = on('[data-slot="device"], [data-slot="meter"], [data-slot="end"]').filter((p) => String(p.keyframes[0]?.transform ?? '').startsWith('translate('))
    for (const s of slides) expect(s.duration).toBe(ms('--duration-morph-open-slide'))
    const after = on('[data-after]')
    expect(after).toHaveLength(1)
    expect(after[0]?.delay).toBe(ms('--duration-morph-after-delay'))
    const last = (p: Played) => p.delay + p.duration
    expect(last(after[0] as Played)).toBeGreaterThanOrEqual(Math.max(...played.filter((p) => p !== after[0]).map(last)))
    // shorter than Start
    expect(Math.max(...played.map(last))).toBeLessThan(ms('--duration-morph-fold-delay') + ms('--duration-morph-fold'))
  })

  it('a plain Stop has no reason to tell: nothing is played on the notices', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    played = []
    t.pushSession(idle)
    await frame()
    expect(on('[data-after]')).toHaveLength(0)
  })
})

describe('F: a change in the middle of the motion', () => {
  it('Stop while the block is closing: the running motions are cancelled and the new ones start from where the parts are (nothing waits)', async () => {
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    played = []
    t.pushSession(oneWayRunning)
    const first = [...played]
    expect(first.length).toBeGreaterThan(0)
    for (const p of first) expect(p.cancel).not.toHaveBeenCalled()
    t.pushSession(idle) // before any of it has finished
    await frame()
    for (const p of first) expect(p.cancel).toHaveBeenCalled()
    expect(layout()).toBe('expanded')
    expect(startButton()).not.toBeNull()
    // the new motion exists and is not stacked on the old one
    expect(played.length).toBeGreaterThan(first.length)
  })

  it('Start while the block is opening: the same', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    played = []
    t.pushSession(idle)
    await frame()
    const first = [...played]
    t.pushSession(oneWayRunning)
    for (const p of first) expect(p.cancel).toHaveBeenCalled()
    expect(layout()).toBe('compact')
  })

  it('the focus is on Stop the moment the session runs, whatever the motion is doing', async () => {
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(document.activeElement).toBe(stopButton())
    expect(played.length).toBeGreaterThan(0)
  })
})

const BAR = () => document.querySelector('[data-compact-bar]') as HTMLElement

describe('items 2 and 3 of the note of 18/11: the bars take the rest of the row, nothing passes over anything', () => {
  it('Start (third note): no part changes its real width while it moves: no width animation, no clip, only transform and opacity', async () => {
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    played = []
    t.pushSession(oneWayRunning)
    const keys = new Set(played.flatMap((p) => p.keyframes.flatMap((k) => Object.keys(k))))
    for (const forbidden of ['flexBasis', 'flexGrow', 'width', 'inlineSize', 'clipPath', 'scale'] as const) expect(keys.has(forbidden)).toBe(false)
    expect(on('[data-slot="device"]').filter((p) => p.keyframes.some((k) => 'flexBasis' in k))).toHaveLength(0)
    // the bars (the parts that slide) are moved by transform: from where they were to where they are
    expect(on('[data-slot="meter"]').every((p) => p.keyframes.every((k) => Object.keys(k).every((key) => key === 'transform')))).toBe(true)
    expect(BAR().hasAttribute('data-hold')).toBe(false)
  })

  it('Stop: the microphone grows from the width of its name to the width of the form by its own width (flex-basis), the row is held on one line meanwhile', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    played = []
    t.pushSession(idle)
    const grow = on('[data-slot="device"]').filter((p) => p.keyframes.some((k) => 'flexBasis' in k))
    expect(grow).toHaveLength(1)
    expect(grow[0]?.keyframes).toEqual([
      { flexGrow: 0, flexShrink: 0, flexBasis: '255px' },
      { flexGrow: 0, flexShrink: 0, flexBasis: '437px' },
    ])
    expect(grow[0]?.duration).toBe(ms('--duration-morph-open-slide'))
    expect(BAR().dataset.hold).toBe('true')
    // the hold is let go when the motion is over
    await act(async () => {
      await Promise.resolve()
    })
    expect(BAR().dataset.hold).toBeUndefined()
  })

  it('Stop in a window too narrow for one line: the row is not held (it wraps as it always does)', async () => {
    const t = mount({ session: oneWayRunning })
    await ready()
    lineCount = 2
    played = []
    t.pushSession(idle)
    await frame()
    expect(BAR().dataset.hold).toBeUndefined()
  })

  it('the style (third note): two groups at the two ends; the bars are back to their old size; the right group goes down as one block; Stop ends it', () => {
    const css = readFileSync('src/kit/components/CompactBar/CompactBar.module.css', 'utf8')
    expect(css).toMatch(/\.bar \{[^}]*justify-content: space-between/)
    expect(css).toMatch(/\.right \{[^}]*flex: 0 0 auto[^}]*margin-inline-start: auto/)
    // a window narrower than the right group itself: the group wraps inside its own width instead of going past the edge of the page
    expect(css).toMatch(/\.right \{[^}]*flex-wrap: wrap[^}]*max-inline-size: 100%/)
    expect(css).toMatch(/\[data-layout='compact'\] \.bar \{[^}]*flex-wrap: wrap/)
    expect(css).toMatch(/\[data-layout='compact'\] \.slot\[data-slot='device'\] \{[^}]*flex: 0 0 auto/)
    expect(css).toMatch(/\.end \{[^}]*flex: 0 0 auto/)
    expect(css).toMatch(/\[data-hold='true'\] \.cluster \{[^}]*flex-wrap: nowrap/)
    expect(css).not.toMatch(/slot\[data-slot='meter'\]/) // the bars are no longer stretched
    const meter = readFileSync('src/kit/components/LevelMeter/LevelMeter.module.css', 'utf8')
    expect(meter).not.toMatch(/flex: 0 1 auto|size-meter-bar-min/)
  })

  it('the DOM: the left group holds the microphone and the bars, the right group the languages, the clock and Stop (in that order)', async () => {
    mount({ session: conversationRunning })
    await ready()
    const bar = strip() as HTMLElement
    const [left, right] = Array.from(bar.children) as HTMLElement[]
    expect(left?.querySelector('[data-slot="device"]')).not.toBeNull()
    expect(left?.querySelector('[data-slot="meter"]')).not.toBeNull()
    expect(left?.querySelector('[data-slot="enter"]')).toBeNull()
    const order = Array.from(right?.children ?? []).map((c) => (c as HTMLElement).dataset.slot ?? '')
    expect(order).toEqual(['enter', 'enter', 'end'])
    expect(right?.children[0]?.querySelector('[data-choice-toggles]')).not.toBeNull()
    expect(right?.children[1]?.querySelector('[data-session-clock]')).not.toBeNull()
  })
})

describe('item 1 of the note of 18/11: the page does not change width or flash a scroll bar while the block moves', () => {
  it('the scrolling region has NO permanent gutter (the two margins are equal); the gutter is kept only while moving, and only if a scroll bar was there', () => {
    const css = readFileSync('src/kit/components/AppShell/AppShell.module.css', 'utf8')
    const main = css.slice(css.indexOf('.main {'), css.indexOf('}', css.indexOf('.main {')))
    expect(main).not.toMatch(/scrollbar-gutter/)
    expect(css).toMatch(/\.main:has\(\[data-animating='true'\]\) \{[^}]*overflow-y: hidden/)
    expect(css).toMatch(/\.main:has\(\[data-animating='true'\]\[data-gutter='true'\]\) \{[^}]*scrollbar-gutter: stable/)
  })

  it('a scroll bar at the side of the page when the motion begins sets data-gutter for the length of the motion; none, none', async () => {
    const side = (width: number) =>
      vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockImplementation(function (this: HTMLElement) {
        return this.getAttribute('data-test-region') === 'true' ? width : 0
      })
    const region = (on: boolean) => {
      const el = document.querySelector('[data-compact-bar]')?.parentElement?.parentElement as HTMLElement
      el.setAttribute('data-test-region', 'true')
      el.style.overflowY = 'auto'
      Object.defineProperty(el, 'clientWidth', { configurable: true, value: on ? 985 : 1000 })
    }
    for (const bar of [true, false]) {
      cleanup()
      const t = mount()
      await ready()
      region(bar)
      side(1000)
      await press(startButton() as HTMLButtonElement)
      t.pushSession(oneWayRunning)
      expect(BAR().dataset.gutter).toBe(bar ? 'true' : undefined)
      await act(async () => {
        await Promise.resolve()
      })
      expect(BAR().dataset.gutter).toBeUndefined()
      vi.restoreAllMocks()
      installMotion()
    }
  })

  it('the block says it is animating while the motion runs and not after (the clip follows it)', async () => {
    const t = mount()
    await ready()
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(BAR().dataset.animating).toBe('true')
    await act(async () => {
      await Promise.resolve()
    })
    expect(BAR().dataset.animating).toBeUndefined()
  })

  it('a language button that waits is built exactly as one that is ready: the marker takes the place of the key hint (one place of fixed size)', async () => {
    mount({ session: { ...conversationRunning, listenOptions: options().map((o, i) => ({ ...o, ready: i === 0 })) } })
    await ready()
    const buttons = within(strip() as HTMLElement)
      .getAllByRole('button')
      .filter((b) => b.closest('[data-choice-toggles]') !== null)
    expect(buttons).toHaveLength(3)
    for (const b of buttons) {
      expect(b.querySelectorAll('[data-toggle-slot]')).toHaveLength(1)
      expect(b.children).toHaveLength(2) // the name and the one place; nothing is added when it waits
    }
    const waiting = buttons[1] as HTMLElement
    expect(waiting.textContent).toContain('◐')
    expect(waiting.querySelector('[data-toggle-slot]')?.textContent).toContain('2') // the hint is still there (hidden), so the place keeps its size
    const css = readFileSync('src/kit/components/ChoiceToggles/ChoiceToggles.module.css', 'utf8')
    expect(css).toMatch(/\.slot \{[^}]*min-inline-size: var\(--size-toggle-slot\)/)
    expect(css).toMatch(/\.hintHidden \{[^}]*visibility: hidden/)
  })
})

describe('item 3: the clock chip', () => {
  const chip = () => document.querySelector('[data-session-clock]') as HTMLElement | null

  it('it is there while a session runs (name and time), not before, not after', async () => {
    const t = mount()
    await ready()
    expect(chip()).toBeNull()
    await press(startButton() as HTMLButtonElement)
    t.pushSession(oneWayRunning)
    expect(chip()?.getAttribute('aria-label')).toBe('Thời gian phiên')
    expect(chip()?.getAttribute('role')).toBe('timer')
    expect(chip()?.getAttribute('aria-live')).toBe('off')
    t.pushSession(idle)
    await frame()
    expect(chip()).toBeNull()
  })

  it('it counts from the code of the session: the time is the time since its yyyymmddThhmmss (UTC), once a second; a page loaded later is right too', async () => {
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
    vi.setSystemTime(Date.UTC(2026, 10, 18, 9, 0, 5)) // 5 s after the start of the fake session s20261118T090000
    mount({ session: oneWayRunning })
    await act(async () => {
      await Promise.resolve()
    })
    expect(chip()?.textContent).toBe('00:00:05')
    await act(async () => {
      vi.advanceTimersByTime(1000)
    })
    expect(chip()?.textContent).toBe('00:00:06')
    await act(async () => {
      vi.advanceTimersByTime(3_600_000)
    })
    expect(chip()?.textContent).toBe('01:00:06')
    vi.useRealTimers()
  })

  it('once a second only the chip is drawn again, not the page: the strip and the board are the same elements and are not re-rendered', async () => {
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
    vi.setSystemTime(Date.UTC(2026, 10, 18, 9, 0, 0))
    mount({ session: oneWayRunning })
    await act(async () => {
      await Promise.resolve()
    })
    const mic = screen.getByLabelText('Chọn micro')
    const seen: string[] = []
    const records: MutationRecord[] = []
    const observer = new MutationObserver((list) => records.push(...list))
    observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true })
    await act(async () => {
      vi.advanceTimersByTime(3000)
    })
    await act(async () => {
      await Promise.resolve()
    })
    records.push(...observer.takeRecords())
    for (const r of records) {
      const node = r.target instanceof HTMLElement ? r.target : r.target.parentElement
      seen.push(node?.closest('[data-session-clock]') !== null ? 'chip' : 'other')
    }
    observer.disconnect()
    expect(seen.length).toBeGreaterThan(0)
    expect(new Set(seen)).toEqual(new Set(['chip']))
    expect(screen.getByLabelText('Chọn micro')).toBe(mic)
    vi.useRealTimers()
  })

  it('the interval is cleared when the session ends (nothing keeps ticking)', async () => {
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
    vi.setSystemTime(Date.UTC(2026, 10, 18, 9, 0, 0))
    const t = mount({ session: oneWayRunning })
    await act(async () => {
      await Promise.resolve()
    })
    expect(vi.getTimerCount()).toBeGreaterThan(0)
    const before = vi.getTimerCount()
    t.pushSession(idle)
    await frame()
    expect(vi.getTimerCount()).toBeLessThan(before)
    vi.useRealTimers()
  })

  it('the dot breathes, and stands still under prefers-reduced-motion; the text has vi and en', () => {
    const css = readFileSync('src/kit/components/SessionClock/SessionClock.module.css', 'utf8')
    expect(css).toMatch(/\.dot \{[^}]*animation: breathe/)
    expect(css).toMatch(/prefers-reduced-motion: reduce\) \{\s*\.dot \{\s*animation: none/)
    const vi_ = readFileSync('src/logic/shared/i18n/texts_vi.ts', 'utf8')
    const en = readFileSync('src/logic/shared/i18n/texts_en.ts', 'utf8')
    expect(vi_).toContain('"session.clock.label": "Thời gian phiên"')
    expect(en).toContain('"session.clock.label": "Session time"')
  })
})

describe('fourth note: the language buttons of the strip show the code of the language', () => {
  it('the text is the code from the data in capitals (EN, RU, VI as given) with the key hint; the full name is in the accessible name and the title', async () => {
    mount({ session: conversationRunning })
    await ready()
    const group = within(strip() as HTMLElement).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    const buttons = within(group).getAllByRole('button')
    expect(buttons.map((b) => b.querySelector('span')?.textContent)).toEqual(['VI', 'EN', 'RU'])
    expect(buttons.map((b) => b.getAttribute('aria-label'))).toEqual(['Nghe Tiếng Việt', 'Nghe Tiếng Anh', 'Nghe Tiếng Nga'])
    expect(buttons.map((b) => b.getAttribute('title'))).toEqual(['Tiếng Việt', 'Tiếng Anh', 'Tiếng Nga'])
    expect(buttons.map((b) => b.textContent)).toEqual(['VI1', 'EN2', 'RU3'])
    // the long names are not drawn
    expect(group.textContent).not.toMatch(/Tiếng/)
  })

  it('the code is taken from the language of each option, not written in the code of the page', async () => {
    mount({ session: { ...conversationRunning, listenOptions: [{ laneId: 1, language: 'de', label: 'Tiếng Đức', ready: true, listening: true }, { laneId: 2, language: 'pt-br', label: 'Tiếng Bồ Đào Nha', ready: true, listening: false }] } })
    await ready()
    const group = within(strip() as HTMLElement).getByRole('group', { name: 'Ngôn ngữ đang nghe' })
    expect(within(group).getAllByRole('button').map((b) => b.querySelector('span')?.textContent)).toEqual(['DE', 'PT-BR'])
  })

  it('a button that waits keeps the marker in the place of the key hint and says it waits in the title; aria-pressed is unchanged', async () => {
    mount({ session: { ...conversationRunning, listenOptions: options().map((o, i) => ({ ...o, ready: i === 0 })) } })
    await ready()
    const buttons = within(strip() as HTMLElement).getAllByRole('button').filter((b) => b.closest('[data-choice-toggles]') !== null)
    expect(buttons[0]?.getAttribute('aria-pressed')).toBe('true')
    expect(buttons[1]?.getAttribute('title')).not.toBe('Tiếng Anh')
    expect(buttons[1]?.getAttribute('aria-label')).toBe('Nghe Tiếng Anh')
    expect(buttons[1]?.querySelector('[data-toggle-slot]')?.textContent).toContain('◐')
    expect(buttons[1]?.querySelector('span')?.textContent).toBe('EN')
  })
})

describe('fifth note: the page fits the window; the bars are longer', () => {
  const tokens = readFileSync('src/kit/tokens/tokens.css', 'utf8')
  const rem = (name: string) => Number.parseFloat((new RegExp(`${name}:\\s*([\\d.]+)rem`).exec(tokens) as RegExpExecArray)[1] as string)

  it('the Subtitles panel fills the height that is left and scrolls inside; its least height is a named token, low enough for a window of 650 px', () => {
    const panel = readFileSync('src/kit/components/Panel/Panel.module.css', 'utf8')
    expect(panel).toMatch(/\.panel \{[^}]*flex: 1 1 var\(--size-panel-min\)[^}]*min-height: var\(--size-panel-min\)/)
    expect(panel).toMatch(/\.body \{[^}]*flex: 1 1 0[^}]*min-height: 0/)
    expect(tokens).toMatch(/--size-panel-min: var\(--base-height-panel\)/)
    // the page of the session (header 44 + the form 174 + gaps and margins ~100) leaves more than the least height in a window of 650 px:
    // 24 rem (the old least height) did not fit, 12 rem does
    expect(rem('--base-height-panel') * 16).toBeLessThanOrEqual(650 - 44 - 174 - 100)
    expect(rem('--base-height-panel')).toBeLessThan(24)
    const shell = readFileSync('src/kit/components/AppShell/AppShell.module.css', 'utf8')
    expect(shell).toMatch(/\.main \{[^}]*block-size: var\(--size-viewport-full\)[^}]*overflow-y: auto/) // the page scrolls only when even the least height does not fit
  })

  it('the bars are 30 % longer by their token (same bar and gap, same number of bars)', () => {
    expect(rem('--base-meter-bar') / 0.25).toBeCloseTo(1.3, 5)
    const meter = readFileSync('src/kit/components/LevelMeter/LevelMeter.module.css', 'utf8')
    expect(meter).toMatch(/gap: var\(--size-meter-bar\)/)
    expect(meter).toMatch(/inline-size: var\(--size-meter-bar\)/)
  })
})
