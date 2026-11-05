// U-007b Việc 3: the shared timeline (D4), the language read (D5), the copy (D6).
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

describe('D5 - the language the board is read in', () => {
  const conversation = () => {
    const t = build()
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 3000 })
    t.send({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 3100 })
    return t
  }

  it('read in Vietnamese: the Vietnamese sentence as it was, the English one as its Vietnamese translation', () => {
    const t = conversation()
    t.routers.setReadLanguage('vi')
    const [a, b] = t.last().lines
    expect(a).toMatchObject({ sourceStable: 'Xin chào.', translation: null, pending: false, sourceLang: 'vi' })
    expect(b).toMatchObject({ sourceStable: 'How are you?', translation: 'Bạn khỏe không?', translationLang: 'vi', pending: false })
  })

  it('read in English: the other way round (bite: read_language ignored shows the same as Vietnamese)', () => {
    const t = conversation()
    t.routers.setReadLanguage('en')
    const [a, b] = t.last().lines
    expect(a).toMatchObject({ translation: 'Hello.', translationLang: 'en' })
    expect(b).toMatchObject({ sourceStable: 'How are you?', translation: null })
    t.routers.setReadLanguage('vi')
    expect(t.last().lines[0]).toMatchObject({ translation: null })
  })

  it('no translation yet: the source stands in, marked as waiting; it is not left empty; the mark goes when the translation comes', () => {
    const t = build()
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', text: 'xin chào', stable_prefix_chars: 3, stream_ms: 1000 })
    t.routers.setReadLanguage('en')
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'xin', sourceTentative: ' chào', translation: null, pending: true })
    t.send({ segment_id: 1, language: 'en', kind: 'translation', text: 'hello', stream_ms: 1500 })
    expect(t.last().lines[0]).toMatchObject({ translation: 'hello', pending: false })
  })

  it('the language read can change in the middle: every line is shown again in the new one, and an unchanged line is not rebuilt for a no-op', () => {
    const t = conversation()
    t.routers.setReadLanguage('vi')
    const same = t.last().lines
    t.routers.setReadLanguage('vi')
    expect(t.last().lines.every((l, i) => l === same[i])).toBe(true)
    t.routers.setReadLanguage('en')
    expect(t.last().lines[0]).not.toBe(same[0])
  })

  it('null: as the sentences came (source line, translation)', () => {
    const t = conversation()
    t.routers.setReadLanguage('en')
    t.routers.setReadLanguage(null)
    expect(t.last().lines[0]).toMatchObject({ translation: 'Hello.', pending: false })
  })

  it('a sentence can be translated into more than one language and each is kept', () => {
    const t = build()
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 10 })
    t.send({ segment_id: 1, kind: 'translation', language: 'en', text: 'A-en', stream_ms: 20 })
    t.send({ segment_id: 1, kind: 'translation', language: 'fr', text: 'A-fr', stream_ms: 30 })
    t.routers.setReadLanguage('en')
    expect(t.last().lines[0]?.translation).toBe('A-en')
    t.routers.setReadLanguage('fr')
    expect(t.last().lines[0]?.translation).toBe('A-fr')
  })

  it('a code that is not a language code is rejected', () => {
    const t = build()
    expect(t.routers.setReadLanguage('English').kind).toBe('rejected')
    expect(t.routers.setReadLanguage('EN').kind).toBe('rejected')
    expect(t.routers.setReadLanguage('en').kind).toBe('ok')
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
  })
})

describe('D6 - copy everything', () => {
  const copy = async (t: ReturnType<typeof build>) => {
    await t.routers.copyAll()
    return t.inert.copied[t.inert.copied.length - 1]
  }
  const conversation = () => {
    const t = build()
    t.send({ segment_id: 1, lane_id: 1, language: 'vi', kind: 'source_final', text: 'Xin chào.', stream_ms: 1000 })
    t.send({ segment_id: 1, lane_id: 1, language: 'en', kind: 'translation', text: 'Hello.', stream_ms: 1100 })
    t.send({ segment_id: 2, lane_id: 2, language: 'en', kind: 'source_final', text: 'How are you?', stream_ms: 83000 })
    t.send({ segment_id: 2, lane_id: 2, language: 'vi', kind: 'translation', text: 'Bạn khỏe không?', stream_ms: 83100 })
    return t
  }

  it('read in English: [hh:mm:ss] <language spoken>: <text in English>, blocks apart by a blank line, in order of beginning', async () => {
    const t = conversation()
    t.routers.setReadLanguage('en')
    expect(await copy(t)).toBe(`[00:00:01] ${VI}: Hello.\n\n[00:01:23] ${EN}: How are you?`)
  })

  it('read in Vietnamese: the same blocks in Vietnamese (bite: a wrong time format or the other language turns this red)', async () => {
    const t = conversation()
    t.routers.setReadLanguage('vi')
    expect(await copy(t)).toBe(`[00:00:01] ${VI}: Xin chào.\n\n[00:01:23] ${EN}: Bạn khỏe không?`)
  })

  it('only settled sentences: tentative text is never copied', async () => {
    const t = conversation()
    t.send({ segment_id: 3, lane_id: 1, language: 'vi', text: 'đang nó', stream_ms: 90000 })
    t.routers.setReadLanguage('en')
    const text = await copy(t)
    expect(text).not.toContain('đang nó')
    expect(text?.split('\n\n')).toHaveLength(2)
  })

  it('a sentence with no translation yet is copied with its own text (nothing is left out)', async () => {
    const t = build()
    t.send({ segment_id: 1, kind: 'source_final', text: 'Xin chào.', stream_ms: 5000 })
    t.routers.setReadLanguage('en')
    expect(await copy(t)).toBe(`[00:00:05] ${VI}: Xin chào.`)
  })

  it('the language read can change between two copies', async () => {
    const t = conversation()
    t.routers.setReadLanguage('en')
    const english = await copy(t)
    t.routers.setReadLanguage('vi')
    const vietnamese = await copy(t)
    expect(english).not.toBe(vietnamese)
    expect(english).toContain('Hello.')
    expect(vietnamese).toContain('Xin chào.')
  })

  it('the clock: hours reach three digits, minutes and seconds wrap', async () => {
    const t = build()
    t.send({ segment_id: 1, kind: 'source_final', text: 'a', stream_ms: 3_599_999 })
    t.send({ segment_id: 2, kind: 'source_final', text: 'b', stream_ms: 3_600_000 })
    t.send({ segment_id: 3, kind: 'source_final', text: 'c', stream_ms: 360_000_000 + 61_000 })
    t.routers.setReadLanguage('vi')
    const text = await copy(t)
    expect(text?.match(/\[[0-9:]+\]/g)).toEqual(['[00:59:59]', '[01:00:00]', '[100:01:01]'])
  })

  it('nothing settled: nothing is copied and no message is given', async () => {
    const t = build()
    t.send({ segment_id: 1, text: 'chưa xong', stream_ms: 10 })
    t.routers.setReadLanguage('en')
    const r = await t.routers.copyAll()
    expect(r).toEqual({ kind: 'ok', view: { copied: false, message: null } })
  })

  it('without a language read the old shape stays (D7: one way keeps the U-007a text)', async () => {
    const t = conversation()
    expect(await copy(t)).toBe('Xin chào.\nHello.\n\nHow are you?\nBạn khỏe không?')
  })
})
