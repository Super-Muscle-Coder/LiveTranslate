// U-007b Việc 3 (D4 the shared timeline) and U-008 (the translation rows of a turn, the conversation flag, the copy of a conversation).
import { describe, expect, it } from 'vitest'
import type { FrameItem, FrameTranscript, StreamFrame } from '../../../shared/frames'
import { MESSAGES, SESSION_ID } from '../../../shared/tests/fakes'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesRouters } from '../routers'
import { createShowSubtitlesServices } from '../services'
import { inertResources } from './support'

function build() {
  const frameListeners = new Set<(f: StreamFrame) => void>()
  const inert = inertResources()
  const adapters = createShowSubtitlesAdapters({
    frames: { subscribe: (l) => (frameListeners.add(l), () => frameListeners.delete(l)) },
    acknowledger: { acknowledge: () => true },
    ...inert,
  })
  const services = createShowSubtitlesServices(adapters, CFG, MESSAGES)
  const routers = createShowSubtitlesRouters(services, new RegExp(CFG.sessionIdPattern), new RegExp(CFG.languageCodePattern))
  const views: SubtitleBoardView[] = []
  routers.subscribe((v) => views.push(v))
  const last = () => views[views.length - 1] as SubtitleBoardView
  let seq = 0
  const send = (over: Partial<FrameItem>): void => {
    const frame: StreamFrame = {
      seq: ++seq,
      channel: 'subtitle',
      engine_wall_ms: 1,
      subtitle: { session_id: SESSION_ID, lane_id: 1, kind: 'source_partial', segment_id: 1, language: 'vi', text: 'x', stable_prefix_chars: 0, stream_ms: 0, ...over },
      notice: null,
    }
    for (const l of frameListeners) l(frame)
  }
  const transcript = (items: Array<Partial<FrameItem>>): void => {
    const messages: StreamFrame[] = items.map((over, i) => ({
      seq: i + 1,
      channel: 'subtitle',
      engine_wall_ms: 1,
      subtitle: { session_id: SESSION_ID, lane_id: 1, kind: 'source_final', segment_id: i + 1, language: 'vi', text: 'x', stable_prefix_chars: null, stream_ms: 0, ...over },
      notice: null,
    }))
    const t: FrameTranscript = { session_id: SESSION_ID, last_seq: items.length, truncated: false, messages }
    inert.sendTranscript(t)
  }
  return { services, routers, views, last, send, transcript, inert }
}

const keys = (view: SubtitleBoardView) => view.lines.map((l) => Number(l.key.split(':')[1]))
const VI = MESSAGES.languageName('vi')
const EN = MESSAGES.languageName('en')

describe('D4 - the board is ordered by when a sentence BEGAN, not by when its frames came', () => {
  it('the late final of the language that stopped listening goes back before the first words of the next one', () => {
    const t = build()
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', text: 'xin ch', stream_ms: 1000 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', text: 'hel', stream_ms: 3000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 3500 })
    expect(keys(t.last())).toEqual([1, 2])
    expect(t.last().lines.map((l) => l.startMs)).toEqual([1000, 3000])
  })

  it('a bite for arrival order: the final of 1 arrives after the partial of 2 and 3, and the order is still 1, 2, 3', () => {
    const t = build()
    t.send({ segment_id: 1, text: 'a', stream_ms: 100 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', text: 'b', stream_ms: 900 })
    t.send({ segment_id: 3, lane_id: 2, language: 'en', text: 'c', stream_ms: 1900 })
    t.send({ segment_id: 1, kind: 'source_final', text: 'A.', stream_ms: 2500 })
    t.send({ segment_id: 1, kind: 'translation', language: 'en', text: 'A!', stream_ms: 2600 })
    expect(keys(t.last())).toEqual([1, 2, 3])
  })

  it('a translation that arrives before any source of its sentence: the sentence is placed by the earliest frame that comes, and moves earlier when the partial comes', () => {
    const t = build()
    t.send({ segment_id: 2, lane_id: 2, language: 'en', text: 'b', stream_ms: 2000 })
    t.send({ segment_id: 1, kind: 'translation', language: 'en', text: 'T1', stream_ms: 2100 })
    expect(keys(t.last())).toEqual([2, 1]) // all that is known of 1: a frame at 2100
    t.send({ segment_id: 1, text: 'a', stream_ms: 1500 })
    expect(keys(t.last())).toEqual([1, 2])
    expect(t.last().lines[0]).toMatchObject({ sourceLang: 'vi', startMs: 1500, translation: 'T1' })
  })

  it('two languages taking turns: lines alternate in time order', () => {
    const t = build()
    for (let i = 1; i <= 6; i += 1) t.send({ segment_id: i, lane_id: i % 2 === 1 ? 1 : 2, language: i % 2 === 1 ? 'vi' : 'en', kind: 'source_final', text: `s${i}`, stream_ms: i * 1000 })
    expect(keys(t.last())).toEqual([1, 2, 3, 4, 5, 6])
    expect(t.last().lines.map((l) => l.sourceLang)).toEqual(['vi', 'en', 'vi', 'en', 'vi', 'en'])
  })

  it('the same start time: the lower segment_id first', () => {
    const t = build()
    t.send({ segment_id: 5, text: 'b', stream_ms: 1000 })
    t.send({ segment_id: 4, text: 'a', stream_ms: 1000 })
    expect(keys(t.last())).toEqual([4, 5])
  })

  it('a transcript read after reconnecting is ordered the same way', () => {
    const t = build()
    t.transcript([{ stream_ms: 5000 }, { stream_ms: 1000 }, { stream_ms: 3000 }])
    expect(keys(t.last())).toEqual([2, 3, 1])
  })

  it('3000 sentences: one more update rebuilds only the line that changed (the others keep their view object)', () => {
    const t = build()
    for (let i = 1; i <= 3000; i += 1) t.send({ segment_id: i, kind: 'source_final', text: `câu ${i}`, stream_ms: i * 10 })
    const before = t.last().lines
    const started = performance.now()
    t.send({ segment_id: 3001, text: 'mới', stream_ms: 40000 })
    const spent = performance.now() - started
    const after = t.last().lines
    expect(after).toHaveLength(3001)
    expect(after.slice(0, 3000).every((l, i) => l === before[i])).toBe(true)
    expect(spent).toBeLessThan(500)
  })
})

describe('U-008 - the translation rows and the conversation flag', () => {
  const conversationBoard = () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 3000 })
    t.send({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 3100 })
    return t
  }

  it('each turn holds its source, the language spoken, and one row for the translation, with the place of its language in the session', () => {
    const t = conversationBoard()
    const [a, b] = t.last().lines
    expect(t.last().conversation).toBe(true)
    expect(a).toMatchObject({ sourceStable: 'Xin chào.', spokenLabel: VI, translationRows: [{ lang: 'en', label: EN, tag: 'EN', text: 'Hello.', order: 1 }] })
    expect(b).toMatchObject({ sourceStable: 'How are you?', spokenLabel: EN, translationRows: [{ lang: 'vi', label: VI, tag: 'VI', text: 'Bạn khỏe không?', order: 0 }] })
  })

  it('a turn with no translation yet has no row (nothing empty is kept), and the row comes when the translation does', () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', text: 'xin chào', stable_prefix_chars: 3, stream_ms: 1000 })
    expect(t.last().lines[0]?.translationRows).toEqual([])
    t.send({ segment_id: 1, language: 'en', kind: 'translation', text: 'hello', stream_ms: 1500 })
    expect(t.last().lines[0]?.translationRows).toMatchObject([{ lang: 'en', text: 'hello' }])
  })

  it('three target languages: the rows follow the order of the languages of the session, whatever order the translations came in', () => {
    const t = build()
    t.routers.setConversation(['vi', 'en', 'fr'])
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 10 })
    t.send({ segment_id: 1, kind: 'translation', language: 'fr', text: 'A-fr', stream_ms: 20 })
    t.send({ segment_id: 1, kind: 'translation', language: 'en', text: 'A-en', stream_ms: 30 })
    expect(t.last().lines[0]?.translationRows.map((r) => [r.lang, r.order])).toEqual([
      ['en', 1],
      ['fr', 2],
    ])
  })

  it('a language keeps its place for the session: clear() does not reorder', () => {
    const t = conversationBoard()
    t.routers.clear()
    t.send({ segment_id: 9, kind: 'translation', language: 'en', text: 'x', stream_ms: 9000 })
    expect(t.last().lines[0]?.translationRows[0]?.order).toBe(1)
  })

  it('a list of fewer than two languages is a plain board; an empty list turns a conversation board back into one', () => {
    const t = build()
    expect(t.last().conversation).toBe(false)
    t.routers.setConversation(['vi'])
    expect(t.last().conversation).toBe(false)
    t.routers.setConversation(['vi', 'en'])
    expect(t.last().conversation).toBe(true)
    t.routers.setConversation([])
    expect(t.last().conversation).toBe(false)
  })

  it('the same list again changes nothing: the lines are not rebuilt', () => {
    const t = conversationBoard()
    const before = t.last().lines
    t.routers.setConversation(['vi', 'en'])
    expect(t.last().lines.every((l, i) => l === before[i])).toBe(true)
  })

  it('a code that is not a language code is rejected', () => {
    const t = build()
    expect(t.routers.setConversation(['English']).kind).toBe('rejected')
    expect(t.routers.setConversation(['EN', 'vi']).kind).toBe('rejected')
    expect(t.routers.setConversation(['en', 'vi']).kind).toBe('ok')
  })

  it('who spoke: with one language the lines say nothing; when a second one comes EVERY line says its language by name', () => {
    const t = build()
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 10 })
    expect(t.last().lines[0]?.languageLabel).toBeNull()
    t.send({ segment_id: 2, language: 'en', kind: 'source_final', text: 'b', stream_ms: 20 })
    expect(t.last().lines.map((l) => l.languageLabel)).toEqual([VI, EN])
  })

  it('a translation that comes before its source is not taken for a second language', () => {
    const t = build()
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 10 })
    t.send({ segment_id: 2, kind: 'translation', language: 'en', text: 'B', stream_ms: 20 })
    t.send({ segment_id: 3, kind: 'source_final', text: 'c', stream_ms: 30 })
    expect(t.last().lines.every((l) => l.languageLabel === null)).toBe(true)
    expect(t.last().lines[1]?.spokenLabel).toBeNull()
  })

  it('ten turns of two languages taking turns, each final arriving after the next first words: cards stay in the order the sentences began', () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    const lang = (i: number) => (i % 2 === 1 ? 'vi' : 'en')
    for (let i = 1; i <= 10; i += 1) {
      t.send({ segment_id: i, lane_id: i % 2 === 1 ? 1 : 2, language: lang(i), text: `t${i}`, stream_ms: i * 1000 })
      if (i > 1) t.send({ segment_id: i - 1, lane_id: (i - 1) % 2 === 1 ? 1 : 2, language: lang(i - 1), kind: 'source_final', text: `T${i - 1}.`, stream_ms: i * 1000 + 500 })
    }
    expect(keys(t.last())).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    expect(t.last().lines.map((l) => l.spokenLabel)).toEqual([VI, EN, VI, EN, VI, EN, VI, EN, VI, EN])
  })
})

describe('U-008 3.1 - copy everything', () => {
  const copy = async (t: ReturnType<typeof build>) => {
    await t.routers.copyAll()
    return t.inert.copied[t.inert.copied.length - 1]
  }
  const conversation = () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 83000 })
    t.send({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 83100 })
    return t
  }

  it('a conversation: [hh:mm:ss] <language spoken>: <source>, then "→ <language>: <translation>", cards apart by a blank line, in order of beginning', async () => {
    const t = conversation()
    expect(await copy(t)).toBe(`[00:00:01] ${VI}: Xin chào.\n→ ${EN}: Hello.\n\n[00:01:23] ${EN}: How are you?\n→ ${VI}: Bạn khỏe không?`)
  })

  it('a card with two translations has two arrow lines in the order of the session; one with none is the first line alone', async () => {
    const t = build()
    t.routers.setConversation(['vi', 'en', 'fr'])
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 10 })
    t.send({ segment_id: 1, kind: 'translation', language: 'fr', text: 'A-fr', stream_ms: 20 })
    t.send({ segment_id: 1, kind: 'translation', language: 'en', text: 'A-en', stream_ms: 30 })
    t.send({ segment_id: 2, kind: 'source_final', text: 'b', stream_ms: 5000 })
    expect(await copy(t)).toBe(`[00:00:00] ${VI}: a\n→ ${EN}: A-en\n→ ${MESSAGES.languageName('fr')}: A-fr\n\n[00:00:05] ${VI}: b`)
  })

  it('only settled sentences: tentative text is never copied', async () => {
    const t = conversation()
    t.send({ segment_id: 3, lane_id: 1, language: 'vi', text: 'đang nó', stream_ms: 90000 })
    const text = await copy(t)
    expect(text).not.toContain('đang nó')
    expect(text?.split('\n\n')).toHaveLength(2)
  })

  it('the clock: hours reach three digits, minutes and seconds wrap', async () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 3_599_999 })
    t.send({ segment_id: 2, kind: 'source_final', text: 'b', stream_ms: 3_600_000 })
    t.send({ segment_id: 3, kind: 'source_final', text: 'c', stream_ms: 360_000_000 + 61_000 })
    const text = await copy(t)
    expect(text?.match(/\[[0-9:]+\]/g)).toEqual(['[00:59:59]', '[01:00:00]', '[100:01:01]'])
  })

  it('nothing settled: nothing is copied and no message is given', async () => {
    const t = build()
    t.routers.setConversation(['vi', 'en'])
    t.send({ segment_id: 1, text: 'chưa xong', stream_ms: 10 })
    expect(await t.routers.copyAll()).toEqual({ kind: 'ok', view: { copied: false, message: null } })
  })

  it('one way keeps the U-007a text exactly (D7)', async () => {
    const t = build()
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    t.send({ segment_id: 2, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Bạn khỏe không?', stream_ms: 3000 })
    t.send({ segment_id: 2, lane_id: 1, language: 'en', kind: 'translation', text: 'How are you?', stream_ms: 3100 })
    expect(await copy(t)).toBe('Xin chào.\nHello.\n\nBạn khỏe không?\nHow are you?')
  })
})
