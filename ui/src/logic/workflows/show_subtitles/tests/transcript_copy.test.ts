// U-006e Việc 3: the transcript replaces the board, a new session empties it, "Xóa phụ đề" is remembered per session, and
// "Sao chép toàn bộ" builds its text from the settled sentences only.
import { describe, expect, it } from 'vitest'
import type { FrameItem, FrameNotice, FrameTranscript, NoticeCodeName, StreamFrame } from '../../../shared/frames'
import { MESSAGES, SESSION_ID } from '../../../shared/tests/fakes'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesServices } from '../services'
import { inertResources } from './support'

const OTHER_SESSION = 's20261102T100000-ffff'

function build(over: { copyOk?: boolean } = {}) {
  const frameListeners = new Set<(f: StreamFrame) => void>()
  const inert = inertResources()
  const adapters = createShowSubtitlesAdapters({
    frames: { subscribe: (l) => (frameListeners.add(l), () => frameListeners.delete(l)) },
    acknowledger: { acknowledge: () => true },
    ...inert,
    clipboard: {
      writeText: (text) => {
        inert.copied.push(text)
        return Promise.resolve(over.copyOk ?? true)
      },
    },
  })
  const services = createShowSubtitlesServices(adapters, CFG, MESSAGES)
  const views: SubtitleBoardView[] = []
  services.subscribe((v) => views.push(v))
  const last = () => views[views.length - 1] as SubtitleBoardView
  const send = (frame: StreamFrame) => {
    for (const l of frameListeners) l(frame)
  }
  return { services, inert, views, last, send }
}

const item = (over: Partial<FrameItem>): FrameItem => ({
  session_id: SESSION_ID,
  lane_id: 1,
  kind: 'source_final',
  segment_id: 1,
  language: 'vi',
  text: '',
  stable_prefix_chars: null,
  stream_ms: 0,
  ...over,
})
const sub = (seq: number, over: Partial<FrameItem>): StreamFrame => ({ seq, channel: 'subtitle', engine_wall_ms: 1, subtitle: item(over), notice: null })
const note = (seq: number, code: NoticeCodeName, sessionId = SESSION_ID): StreamFrame => {
  const notice: FrameNotice = { session_id: sessionId, level: 'info', code, detail: null, stream_ms: null }
  return { seq, channel: 'notice', engine_wall_ms: 1, subtitle: null, notice }
}
const transcript = (sessionId: string | null, lastSeq: number, messages: StreamFrame[]): FrameTranscript => ({
  session_id: sessionId,
  last_seq: lastSeq,
  truncated: false,
  messages,
})
// two sentences of a translated session: source_final then translation, each with its own seq (as the engine numbers them)
const TWO_SENTENCES = [
  sub(1, { segment_id: 1, text: 'xin chào' }),
  sub(2, { segment_id: 1, kind: 'translation', language: 'en', text: 'hello' }),
  sub(3, { segment_id: 2, text: 'tạm biệt' }),
  sub(4, { segment_id: 2, kind: 'translation', language: 'en', text: 'goodbye' }),
]

describe('the transcript from the engine', () => {
  it('replaces the lines with the settled sentences and their translations, in order', () => {
    const t = build()
    t.send(sub(1, { segment_id: 9, text: 'cũ', kind: 'source_partial' })) // something on the board before
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    expect(t.last().lines.map((l) => [l.sourceStable, l.translation, l.sourceFinal])).toEqual([
      ['xin chào', 'hello', true],
      ['tạm biệt', 'goodbye', true],
    ])
  })

  it('sets the replay guard to its last_seq: a frame at or below it is ignored, the next one is shown (no gap, no repeat)', () => {
    const t = build()
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    const before = t.views.length
    t.send(sub(4, { segment_id: 3, text: 'lặp' }))
    t.send(sub(2, { segment_id: 3, text: 'lặp' }))
    expect(t.views).toHaveLength(before)
    t.send(sub(5, { segment_id: 3, text: 'mới' }))
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['xin chào', 'tạm biệt', 'mới'])
  })

  it('does not count as speech and does not move the phase', () => {
    const t = build()
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    expect(t.last().speechCount).toBe(0)
    expect(t.last().phase).toBe('waiting')
  })

  it('skips tentative text and messages of another session', () => {
    const t = build()
    t.inert.sendTranscript(
      transcript(SESSION_ID, 3, [
        sub(1, { segment_id: 1, kind: 'source_partial', text: 'tạm', stable_prefix_chars: 1 }),
        sub(2, { segment_id: 2, text: 'khác', session_id: OTHER_SESSION }),
        sub(3, { segment_id: 3, text: 'đúng' }),
      ]),
    )
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['đúng'])
  })

  it('a transcript of no session (session_id null) empties the board', () => {
    const t = build()
    t.send(sub(1, { text: 'có' }))
    t.inert.sendTranscript(transcript(null, 7, []))
    expect(t.last().lines).toEqual([])
  })
})

describe('the board follows the session', () => {
  it('a frame of another session starts a clean board; stopping a session keeps its text', () => {
    const t = build()
    t.send(sub(1, { text: 'một' }))
    t.send(note(2, 'session_stopped'))
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['một']) // (l) stopping does not empty the board
    t.send(note(3, 'session_ready', OTHER_SESSION))
    expect(t.last().lines).toEqual([])
    t.send(sub(4, { session_id: OTHER_SESSION, text: 'hai' }))
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['hai'])
  })
})

describe('"Xóa phụ đề" is remembered for the session', () => {
  it('writes the highest seq seen with the session id, and a transcript read afterwards leaves out what was cleared', () => {
    const t = build()
    t.send(sub(1, { segment_id: 1, text: 'xin chào' }))
    t.send(sub(2, { segment_id: 1, kind: 'translation', language: 'en', text: 'hello' }))
    t.services.clear()
    expect(t.inert.stored.get(CFG.clearedStoreKey)).toBe(`${SESSION_ID}:2`)
    t.send(sub(3, { segment_id: 2, text: 'tạm biệt' })) // said after the clearing
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES)) // a reload / reconnect reads everything again
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['tạm biệt']) // (k) what was cleared does not come back
  })

  it('a mark of another session does not hide anything of this one', () => {
    const t = build()
    t.inert.stored.set(CFG.clearedStoreKey, `${OTHER_SESSION}:99`)
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    expect(t.last().lines).toHaveLength(2)
  })

  it('a damaged mark is ignored', () => {
    const t = build()
    t.inert.stored.set(CFG.clearedStoreKey, 'garbage')
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    expect(t.last().lines).toHaveLength(2)
  })

  it('nothing is written when no session is on the board', () => {
    const t = build()
    t.services.clear()
    expect(t.inert.stored.size).toBe(0)
  })
})

describe('copyAll', () => {
  it('translated session: source line then translation line, a blank line between sentences', async () => {
    const t = build()
    t.inert.sendTranscript(transcript(SESSION_ID, 4, TWO_SENTENCES))
    const r = await t.services.copyAll()
    expect(r).toEqual({ kind: 'ok', view: { copied: true, message: MESSAGES.text(CFG.copyTexts.done) } })
    expect(t.inert.copied).toEqual(['xin chào\nhello\n\ntạm biệt\ngoodbye'])
  })

  it('a sentence without a translation yet is its source line alone', async () => {
    const t = build()
    t.inert.sendTranscript(transcript(SESSION_ID, 3, TWO_SENTENCES.slice(0, 3)))
    await t.services.copyAll()
    expect(t.inert.copied).toEqual(['xin chào\nhello\n\ntạm biệt'])
  })

  it('subtitles-only direction: one line per sentence, no blank lines', async () => {
    const t = build()
    t.inert.sendTranscript(transcript(SESSION_ID, 2, [sub(1, { segment_id: 1, text: 'một' }), sub(2, { segment_id: 2, text: 'hai' })]))
    await t.services.copyAll()
    expect(t.inert.copied).toEqual(['một\nhai'])
  })

  it('(j) never includes tentative text, nor a line whose source is not final', async () => {
    const t = build()
    t.send(sub(1, { segment_id: 1, text: 'xong' }))
    t.send(sub(2, { segment_id: 2, kind: 'source_partial', text: 'đang nói dở', stable_prefix_chars: 3 }))
    t.send(sub(3, { segment_id: 3, kind: 'translation', language: 'en', text: 'only a translation' }))
    await t.services.copyAll()
    expect(t.inert.copied).toEqual(['xong'])
    expect(t.inert.copied[0]).not.toContain('dở')
  })

  it('the clipboard refusing gives the short sentence, not a success', async () => {
    const t = build({ copyOk: false })
    t.send(sub(1, { text: 'xong' }))
    expect(await t.services.copyAll()).toEqual({ kind: 'ok', view: { copied: false, message: MESSAGES.text(CFG.copyTexts.failed) } })
  })

  it('with nothing settled it copies nothing and says nothing', async () => {
    const t = build()
    expect(await t.services.copyAll()).toEqual({ kind: 'ok', view: { copied: false, message: null } })
    expect(t.inert.copied).toEqual([])
  })

  it('the text is the whole session, not a few lines (3000 sentences)', async () => {
    const t = build()
    for (let i = 1; i <= 3000; i += 1) t.send(sub(i, { segment_id: i, text: `câu ${i}` }))
    await t.services.copyAll()
    const lines = (t.inert.copied[0] ?? '').split('\n')
    expect(lines).toHaveLength(3000)
    expect(lines[0]).toBe('câu 1')
    expect(lines[2999]).toBe('câu 3000')
  })
})
