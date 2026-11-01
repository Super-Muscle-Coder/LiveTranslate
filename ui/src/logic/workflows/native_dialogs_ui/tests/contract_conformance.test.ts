import { describe, expect, it } from 'vitest'
import { api } from '../../../shared/tests/contract_support'
import { NATIVE_DIALOGS_UI_CONFIGS as CFG } from '../configs'

const entries: Record<string, any> = api.clause_a_common.cross_cutting.native_dialogs.entries

const KEYS = { pickPackArchive: 'pick_pack_archive', pickSavePath: 'pick_save_path', openSystemSettings: 'open_system_settings' } as const

describe('Configs against api_contract.yaml cross_cutting.native_dialogs', () => {
  it('the contract has exactly these three entries, all form js_bridge', () => {
    expect(Object.keys(entries).sort()).toEqual(Object.values(KEYS).sort())
    for (const entry of Object.values(entries)) expect(entry.form).toBe('js_bridge')
  })

  it.each(Object.entries(KEYS))('%s: address and labels equal the contract', (key, name) => {
    const entry = entries[name]
    const mine = CFG.entries[key as keyof typeof KEYS]
    expect(mine.address).toBe(entry.address)
    const labels: Record<string, string> = {}
    for (const [label, out] of Object.entries(entry.output)) {
      labels[label] = (out as any).code ?? 'ok'
    }
    expect(mine.labels).toEqual(labels)
  })

  it('the settings target is the literal the contract names', () => {
    expect(entries.open_system_settings.input.target).toBe(`'${CFG.microphonePrivacyTarget}'`)
  })

  it('the input of pick_save_path is a string named suggested_name, and pick_pack_archive takes none', () => {
    expect(entries.pick_save_path.input).toEqual({ suggested_name: 'string' })
    expect(entries.pick_pack_archive.input).toBe('none')
  })

  it('both pick entries answer an object with a path that can be null', () => {
    for (const name of ['pick_pack_archive', 'pick_save_path']) expect(entries[name].output['200'].type).toBe('object { path: string|null }')
  })
})
