import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { api, describeEndpointConformance, describeEntityConformance, schema } from '../../../shared/tests/contract_support'
import { MANAGE_GLOSSARY_UI_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  direction: 'Direction',
  installed_pack: 'InstalledPack',
  glossary_entry: 'GlossaryEntry',
  glossary_table: 'GlossaryTable',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'listPacks', workflow: 'manage_packs', endpoint: 'list_installed_http' },
    { key: 'getGlossary', workflow: 'manage_glossary', endpoint: 'get_glossary_http' },
    { key: 'saveGlossary', workflow: 'manage_glossary', endpoint: 'save_glossary' },
  ],
  { listPacks: 'none', getGlossary: ['glossary_query'], saveGlossary: ['glossary_update'] },
)

describe('the glossary inputs', () => {
  it('glossary_query is a direction (its two fields go in the query), glossary_update is a whole glossary_table', () => {
    expect(schema.clause_a_common.types.direction).toContain('source_lang')
    const queryType = schema.clause_b_engine ?? schema
    expect(JSON.stringify(queryType)).toContain('glossary_query')
    expect(CFG.queryKeys).toEqual({ source: 'source_lang', target: 'target_lang' })
    expect(api.clause_b_engine.manage_glossary.endpoints.save_glossary.input).toEqual(['glossary_update'])
  })

  it('every sentence is for a code listed in the contract', () => {
    const listed = new Set<string>(api.clause_a_common.error_codes.map((c: { code: string }) => c.code))
    for (const table of Object.values(CFG.errorMessages)) for (const code of Object.keys(table)) expect(listed.has(code), code).toBe(true)
  })
})
