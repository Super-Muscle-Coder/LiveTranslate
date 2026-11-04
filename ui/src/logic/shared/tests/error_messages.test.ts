import { describe, expect, it } from 'vitest'
import { createTranslator } from '../i18n/translator'
import { createResultMessages } from '../messages'
import { sentenceForError, sentenceForErrorKey, systemRejection, unreachableMessage } from '../results'
import { api } from './contract_support'

const MESSAGES = createResultMessages(createTranslator('vi'))
const contractCodes = (api.clause_a_common.error_codes as Array<{ code: string }>).map((e) => e.code)

describe('the common error sentences (plan U-004 E1)', () => {
  it('has a sentence for exactly the contract error_codes: none missing, none extra', () => {
    expect(Object.keys(MESSAGES.errors).sort()).toEqual([...contractCodes].sort())
  })

  it('every sentence is non-empty text, different from the other codes', () => {
    const texts = Object.values(MESSAGES.errors)
    for (const text of texts) expect(text.trim().length).toBeGreaterThan(10)
    expect(new Set(texts).size).toBe(texts.length)
  })

  it('has three own sentences for connection lost, waiting too long and a broken contract', () => {
    const three = [MESSAGES.unreachable, MESSAGES.timedOut, MESSAGES.contractViolation]
    expect(new Set(three).size).toBe(3)
    for (const text of three) expect(text.trim().length).toBeGreaterThan(10)
  })

  it('a per-call override wins; a code the table has comes from the table; an unknown code reads as a contract violation', () => {
    expect(sentenceForError('ERR_CONFLICT', { ERR_CONFLICT: 'riêng' }, MESSAGES)).toBe('riêng')
    expect(sentenceForErrorKey('ERR_CONFLICT', { ERR_CONFLICT: 'session.error.conflict' }, MESSAGES)).toBe(MESSAGES.text('session.error.conflict'))
    expect(sentenceForError('ERR_CONFLICT', {}, MESSAGES)).toBe(MESSAGES.errors.ERR_CONFLICT)
    expect(sentenceForError('ERR_NOT_A_CODE', {}, MESSAGES)).toBe(MESSAGES.contractViolation)
  })

  it('waiting too long is told apart from losing the connection', () => {
    expect(unreachableMessage('AbortError', MESSAGES)).toBe(MESSAGES.timedOut)
    expect(unreachableMessage('TimeoutError', MESSAGES)).toBe(MESSAGES.timedOut)
    expect(unreachableMessage('NetworkError', MESSAGES)).toBe(MESSAGES.unreachable)
  })

  it('a rejected result keeps the engine details only when there are some', () => {
    const withDetails = systemRejection({ code: 'ERR_PACK_INVALID', message: 'm', details: 'cal_vi.wav: 3 s' }, 'câu')
    expect(withDetails).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_PACK_INVALID', details: 'cal_vi.wav: 3 s' })
    expect('details' in systemRejection({ code: 'ERR_PACK_INVALID', message: 'm', details: null }, 'câu')).toBe(false)
  })
})
