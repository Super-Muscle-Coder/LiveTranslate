// U-006c S3/S4: what the board says about the microphone (micTrouble) and about speech arriving (speechCount).
import { describe, expect, it } from 'vitest'
import { MESSAGES, SESSION_ID } from '../../../shared/tests/fakes'
import type { FrameItem, NoticeCodeName, StreamFrame } from '../../../shared/frames'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesServices } from '../services'
import { inertResources } from './support'

function build() {
  const listeners = new Set<(f: StreamFrame) => void>()
  const inert = inertResources()
  const adapters = createShowSubtitlesAdapters({
    frames: { subscribe: (l) => (listeners.add(l), () => listeners.delete(l)) },
    acknowledger: { acknowledge: () => true },
    ...inert,
  })
  const services = createShowSubtitlesServices(adapters, CFG, MESSAGES)
  const views: SubtitleBoardView[] = []
  services.subscribe((v) => views.push(v))
  let seq = 0
  const send = (frame: StreamFrame) => {
    for (const l of listeners) l(frame)
  }
  return {
    services,
    last: () => views[views.length - 1] as SubtitleBoardView,
    notice(code: NoticeCodeName) {
      seq += 1
      send({ seq, channel: 'notice', engine_wall_ms: 1, subtitle: null, notice: { session_id: SESSION_ID, level: 'info', code, detail: null, stream_ms: null } })
    },
    item(over: Partial<FrameItem>) {
      seq += 1
      const subtitle: FrameItem = { session_id: SESSION_ID, lane_id: 1, kind: 'source_partial', segment_id: 1, language: 'vi', text: 'xin', stable_prefix_chars: 0, stream_ms: 0, ...over }
      send({ seq, channel: 'subtitle', engine_wall_ms: 1, subtitle, notice: null })
    },
  }
}

describe('micTrouble: from mic_silent / mic_lost until mic_recovered', () => {
  it('starts empty', () => {
    expect(build().last().micTrouble).toBeNull()
  })

  it.each(['mic_silent', 'mic_lost'] as const)('%s sets it with its own sentence, and mic_recovered clears it (listening again)', (code) => {
    const t = build()
    t.notice(code)
    expect(t.last().micTrouble).toEqual({ text: MESSAGES.text(`notice.${code}`), guide: code === 'mic_silent' ? MESSAGES.guides.micPermission : null })
    t.notice('mic_recovered')
    expect(t.last().micTrouble).toBeNull()
  })

  it('a later notice of another kind does not clear it, and does not change its sentence', () => {
    const t = build()
    t.notice('mic_lost')
    t.notice('audio_dropped')
    expect(t.last().noticeText).toBe(MESSAGES.text('notice.audio_dropped'))
    expect(t.last().micTrouble?.text).toBe(MESSAGES.text('notice.mic_lost'))
  })

  it('a new session (session_ready) and the end of a session (session_stopped) clear it', () => {
    const t = build()
    t.notice('mic_silent')
    t.notice('session_ready')
    expect(t.last().micTrouble).toBeNull()
    t.notice('mic_silent')
    t.notice('session_stopped')
    expect(t.last().micTrouble).toBeNull()
  })

  it('clear() of the board keeps it: the microphone is still silent', () => {
    const t = build()
    t.notice('mic_silent')
    t.services.clear()
    expect(t.last().micTrouble).not.toBeNull()
  })
})

describe('lowQuality: the sentence of low_quality_microphone while the session runs', () => {
  it('is set by the notice and cleared when a session starts or ends', () => {
    const t = build()
    expect(t.last().lowQuality).toBeNull()
    t.notice('low_quality_microphone')
    expect(t.last().lowQuality).toBe(MESSAGES.text('notice.low_quality_microphone'))
    t.notice('session_stopped')
    expect(t.last().lowQuality).toBeNull()
    t.notice('low_quality_microphone')
    t.notice('session_ready')
    expect(t.last().lowQuality).toBeNull()
  })

  it('the three notices that stay hidden do not set it', () => {
    const t = build()
    for (const code of ['audio_dropped', 'mt_fallback_active', 'partials_paused_overload'] as const) {
      t.notice(code)
      expect(t.last().lowQuality, code).toBeNull()
    }
  })

  it('V7: one short sentence and one short advice, exactly these words', () => {
    expect(MESSAGES.text('notice.low_quality_microphone')).toBe('Micro có vẻ chất lượng thấp. Thử micro có dây.')
  })

  it('says only what the contract says (a suspicion, with something to do), and is the same sentence as the probe note', () => {
    expect(MESSAGES.text('notice.low_quality_microphone')).toMatch(/có vẻ/)
    expect(MESSAGES.text('notice.low_quality_microphone')).toMatch(/micro có dây/)
  })
})

describe('speechCount: counts the source texts that arrived', () => {
  it('goes up for a partial and for a final, not for a translation or a notice', () => {
    const t = build()
    expect(t.last().speechCount).toBe(0)
    t.item({ kind: 'source_partial' })
    expect(t.last().speechCount).toBe(1)
    t.item({ kind: 'source_final', text: 'xin chào.' })
    expect(t.last().speechCount).toBe(2)
    t.item({ kind: 'translation', text: 'hello', language: 'en' })
    t.notice('audio_dropped')
    expect(t.last().speechCount).toBe(2)
  })
})
