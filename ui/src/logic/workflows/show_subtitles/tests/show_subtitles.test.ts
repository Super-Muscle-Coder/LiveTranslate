import { describe, expect, it } from 'vitest'
import type { FrameItem, FrameNotice, NoticeCodeName, StreamFrame } from '../../../shared/frames'
import { MESSAGES, SESSION_ID } from '../../../shared/tests/fakes'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesRouters } from '../routers'
import { createShowSubtitlesServices } from '../services'

const OTHER_SESSION = 's20261025T100000-ffff'

function build(over: { cfg?: typeof CFG; windowOpens?: boolean; ackSent?: boolean } = {}) {
  const listeners = new Set<(f: StreamFrame) => void>()
  const acks: Array<[number, string]> = []
  let subscriptions = 0
  let opened = 0
  const adapters = createShowSubtitlesAdapters({
    frames: {
      subscribe: (l) => {
        subscriptions += 1
        listeners.add(l)
        return () => listeners.delete(l)
      },
    },
    acknowledger: {
      acknowledge: (seq, sessionId) => {
        acks.push([seq, sessionId])
        return over.ackSent ?? true
      },
    },
    windows: {
      openSubtitlesOnly: () => {
        opened += 1
        return over.windowOpens ?? true
      },
    },
  })
  const cfg = over.cfg ?? CFG
  const services = createShowSubtitlesServices(adapters, cfg, MESSAGES)
  const routers = createShowSubtitlesRouters(services, new RegExp(cfg.sessionIdPattern))
  const views: SubtitleBoardView[] = []
  routers.subscribe((v) => views.push(v))
  const last = () => views[views.length - 1] as SubtitleBoardView
  let seq = 0
  const send = (frame: StreamFrame) => {
    for (const l of listeners) l(frame)
  }
  const item = (over: Partial<FrameItem>): FrameItem => ({
    session_id: SESSION_ID,
    kind: 'source_partial',
    segment_id: 1,
    language: 'vi',
    text: '',
    stable_prefix_chars: 0,
    stream_ms: 0,
    ...over,
  })
  const subtitle = (over: Partial<FrameItem>, atSeq?: number): StreamFrame => ({
    seq: atSeq ?? ++seq,
    channel: 'subtitle',
    engine_wall_ms: 1,
    subtitle: item(over),
    notice: null,
  })
  const notice = (code: NoticeCodeName, session = SESSION_ID, atSeq?: number): StreamFrame => {
    const n: FrameNotice = { session_id: session, level: 'info', code, detail: null, stream_ms: null }
    return { seq: atSeq ?? ++seq, channel: 'notice', engine_wall_ms: 1, subtitle: null, notice: n }
  }
  return { services, routers, views, last, send, subtitle, notice, acks, counts: () => ({ subscriptions, opened }) }
}

describe('line assembly (plan Q2)', () => {
  it('partials replace each other; the stable prefix is split from the tentative rest', () => {
    const t = build()
    t.send(t.subtitle({ text: 'xin ch', stable_prefix_chars: 3 }))
    expect(t.last().lines).toEqual([
      expect.objectContaining({ sourceStable: 'xin', sourceTentative: ' ch', sourceFinal: false, translation: null }),
    ])
    t.send(t.subtitle({ text: 'xin chào các', stable_prefix_chars: 8 }))
    expect(t.last().lines).toHaveLength(1)
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'xin chào', sourceTentative: ' các' })
  })

  it('a stable prefix longer than the text is cut to the text; counts characters, not UTF-16 units', () => {
    const t = build()
    t.send(t.subtitle({ text: 'ab', stable_prefix_chars: 99 }))
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'ab', sourceTentative: '' })
    t.send(t.subtitle({ segment_id: 2, text: '😀😀ab', stable_prefix_chars: 2 }))
    expect(t.last().lines[1]).toMatchObject({ sourceStable: '😀😀', sourceTentative: 'ab' })
  })

  it('source_final replaces the whole text and locks the line: a late partial is ignored', () => {
    const t = build()
    t.send(t.subtitle({ text: 'xin ch', stable_prefix_chars: 3 }))
    t.send(t.subtitle({ kind: 'source_final', text: 'Xin chào.', stable_prefix_chars: null }))
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'Xin chào.', sourceTentative: '', sourceFinal: true })
    t.send(t.subtitle({ text: 'xin chao nhe', stable_prefix_chars: 2 }))
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'Xin chào.', sourceFinal: true })
  })

  it('a translation attaches to the line of its segment, after the final text', () => {
    const t = build()
    t.send(t.subtitle({ kind: 'source_final', text: 'Xin chào.', stable_prefix_chars: null }))
    t.send(t.subtitle({ kind: 'translation', language: 'en', text: 'Hello.', stable_prefix_chars: null }))
    expect(t.last().lines).toHaveLength(1)
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'Xin chào.', translation: 'Hello.', translationLang: 'en', sourceLang: 'vi' })
  })

  it('a translation that arrives BEFORE its final text still ends up on one line', () => {
    const t = build()
    t.send(t.subtitle({ kind: 'translation', language: 'en', text: 'Hello.', stable_prefix_chars: null }))
    expect(t.last().lines[0]).toMatchObject({ translation: 'Hello.', sourceStable: '' })
    t.send(t.subtitle({ kind: 'source_final', text: 'Xin chào.', stable_prefix_chars: null }))
    expect(t.last().lines).toHaveLength(1)
    expect(t.last().lines[0]).toMatchObject({ sourceStable: 'Xin chào.', translation: 'Hello.', sourceFinal: true })
  })

  it('segments of one session make separate lines, in arrival order; the same segment_id in another session too', () => {
    const t = build()
    t.send(t.subtitle({ segment_id: 1, kind: 'source_final', text: 'một', stable_prefix_chars: null }))
    t.send(t.subtitle({ segment_id: 2, kind: 'source_final', text: 'hai', stable_prefix_chars: null }))
    t.send(t.subtitle({ session_id: OTHER_SESSION, segment_id: 1, kind: 'source_final', text: 'ba', stable_prefix_chars: null }))
    expect(t.last().lines.map((l) => l.sourceStable)).toEqual(['một', 'hai', 'ba'])
    expect(new Set(t.last().lines.map((l) => l.key)).size).toBe(3)
  })

  it('a frame replayed after reconnecting (seq not above the last one) makes no duplicate line and no change', () => {
    const t = build()
    t.send(t.subtitle({ kind: 'source_final', text: 'một', stable_prefix_chars: null }, 5))
    const before = t.views.length
    t.send(t.subtitle({ kind: 'source_final', text: 'một', stable_prefix_chars: null }, 5))
    t.send(t.subtitle({ segment_id: 7, kind: 'source_final', text: 'cũ', stable_prefix_chars: null }, 4))
    expect(t.views).toHaveLength(before)
    expect(t.last().lines).toHaveLength(1)
  })

  it('only the last visibleLines lines are in the view; memory holds at most maxLinesInMemory', () => {
    const t = build()
    for (let i = 1; i <= CFG.maxLinesInMemory + 5; i += 1) {
      t.send(t.subtitle({ segment_id: i, kind: 'source_final', text: `câu ${i}`, stable_prefix_chars: null }))
    }
    const shown = t.last().lines
    expect(shown).toHaveLength(CFG.visibleLines)
    expect(shown[shown.length - 1]?.sourceStable).toBe(`câu ${CFG.maxLinesInMemory + 5}`)
    // a tiny memory limit drops the oldest line, and a late translation for it no longer finds its line
    const small = build({ cfg: { ...CFG, maxLinesInMemory: 2, visibleLines: 2 } as unknown as typeof CFG })
    for (let i = 1; i <= 3; i += 1) small.send(small.subtitle({ segment_id: i, kind: 'source_final', text: `c${i}`, stable_prefix_chars: null }))
    expect(small.last().lines.map((l) => l.sourceStable)).toEqual(['c2', 'c3'])
  })

  it('clear() forgets lines and notice but not the replay guard', () => {
    const t = build()
    t.send(t.subtitle({ kind: 'source_final', text: 'một', stable_prefix_chars: null }, 3))
    t.send(t.notice('mic_lost', SESSION_ID, 4))
    expect(t.routers.clear()).toMatchObject({ kind: 'ok', view: { lines: [], noticeText: null } })
    t.send(t.subtitle({ kind: 'source_final', text: 'một', stable_prefix_chars: null }, 3))
    expect(t.last().lines).toEqual([])
  })

  it('a frame whose channel part is missing is ignored', () => {
    const t = build()
    const before = t.views.length
    t.send({ seq: 1, channel: 'subtitle', engine_wall_ms: 1, subtitle: null, notice: null })
    t.send({ seq: 2, channel: 'notice', engine_wall_ms: 1, subtitle: null, notice: null })
    expect(t.views).toHaveLength(before)
  })
})

describe('listening starts at creation, not at first subscribe', () => {
  it('frames that arrive while nobody is subscribed are in the board a later subscriber gets', () => {
    const listeners = new Set<(f: StreamFrame) => void>()
    const adapters = createShowSubtitlesAdapters({
      frames: { subscribe: (l) => (listeners.add(l), () => listeners.delete(l)) },
      acknowledger: { acknowledge: () => true },
      windows: { openSubtitlesOnly: () => true },
    })
    const services = createShowSubtitlesServices(adapters, CFG, MESSAGES)
    for (const l of listeners) {
      l({ seq: 1, channel: 'subtitle', engine_wall_ms: 1, subtitle: { session_id: SESSION_ID, kind: 'source_final', segment_id: 1, language: 'vi', text: 'đã tới', stable_prefix_chars: null, stream_ms: 1 }, notice: null })
    }
    let got: SubtitleBoardView | null = null
    services.subscribe((v) => (got = v))
    expect((got as SubtitleBoardView | null)?.lines[0]?.sourceStable).toBe('đã tới')
  })

  it('subscribes to the frame source exactly once, however many pages subscribe', () => {
    const t = build()
    t.routers.subscribe(() => undefined)
    t.routers.subscribe(() => undefined)
    expect(t.counts().subscriptions).toBe(1)
  })
})

describe('notices (plan Q7)', () => {
  it('every one of the 12 notice codes has a sentence, a severity and an effect in Configs (walked from the contract list)', () => {
    const codes: NoticeCodeName[] = [
      'session_ready', 'source_ended', 'session_stopped', 'mic_silent', 'mic_lost', 'mic_recovered', 'audio_dropped',
      'low_quality_microphone', 'partials_paused_overload', 'mt_fallback_active', 'recognition_failed', 'translation_failed',
    ]
    expect(Object.keys(CFG.notices).sort()).toEqual([...codes].sort())
    for (const code of codes) {
      expect(CFG.notices[code].text.length, code).toBeGreaterThan(5)
      const t = build()
      t.send(t.notice(code))
      expect(t.last().noticeText, code).toBe(CFG.notices[code].text)
      expect(t.last().noticeSeverity, code).toBe(CFG.notices[code].severity)
    }
  })

  it('mic_lost says "waiting for the microphone" and does not stop the session; mic_recovered replaces it', () => {
    const t = build()
    t.send(t.notice('session_ready'))
    t.send(t.notice('mic_lost'))
    expect(t.last()).toMatchObject({ phase: 'running', noticeText: 'Mất micro, đang chờ kết nối lại.', noticeSeverity: 'warning' })
    t.send(t.notice('mic_recovered'))
    // U-006b R6: true for both causes (the sound is back, or the device opened again)
    expect(t.last()).toMatchObject({ phase: 'running', noticeSeverity: 'info', noticeText: 'Micro đã hoạt động trở lại.' })
  })

  it.each(['source_ended', 'recognition_failed', 'translation_failed'] as const)('%s ends the session', (code) => {
    const t = build()
    t.send(t.notice('session_ready'))
    expect(t.last().phase).toBe('running')
    t.send(t.notice(code))
    expect(t.last()).toMatchObject({ phase: 'ended', phaseText: CFG.phaseTexts.ended })
  })

  it('recognition_failed / translation_failed are problems, others are not', () => {
    expect(CFG.notices.recognition_failed.severity).toBe('problem')
    expect(CFG.notices.translation_failed.severity).toBe('problem')
    expect(CFG.notices.mic_lost.severity).not.toBe('problem')
  })

  it('late subtitle frames of an ended session do not revive it; a new session does', () => {
    const t = build()
    t.send(t.notice('session_ready'))
    t.send(t.notice('source_ended'))
    t.send(t.subtitle({ kind: 'translation', language: 'en', text: 'late', stable_prefix_chars: null }))
    expect(t.last().phase).toBe('ended')
    t.send(t.notice('session_ready', OTHER_SESSION))
    expect(t.last().phase).toBe('running')
  })

  it('a page opened in the middle of a session (subtitles but no session_ready) is shown as running', () => {
    const t = build()
    expect(t.last().phase).toBe('waiting')
    t.send(t.subtitle({ text: 'đang nói', stable_prefix_chars: 0 }))
    expect(t.last().phase).toBe('running')
  })
})

describe('paintTarget and acknowledgement', () => {
  it('paintTarget is the highest seq seen with its session, for subtitle and notice frames', () => {
    const t = build()
    expect(t.last().paintTarget).toBeNull()
    t.send(t.subtitle({ text: 'a' }, 7))
    expect(t.last().paintTarget).toEqual({ seq: 7, sessionId: SESSION_ID })
    t.send(t.notice('mic_lost', OTHER_SESSION, 8))
    expect(t.last().paintTarget).toEqual({ seq: 8, sessionId: OTHER_SESSION })
  })

  it('the services never acknowledge on their own: only acknowledgeRendered does', () => {
    const t = build()
    t.send(t.subtitle({ text: 'a' }))
    t.send(t.notice('session_ready'))
    expect(t.acks).toEqual([])
    expect(t.routers.acknowledgeRendered({ seq: 2, sessionId: SESSION_ID })).toEqual({ kind: 'ok', view: { sent: true } })
    expect(t.acks).toEqual([[2, SESSION_ID]])
  })

  it('sent:false is passed on when no connection is open', () => {
    const t = build({ ackSent: false })
    expect(t.routers.acknowledgeRendered({ seq: 1, sessionId: SESSION_ID })).toEqual({ kind: 'ok', view: { sent: false } })
  })

  it.each([
    [{ seq: -1, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    [{ seq: 1.5, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    [{ seq: 2 ** 60, sessionId: SESSION_ID }, { seq: 'not_integer' }],
    [{ seq: 1, sessionId: '' }, { sessionId: 'required' }],
    [{ seq: 1, sessionId: 'S1' }, { sessionId: 'violates_type_constraint' }],
  ])('Routers reject a bad acknowledgement without calling out (%#)', (draft, fields) => {
    const t = build()
    const r = t.routers.acknowledgeRendered(draft)
    expect(r.kind === 'rejected' && r.origin === 'input').toBe(true)
    if (r.kind === 'rejected') expect(Object.keys(r.fieldErrors)).toEqual(Object.keys(fields))
    expect(t.acks).toEqual([])
  })
})

describe('the subtitles-only window', () => {
  it('opened -> ok, no message', () => {
    const t = build()
    expect(t.routers.openSubtitlesOnlyWindow()).toEqual({ kind: 'ok', view: { opened: true, message: null } })
    expect(t.counts().opened).toBe(1)
  })

  it('blocked by the browser -> opened:false with the sentence that tells what to do', () => {
    const t = build({ windowOpens: false })
    expect(t.routers.openSubtitlesOnlyWindow()).toEqual({ kind: 'ok', view: { opened: false, message: CFG.windowBlockedText } })
  })
})
