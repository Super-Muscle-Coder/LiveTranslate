import { describe, expect, it } from 'vitest'
import { fromSchema, schema } from '../../../shared/tests/contract_support'
import { SHOW_SUBTITLES_CONFIGS as CFG } from '../configs'

describe('Configs match data_schema.yaml', () => {
  it('has a notice entry for exactly the contract notice_codes', () => {
    const typed = fromSchema('notice_code')
    expect(typed.shape.kind).toBe('literals')
    const codes = typed.shape.kind === 'literals' ? typed.shape.values : []
    expect(Object.keys(CFG.notices).sort()).toEqual([...codes].sort())
  })

  it('the contract says level error with recognition_failed / translation_failed means the session stopped', () => {
    const comments = JSON.stringify(schema.clause_a_common)
    expect(comments.includes('translation_failed')).toBe(true)
    expect(CFG.notices.recognition_failed.effect).toBe('ended')
    expect(CFG.notices.translation_failed.effect).toBe('ended')
  })

  it('the session id pattern accepts the contract format and rejects others', () => {
    const p = new RegExp(CFG.sessionIdPattern)
    expect(p.test('s20261025T090000-a1b2')).toBe(true)
    expect(p.test('s20261025T090000-A1B2')).toBe(false)
    expect(p.test('x')).toBe(false)
  })
})
