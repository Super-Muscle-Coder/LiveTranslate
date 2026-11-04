// Plan U-004 L1-L3: the Windows microphone permission guide beside the microphone test.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, ok } from '../../../shared/tests/fakes'
import { CHOOSE_SESSION_CONFIGS as CFG } from '../configs'
import { build } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const body = (status: string, rms: number | null, bluetooth = false) =>
  ok({ status, rms_dbfs: rms, native_sample_rate: 48000, low_quality_bluetooth_suspected: bluetooth })

async function probeWith(status: string, rms: number | null, bluetooth = false) {
  const t = build({ probe: () => body(status, rms, bluetooth) })
  await t.routers.prepare()
  const r = await t.routers.probe({ deviceId: '' })
  if (r.kind !== 'ok') throw new Error('probe did not succeed')
  return r.view
}

describe('L1: when the permission guide is shown beside the microphone test', () => {
  it('digital_silence and open_failed carry the guide the layer gave; ok and too_quiet carry none', async () => {
    expect((await probeWith('digital_silence', -120)).guide).toEqual(MESSAGES.guides.micPermission)
    expect((await probeWith('open_failed', null)).guide).toEqual(MESSAGES.guides.micPermission)
    expect((await probeWith('ok', -25)).guide).toBeNull()
    expect((await probeWith('too_quiet', -55)).guide).toBeNull()
  })

  it('the digital-silence sentence names the likely cause (the Windows permission), not a browser permission', async () => {
    const view = await probeWith('digital_silence', -120)
    expect(view.statusText).toContain('quyền micro')
    expect(view.statusText.toLowerCase()).not.toContain('trình duyệt')
  })
})

describe('L3: the reminder and the Bluetooth advice', () => {
  it('the set-up view always carries "Hãy nói bình thường trong lúc thử."', async () => {
    const t = build({})
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.probeReminder).toBe('Hãy nói bình thường trong lúc thử.')
    expect(MESSAGES.text(CFG.probeReminder)).toBe('Hãy nói bình thường trong lúc thử.')
  })

  it('a suspected Bluetooth micro is told to use a wired or the built-in micro', async () => {
    const view = await probeWith('ok', -25, true)
    expect(view.qualityNote).toBe('Micro có vẻ chất lượng thấp. Thử micro có dây.') // V7: the same words as the session notice
    expect(view.qualityNote!.length).toBeLessThan(60) // V7: one short sentence + one short advice
  })
})

// U-006d T2-T4: one card, one short sentence naming both possible causes, no claim that the permission is blocked.
describe('U-006d: the microphone card sentence and the set-up view', () => {
  const SENTENCE = 'Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra.'

  it('open_failed says one short sentence; the set-up view carries the same sentence and the guide for the card of "Bắt đầu"', async () => {
    expect((await probeWith('open_failed', null)).statusText).toBe(SENTENCE)
    const t = build({})
    const r = await t.routers.prepare()
    expect(r.kind === 'ok' && r.view.micBlocked).toEqual({ text: SENTENCE, guide: MESSAGES.guides.micPermission })
  })

  it('the sentence is a maybe (the engine cannot tell the causes apart), and none of the old long advice is left in the Configs', () => {
    expect(MESSAGES.text(CFG.probeTexts.open_failed.text)).toMatch(/^Có thể /)
    const all = JSON.stringify(CFG)
    for (const gone of ['Hãy chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới', 'kiểm tra quyền micro của Windows', 'Không mở được micro đã chọn']) {
      expect(all).not.toContain(gone)
    }
    expect(MESSAGES.text('session.error.device_unavailable')).toBe(SENTENCE)
  })
})
