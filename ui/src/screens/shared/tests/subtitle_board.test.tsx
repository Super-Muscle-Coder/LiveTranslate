// U-006e Việc 3.6: a session of thousands of sentences redraws only the sentence that changed.
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type * as Kit from '../../../kit'
import type { SubtitleBoardView, SubtitleLineView } from '../../../logic/workflows/show_subtitles/routers'
import { testInterfaceText } from '../../../tests/interface_text_support'
import { ScreenSettingsContext } from '../../layer_settings'
import { LogicContext } from '../../logic_context'
import type { LogicRouters } from '../../logic_context'
import { SCREEN_SETTINGS } from '../../pages/session/tests/support'
import { HEAVY_TEST_TIMEOUT_MS } from '../../../tests/heavy_test_timeout'
import { SubtitleBoard } from '../SubtitleBoard'

const drawn = vi.hoisted(() => ({ count: 0 }))

vi.mock('../../../kit', async (importOriginal) => {
  const kit = await importOriginal<typeof Kit>()
  return {
    ...kit,
    // the real line, counted every time React draws it
    SubtitleLine: (props: Parameters<typeof kit.SubtitleLine>[0]) => {
      drawn.count += 1
      return kit.SubtitleLine(props)
    },
  }
})

afterEach(cleanup)

const DISPLAY = { fontScale: 1, theme: 'system', showSourceLine: true } as const

const lineOf = (i: number, over: Partial<SubtitleLineView> = {}): SubtitleLineView => ({
  key: `s:${i}`,
  sourceStable: `câu ${i}`,
  sourceTentative: '',
  sourceFinal: true,
  translation: `sentence ${i}`,
  sourceLang: 'vi',
  translationLang: 'en',
  startMs: i * 1000,
  languageLabel: null,
  spokenLabel: 'Tiếng Việt',
  translationRows: [{ lang: 'en', label: 'Tiếng Anh', tag: 'EN', text: `sentence ${i}`, order: 1 }],
  ...over,
})

const boardOf = (lines: SubtitleLineView[]): SubtitleBoardView => ({
  lines,
  conversation: false,
  phase: 'running',
  phaseText: 'Đang nghe',
  noticeText: null,
  noticeSeverity: null,
  noticeGuide: null,
  micTrouble: null,
  speechCount: 0,
  lowQuality: null,
  paintTarget: null,
})

const mount = (board: SubtitleBoardView) =>
  render(
    <LogicContext.Provider value={{ interfaceText: testInterfaceText() } as unknown as LogicRouters}><ScreenSettingsContext.Provider value={SCREEN_SETTINGS}>
      <SubtitleBoard board={board} display={DISPLAY} />
    </ScreenSettingsContext.Provider></LogicContext.Provider>,
  )
const update = (utils: ReturnType<typeof mount>, board: SubtitleBoardView) =>
  utils.rerender(
    <LogicContext.Provider value={{ interfaceText: testInterfaceText() } as unknown as LogicRouters}><ScreenSettingsContext.Provider value={SCREEN_SETTINGS}>
      <SubtitleBoard board={board} display={DISPLAY} />
    </ScreenSettingsContext.Provider></LogicContext.Provider>,
  )

describe('only the line that changed is drawn again', () => {
  it('a tentative update of the newest line of 500 draws that line (and the one that stops being "current"), not the other 498', () => {
    const lines = Array.from({ length: 500 }, (_v, i) => lineOf(i + 1))
    const utils = mount(boardOf(lines))
    expect(drawn.count).toBe(500)
    drawn.count = 0
    // the logic tier keeps the same objects for lines that did not change and makes a new one for the line that did
    const next = [...lines.slice(0, 499), lineOf(500, { sourceFinal: false, sourceStable: 'câu ', sourceTentative: 'năm trăm' })]
    update(utils, boardOf(next))
    expect(drawn.count).toBeLessThanOrEqual(2)
    expect(drawn.count).toBeGreaterThanOrEqual(1)
  })

  it('five tentative updates a second for a while do not grow the work with the length of the session', () => {
    const lines = Array.from({ length: 3000 }, (_v, i) => lineOf(i + 1))
    const utils = mount(boardOf(lines))
    drawn.count = 0
    let current = lines
    for (let step = 1; step <= 25; step += 1) {
      current = [...current.slice(0, 2999), lineOf(3000, { sourceFinal: false, sourceStable: '', sourceTentative: `chữ tạm ${step}` })]
      update(utils, boardOf(current))
    }
    expect(drawn.count).toBeLessThanOrEqual(25 + 2) // one line per update (plus the first change of the previous one)
  }, HEAVY_TEST_TIMEOUT_MS)

  it('a new line draws itself and the line before it (which stops being "current"), nothing else', () => {
    const lines = Array.from({ length: 200 }, (_v, i) => lineOf(i + 1))
    const utils = mount(boardOf(lines))
    drawn.count = 0
    update(utils, boardOf([...lines, lineOf(201)]))
    expect(drawn.count).toBe(2)
  })

  it('a change of the setting that shows the source line draws every line once (it concerns all of them)', () => {
    const lines = Array.from({ length: 50 }, (_v, i) => lineOf(i + 1))
    const utils = mount(boardOf(lines))
    drawn.count = 0
    utils.rerender(
      <LogicContext.Provider value={{ interfaceText: testInterfaceText() } as unknown as LogicRouters}><ScreenSettingsContext.Provider value={SCREEN_SETTINGS}>
        <SubtitleBoard board={boardOf(lines)} display={{ ...DISPLAY, showSourceLine: false }} />
      </ScreenSettingsContext.Provider></LogicContext.Provider>,
    )
    expect(drawn.count).toBe(50)
  })
})
