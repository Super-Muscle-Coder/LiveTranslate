// Plan U-005 Viec 1/3: the three js_bridge entries of native_dialogs, with a fake channel to the bridge.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { FakeNativeChannel, MESSAGES, errorBody, labelled, ok, unreachable } from '../../../shared/tests/fakes'
import { createNativeDialogsUiAdapters } from '../adapters'
import { NATIVE_DIALOGS_UI_CONFIGS as CFG } from '../configs'
import { createNativeDialogsUiRouters, nativePickOf } from '../routers'
import { createNativeDialogsUiServices } from '../services'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

function build(handler?: ConstructorParameters<typeof FakeNativeChannel>[1], available = true) {
  const native = new FakeNativeChannel(available, handler)
  const adapters = createNativeDialogsUiAdapters({ native }, CFG)
  const routers = createNativeDialogsUiRouters(createNativeDialogsUiServices(adapters, CFG, MESSAGES))
  return { native, adapters, routers }
}

describe('Adapters: one case per declared label and per way to break the contract', () => {
  it.each([
    ['pickPackArchive', 'pick_pack_archive'],
    ['pickSavePath', 'pick_save_path'],
  ] as const)('%s: a path is ok, and the bridge function called is %s', async (name, address) => {
    const t = build(() => ok({ path: 'C:\\x\\pack.zip' }))
    const r = name === 'pickPackArchive' ? await t.adapters.pickPackArchive() : await t.adapters.pickSavePath({ suggested_name: 'a.zip' })
    expect(r).toEqual({ kind: 'ok', label: 200, data: { path: 'C:\\x\\pack.zip' } })
    expect(t.native.calls[0]?.address).toBe(address)
  })

  it('the arguments are exactly the contract inputs: none, the suggested name, the target', async () => {
    const t = build(() => ok({ path: null }))
    await t.adapters.pickPackArchive()
    await t.adapters.pickSavePath({ suggested_name: 'diagnostics-1.zip' })
    t.native.handler = () => ok(null)
    await t.adapters.openSystemSettings({ target: 'microphone_privacy' })
    expect(t.native.calls).toEqual([
      { address: 'pick_pack_archive', argument: null },
      { address: 'pick_save_path', argument: 'diagnostics-1.zip' },
      { address: 'open_system_settings', argument: 'microphone_privacy' },
    ])
  })

  it('closing the dialog ({path: null}) is an ok answer, not an error', async () => {
    const r = await build(() => ok({ path: null })).adapters.pickPackArchive()
    expect(r).toEqual({ kind: 'ok', label: 200, data: { path: null } })
  })

  it('label 500 with ERR_INTERNAL is a declared error', async () => {
    const r = await build(() => labelled(500, errorBody('ERR_INTERNAL'))).adapters.pickSavePath({ suggested_name: 'a.zip' })
    expect(r.kind).toBe('declared_error')
  })

  it('open_system_settings: null is ok', async () => {
    const r = await build(() => ok(null)).adapters.openSystemSettings({ target: 'microphone_privacy' })
    expect(r).toEqual({ kind: 'ok', label: 200, data: null })
  })

  it('no bridge / a bridge that threw is unreachable', async () => {
    expect((await build(() => unreachable).adapters.pickPackArchive()).kind).toBe('unreachable')
  })

  it('a label the contract does not declare is a contract violation', async () => {
    expect((await build(() => labelled(404, errorBody('ERR_NOT_FOUND'))).adapters.pickPackArchive()).kind).toBe('contract_violation')
  })

  it.each([
    ['the key path is missing', {}],
    ['path is a number', { path: 7 }],
    ['the answer is a list', []],
    ['the answer is null', null],
  ])('%s: contract violation', async (_name, body) => {
    expect((await build(() => ok(body)).adapters.pickPackArchive()).kind).toBe('contract_violation')
  })

  it('an error object whose code is not the one declared for the label (ERR_VALIDATION) is a contract violation', async () => {
    const r = await build(() => labelled(500, errorBody('ERR_VALIDATION'))).adapters.pickPackArchive()
    expect(r.kind).toBe('contract_violation')
  })

  it('an error object without details is a contract violation (the error_body shape is whole)', async () => {
    const r = await build(() => labelled(500, { code: 'ERR_INTERNAL', message: 'x' })).adapters.pickPackArchive()
    expect(r.kind).toBe('contract_violation')
  })

  it('extra fields in a 200 answer are dropped', async () => {
    const r = await build(() => ok({ path: 'a.zip', extra: 1 })).adapters.pickPackArchive()
    expect(r).toEqual({ kind: 'ok', label: 200, data: { path: 'a.zip' } })
  })
})

describe('Services and Routers', () => {
  it('a chosen path is passed on; cancelling gives path null', async () => {
    expect(await build(() => ok({ path: 'D:\\p.zip' })).routers.pickPackArchive()).toEqual({ kind: 'ok', view: { path: 'D:\\p.zip' } })
    expect(await build(() => ok({ path: null })).routers.pickPackArchive()).toEqual({ kind: 'ok', view: { path: null } })
  })

  it('a bridge error shows the workflow sentence, never the bridge message', async () => {
    const body = { code: 'ERR_INTERNAL', message: 'Traceback C:\\secret\\path', details: null }
    const r = await build(() => labelled(500, body)).routers.pickPackArchive()
    expect(r).toMatchObject({ kind: 'rejected', origin: 'system', code: 'ERR_INTERNAL', message: MESSAGES.text(CFG.dialogFailedText) })
    expect(JSON.stringify(r)).not.toContain('secret')
  })

  it('no bridge: the sentence of the operation (not the one about the engine connection)', async () => {
    const r = await build(() => unreachable).routers.pickPackArchive()
    expect(r).toEqual({ kind: 'unreachable', message: MESSAGES.text(CFG.dialogFailedText) })
    expect(r.kind === 'unreachable' && r.message).not.toBe(MESSAGES.unreachable)
  })

  it('open_system_settings failing says to open the page by hand', async () => {
    const r = await build(() => labelled(500, errorBody('ERR_INTERNAL'))).routers.openMicrophoneSettings()
    expect(r).toMatchObject({ kind: 'rejected', message: MESSAGES.text(CFG.settingsFailedText) })
  })

  it('open_system_settings sends the contract target, microphone_privacy', async () => {
    const t = build(() => ok(null))
    expect(await t.routers.openMicrophoneSettings()).toEqual({ kind: 'ok', view: { opened: true } })
    expect(t.native.calls[0]).toEqual({ address: 'open_system_settings', argument: 'microphone_privacy' })
  })

  it('an empty suggested name is refused before the bridge is called', async () => {
    const t = build()
    const r = await t.routers.pickSavePath('   ')
    expect(r).toMatchObject({ kind: 'rejected', origin: 'input' })
    expect(t.native.calls).toEqual([])
  })

  it('availability is asked again every time (the bridge can appear after the page loaded) and listeners hear it', () => {
    const t = build(undefined, false)
    expect(t.routers.isAvailable()).toBe(false)
    const heard = vi.fn()
    const stop = t.routers.subscribe(heard)
    t.native.appear()
    expect(heard).toHaveBeenCalledOnce()
    expect(t.routers.isAvailable()).toBe(true)
    stop()
    t.native.appear()
    expect(heard).toHaveBeenCalledOnce()
  })
})

describe('nativePickOf: what the other workflows are given', () => {
  it('a path, a cancel, and a failure with the sentence', () => {
    expect(nativePickOf({ kind: 'ok', view: { path: 'E:\\a.zip' } })).toEqual({ kind: 'path', path: 'E:\\a.zip' })
    expect(nativePickOf({ kind: 'ok', view: { path: null } })).toEqual({ kind: 'cancelled' })
    expect(nativePickOf({ kind: 'ok', view: { path: '' } })).toEqual({ kind: 'cancelled' })
    expect(nativePickOf({ kind: 'unreachable', message: 'S' })).toEqual({ kind: 'failed', message: 'S' })
    expect(nativePickOf({ kind: 'contract_violation', message: 'S' })).toEqual({ kind: 'failed', message: 'S' })
    expect(nativePickOf({ kind: 'rejected', origin: 'system', code: 'ERR_INTERNAL', message: 'S', fieldErrors: {} })).toEqual({ kind: 'failed', message: 'S' })
  })
})
