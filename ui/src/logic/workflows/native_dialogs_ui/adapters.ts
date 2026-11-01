import type { NativeChannel } from '../../shared/resources'
import { classifyResponse, readNothing, readNullableString, readObject } from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { NativeDialogsUiConfigs } from './configs'
import type { OpenSystemSettingsInput, PathReply, PickSavePathInput } from './entities'

const TAG = 'native_dialogs_ui'

// "object { path: string|null }": the key must be there; a missing key is not the same as null.
function readPathReply(x: unknown): Read<PathReply> {
  const p = 'path_reply'
  const o = readObject(x, p)
  if (!o.ok) return o
  if (!('path' in o.value)) return { ok: false, reason: `${p}.path: missing` }
  const path = readNullableString(o.value, 'path', p)
  if (!path.ok) return path
  return { ok: true, value: { path: path.value } }
}

export function createNativeDialogsUiAdapters(resources: { native: NativeChannel }, cfg: NativeDialogsUiConfigs) {
  return {
    isAvailable(): boolean {
      return resources.native.isAvailable()
    },

    subscribe(listener: () => void): () => void {
      return resources.native.subscribe(listener)
    },

    async pickPackArchive(): Promise<CallResult<PathReply>> {
      const ep = cfg.entries.pickPackArchive
      const t = await resources.native.call(ep.address, null)
      return classifyResponse(TAG, 'pick_pack_archive', ep.labels, t, readPathReply)
    },

    async pickSavePath(input: PickSavePathInput): Promise<CallResult<PathReply>> {
      const ep = cfg.entries.pickSavePath
      const t = await resources.native.call(ep.address, input.suggested_name)
      return classifyResponse(TAG, 'pick_save_path', ep.labels, t, readPathReply)
    },

    async openSystemSettings(input: OpenSystemSettingsInput): Promise<CallResult<null>> {
      const ep = cfg.entries.openSystemSettings
      const t = await resources.native.call(ep.address, input.target)
      return classifyResponse(TAG, 'open_system_settings', ep.labels, t, readNothing)
    },
  }
}

export type NativeDialogsUiAdapters = ReturnType<typeof createNativeDialogsUiAdapters>
