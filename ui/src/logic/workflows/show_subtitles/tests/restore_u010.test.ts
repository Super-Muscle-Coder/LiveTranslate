// U-010: after a page reload with no running session, the board kind follows the saved choice and the text on the board.
// Same builder as timeline_read.test.ts (a transcript stands for the text read when the page loaded again).
import { describe, expect, it } from 'vitest'
import type { FrameItem, FrameTranscript, StreamFrame } from '../../../shared/frames'
import { MESSAGES, SESSION_ID } from '../../../shared/tests/fakes'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesRouters } from '../routers'
import { createShowSubtitlesServices } from '../services'
import { inertResources } from './support'

function build(items: Array<Partial<FrameItem>>) {
  const inert = inertResources()
  const adapters = createShowSubtitlesAdapters({ frames: { subscribe: () => () => undefined }, acknowledger: { acknowledge: () => true }, ...inert })
  const routers = createShowSubtitlesRouters(createShowSubtitlesServices(adapters, CFG, MESSAGES), new RegExp(CFG.sessionIdPattern), new RegExp(CFG.languageCodePattern))
  const views: SubtitleBoardView[] = []
  routers.subscribe((v) => views.push(v))
  const messages: StreamFrame[] = items.map((over, i) => ({
    seq: i + 1,
    channel: 'subtitle',
    engine_wall_ms: 1,
    subtitle: { session_id: SESSION_ID, lane_id: 1, kind: 'source_final', segment_id: i + 1, language: 'vi', text: 'x', stable_prefix_chars: null, stream_ms: i * 1000, ...over },
    notice: null,
  }))
  const t: FrameTranscript = { session_id: SESSION_ID, last_seq: items.length, truncated: false, messages }
  inert.sendTranscript(t)
  return { routers, last: () => views[views.length - 1] as SubtitleBoardView }
}

const viEn = [{ language: 'vi' }, { language: 'en', lane_id: 2 }]

describe('U-010 restoreConversation', () => {
  it('(i) conversation saved, languages spoken are in the list: the board draws cards', () => {
    const t = build(viEn)
    expect(t.last().conversation).toBe(false)
    t.routers.restoreConversation('conversation', ['vi', 'en'])
    expect(t.last().conversation).toBe(true)
  })

  it('(ii) one-way saved: the plain board', () => {
    const t = build(viEn)
    t.routers.restoreConversation('one_way', ['vi', 'en'])
    expect(t.last().conversation).toBe(false)
  })

  it('(iii) settings unreadable (null): the plain board, even when it was a conversation board before', () => {
    const t = build(viEn)
    t.routers.setConversation(['vi', 'en'])
    t.routers.restoreConversation(null, [])
    expect(t.last().conversation).toBe(false)
  })

  it('(iv) a language spoken on the board is outside the saved list: the plain board', () => {
    const t = build([{ language: 'vi' }, { language: 'fr', lane_id: 2 }])
    t.routers.restoreConversation('conversation', ['vi', 'en'])
    expect(t.last().conversation).toBe(false)
  })

  it('a board with no text is never a conversation board', () => {
    const t = build([])
    t.routers.restoreConversation('conversation', ['vi', 'en'])
    expect(t.last().conversation).toBe(false)
  })

  it('a conversation of two languages in which only one was spoken is still cards (the saved list holds it)', () => {
    const t = build([{ language: 'vi' }])
    t.routers.restoreConversation('conversation', ['vi', 'en'])
    expect(t.last().conversation).toBe(true)
  })

  it('a code that is not a language code is rejected', () => {
    const t = build(viEn)
    expect(t.routers.restoreConversation('conversation', ['English']).kind).toBe('rejected')
  })
})
