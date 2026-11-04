// Plan U-004 L1: the notice mic_silent comes with the Windows microphone permission guide; no other notice does.
import { describe, expect, it } from 'vitest'
import { MESSAGES } from '../../../shared/tests/fakes'
import type { NoticeCodeName } from '../../../shared/frames'
import { createShowSubtitlesAdapters } from '../adapters'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'
import type { StreamFrame } from '../../../shared/frames'
import type { SubtitleBoardView } from '../entities'
import { createShowSubtitlesServices } from '../services'
import { inertResources } from './support'

const SESSION = 's20261027T090000-a1b2'

function board() {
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
  return {
    services,
    last: () => views[views.length - 1] as SubtitleBoardView,
    notice(code: NoticeCodeName) {
      seq += 1
      const frame: StreamFrame = {
        seq,
        channel: 'notice',
        engine_wall_ms: 1,
        subtitle: null,
        notice: { session_id: SESSION, level: 'warn', code, detail: null, stream_ms: null },
      }
      for (const l of listeners) l(frame)
    },
  }
}

describe('L1: the guide beside a notice', () => {
  it('mic_silent carries the guide of the layer', () => {
    const t = board()
    t.notice('mic_silent')
    expect(t.last().noticeGuide).toEqual(MESSAGES.guides.micPermission)
    expect(t.last().noticeText).toBe(MESSAGES.text('notice.mic_silent'))
  })

  it('every other notice carries none, and a later notice takes the guide away', () => {
    for (const code of Object.keys(CFG.notices) as NoticeCodeName[]) {
      if (code === 'mic_silent') continue
      // the two lane notices say nothing and leave the board as it was (U-007a): they neither show nor clear a guide
      if (code === 'lane_ready' || code === 'lane_switched') continue
      const t = board()
      t.notice('mic_silent')
      t.notice(code)
      expect(t.last().noticeGuide, code).toBeNull()
    }
  })

  it('"Xóa phụ đề" clears the guide with the notice', () => {
    const t = board()
    t.notice('mic_silent')
    t.services.clear()
    expect(t.last()).toMatchObject({ noticeText: null, noticeGuide: null })
  })

  it('the mic_silent sentence points to the Windows permission of desktop apps', () => {
    expect(MESSAGES.text('notice.mic_silent')).toContain('quyền micro của Windows')
  })
})
