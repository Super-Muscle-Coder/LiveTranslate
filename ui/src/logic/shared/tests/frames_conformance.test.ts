import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { describeEntityConformance, schema } from './contract_support'

describeEntityConformance(resolve(import.meta.dirname, '../frames.ts'), {
  stream_message: 'StreamFrame',
  display_item: 'FrameItem',
  session_notice: 'FrameNotice',
  notice_code: 'NoticeCodeName',
  session_transcript: 'FrameTranscript',
})

describe('frames.ts', () => {
  it('is written against the approved 2.3.0', () => {
    expect(schema.schema_version).toBe('2.3.0')
  })
})
