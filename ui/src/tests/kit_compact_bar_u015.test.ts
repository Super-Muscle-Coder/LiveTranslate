// U-015 H: the time tokens are read in both units (the built style sheet writes 280ms as .28s).
import { describe, expect, it } from 'vitest'
import { cssTimeMs } from '../kit/components/CompactBar/use_block_morph'

describe('cssTimeMs', () => {
  it('280ms and .28s are both 280 ms', () => {
    expect(cssTimeMs('280ms')).toBe(280)
    expect(cssTimeMs(' .28s')).toBe(280)
    expect(cssTimeMs('0.03s')).toBe(30)
    expect(cssTimeMs('')).toBe(0)
  })
})
