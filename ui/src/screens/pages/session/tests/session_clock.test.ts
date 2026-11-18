// U-015 (third note): the clock of a session is built from its code, with no call to the engine.
import { describe, expect, it } from 'vitest'
import { formatElapsed, sessionStartMs } from '../session_clock'

describe('sessionStartMs: the start of the session from its code (formats.id: s + yyyymmddThhmmss UTC + - + 4 hex)', () => {
  it('reads the example of the contract', () => {
    expect(sessionStartMs('s20261020T095300-a1b2')).toBe(Date.UTC(2026, 9, 20, 9, 53, 0))
  })
  it('is UTC, whatever the time zone of the machine', () => {
    expect(new Date(sessionStartMs('s20260101T000000-0000') as number).toISOString()).toBe('2026-01-01T00:00:00.000Z')
  })
  it('a text that is not a session code gives null (nothing is drawn): wrong prefix, short, upper-case hex, no suffix, a date that does not exist', () => {
    for (const bad of ['', 'x20261020T095300-a1b2', 's20261020T0953-a1b2', 's20261020T095300-A1B2', 's20261020T095300', 's20261320T095300-a1b2', 's20260231T095300-a1b2', 's20261020T250000-a1b2']) {
      expect(sessionStartMs(bad)).toBeNull()
    }
  })
})

describe('formatElapsed: hh:mm:ss', () => {
  it('counts seconds, minutes and hours', () => {
    expect(formatElapsed(0)).toBe('00:00:00')
    expect(formatElapsed(999)).toBe('00:00:00')
    expect(formatElapsed(1000)).toBe('00:00:01')
    expect(formatElapsed(59_999)).toBe('00:00:59')
    expect(formatElapsed(60_000)).toBe('00:01:00')
    expect(formatElapsed(3_661_000)).toBe('01:01:01')
  })
  it('hours go past two digits instead of wrapping; a clock behind the start shows zero', () => {
    expect(formatElapsed(100 * 3_600_000)).toBe('100:00:00')
    expect(formatElapsed(-5000)).toBe('00:00:00')
  })
})
