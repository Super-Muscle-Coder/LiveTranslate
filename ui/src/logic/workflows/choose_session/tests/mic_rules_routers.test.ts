// U-025 (N7): the pure rules moved from screens reach the screens through the Routers (no call to the engine).
import { describe, expect, it } from 'vitest'
import { build } from './support'

describe('the Routers hand over the mic facts and the clock rules', () => {
  it('initialMicFacts is empty and the reducer replaces the start fact', () => {
    const { routers } = build()
    const facts = routers.initialMicFacts()
    expect(facts).toEqual({ probe: null, start: null })
    const refused = { kind: 'unreachable', message: 'x' } as const
    expect(routers.micFactsReducer(facts, { type: 'start_done', result: refused }).start).toBe(refused)
    expect(routers.micIssueOf(facts, null)).toBeNull()
  })
  it('the clock reads the session code', () => {
    const { routers } = build()
    expect(routers.sessionStartMs('s20261020T095300-a1b2')).toBe(Date.UTC(2026, 9, 20, 9, 53, 0))
    expect(routers.sessionStartMs('bad')).toBeNull()
    expect(routers.formatElapsed(3_723_000)).toBe('01:02:03')
  })
})
