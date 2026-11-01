// createNativeChannel: the bridge of the application window (global `pywebview`, event `pywebviewready`). Plan U-005 Viec 1.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createNativeChannel } from '../adapters'
import { SCAFFOLD_UI_CONFIGS as CFG } from '../configs'

afterEach(() => vi.unstubAllGlobals())

const bridge = (api: Record<string, unknown>) => vi.stubGlobal('pywebview', { api })

describe('availability is read at every use (the bridge can come after the page loaded)', () => {
  it('no pywebview at all: not available, and a call is "unreachable" with only the kind of failure', async () => {
    const channel = createNativeChannel(CFG)
    expect(channel.isAvailable()).toBe(false)
    expect(await channel.call('pick_pack_archive', null)).toEqual({ kind: 'unreachable', reason: 'NoBridge' })
  })

  it('pywebview present but its api not filled in yet: not available', () => {
    vi.stubGlobal('pywebview', {})
    expect(createNativeChannel(CFG).isAvailable()).toBe(false)
    bridge({})
    expect(createNativeChannel(CFG).isAvailable()).toBe(false)
  })

  it('the same channel sees the bridge once it appears, and the event tells the listener', () => {
    const channel = createNativeChannel(CFG)
    const heard = vi.fn()
    const stop = channel.subscribe(heard)
    expect(channel.isAvailable()).toBe(false)
    bridge({ pick_pack_archive: () => Promise.resolve({ path: null }) })
    dispatchEvent(new Event('pywebviewready'))
    expect(heard).toHaveBeenCalledOnce()
    expect(channel.isAvailable()).toBe(true)
    stop()
    dispatchEvent(new Event('pywebviewready'))
    expect(heard).toHaveBeenCalledOnce()
  })
})

describe('call', () => {
  it('a result is label 200 with the body as the bridge returned it', async () => {
    bridge({ pick_pack_archive: () => Promise.resolve({ path: 'C:\\a.zip' }), open_system_settings: () => Promise.resolve(null) })
    const channel = createNativeChannel(CFG)
    expect(await channel.call('pick_pack_archive', null)).toEqual({ kind: 'response', label: 200, body: { path: 'C:\\a.zip' } })
    expect(await channel.call('open_system_settings', 'microphone_privacy')).toEqual({ kind: 'response', label: 200, body: null })
  })

  it('the argument reaches the bridge function, and no argument means none', async () => {
    const save = vi.fn(() => Promise.resolve({ path: null }))
    const pick = vi.fn(() => Promise.resolve({ path: null }))
    bridge({ pick_save_path: save, pick_pack_archive: pick })
    const channel = createNativeChannel(CFG)
    await channel.call('pick_save_path', 'diagnostics.zip')
    await channel.call('pick_pack_archive', null)
    expect(save).toHaveBeenCalledWith('diagnostics.zip')
    expect(pick).toHaveBeenCalledWith()
  })

  it('a function is called as a method of api (python bridges need their api object)', async () => {
    const api = {
      tag: 'api',
      pick_pack_archive(this: { tag: string }) {
        return Promise.resolve({ path: this.tag })
      },
    }
    bridge(api)
    expect(await createNativeChannel(CFG).call('pick_pack_archive', null)).toEqual({ kind: 'response', label: 200, body: { path: 'api' } })
  })

  it('an error object the bridge RETURNED is label 500 (the bridge does not throw)', async () => {
    const error = { code: 'ERR_INTERNAL', message: 'x', details: null }
    bridge({ pick_pack_archive: () => Promise.resolve(error) })
    expect(await createNativeChannel(CFG).call('pick_pack_archive', null)).toEqual({ kind: 'response', label: 500, body: error })
  })

  it('a bridge that throws is "unreachable" and the exception text is not kept (it can hold a path)', async () => {
    bridge({ pick_pack_archive: () => Promise.reject(new Error('C:\\Users\\An\\secret')) })
    const result = await createNativeChannel(CFG).call('pick_pack_archive', null)
    expect(result).toEqual({ kind: 'unreachable', reason: 'BridgeError' })
    expect(JSON.stringify(result)).not.toContain('secret')
  })

  it('a bridge that throws at once (not a promise) is also "unreachable"', async () => {
    bridge({
      pick_pack_archive: () => {
        throw new Error('boom')
      },
    })
    expect(await createNativeChannel(CFG).call('pick_pack_archive', null)).toEqual({ kind: 'unreachable', reason: 'BridgeError' })
  })

  it('a function the bridge does not have is "unreachable"', async () => {
    bridge({ pick_pack_archive: () => Promise.resolve({ path: null }) })
    expect(await createNativeChannel(CFG).call('pick_save_path', 'a.zip')).toEqual({ kind: 'unreachable', reason: 'NoBridge' })
  })
})
