import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { api, describeEndpointConformance, describeEntityConformance, schema } from '../../../shared/tests/contract_support'
import { MANAGE_PACKS_UI_CONFIGS as CFG } from '../configs'

describeEntityConformance(resolve(import.meta.dirname, '../entities.ts'), {
  direction: 'Direction',
  installed_pack: 'InstalledPack',
  pack_import_result: 'PackImportResult',
  removal_order: 'RemovalOrder',
  pack_check_report: 'PackCheckReport',
  license_entry: 'LicenseEntry',
})

describeEndpointConformance(
  CFG.endpoints,
  [
    { key: 'listPacks', workflow: 'manage_packs', endpoint: 'list_installed_http' },
    { key: 'uploadPack', workflow: 'manage_packs', endpoint: 'import_pack_upload' },
    { key: 'removePack', workflow: 'manage_packs', endpoint: 'remove_pack' },
    { key: 'verifyPacks', workflow: 'manage_packs', endpoint: 'verify_installed' },
    { key: 'listLicenses', workflow: 'manage_packs', endpoint: 'list_licenses' },
  ],
  { listPacks: 'none', uploadPack: ['pack_upload'], removePack: ['removal_order'], verifyPacks: 'none', listLicenses: 'none' },
)

describe('pack_upload (the contract type `bytes` is a Blob here)', () => {
  const entities = readFileSync(resolve(import.meta.dirname, '../entities.ts'), 'utf8')

  it('has exactly the fields file_name and content', () => {
    expect(schema.clause_a_common.types.pack_upload).toBe('object { file_name: string, content: bytes }')
    const block = /export type PackUpload = \{([\s\S]*?)\}/.exec(entities)?.[1] ?? ''
    expect(block.replace(/\/\/.*$/gm, '').split('\n').map((l) => l.trim()).filter(Boolean)).toEqual(['file_name: string', 'content: Blob'])
  })

  it('travels as a multipart upload whose parts are named like the fields', () => {
    expect(api.clause_b_engine.manage_packs.endpoints.import_pack_upload.form).toBe('http_upload')
    expect(CFG.uploadParts).toEqual({ file: 'content', fileName: 'file_name' })
  })
})

describe('the error codes of the operations are the contract ones', () => {
  it('every sentence is for a code listed in the contract', () => {
    const listed = new Set<string>(api.clause_a_common.error_codes.map((c: { code: string }) => c.code))
    for (const table of Object.values(CFG.errorMessages)) for (const code of Object.keys(table)) expect(listed.has(code), code).toBe(true)
  })
})
