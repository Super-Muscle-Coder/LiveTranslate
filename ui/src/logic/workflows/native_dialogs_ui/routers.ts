import { assertNever } from '../../shared/results'
import type { InputFormatCode, ViewResult } from '../../shared/results'
import type { NativePick } from '../../shared/resources'
import type { PickedPathView, SettingsOpenedView } from './entities'
import type { NativeDialogsUiServices } from './services'

export function createNativeDialogsUiRouters(services: NativeDialogsUiServices) {
  return {
    isAvailable(): boolean {
      return services.isAvailable()
    },

    // The listener is called each time the bridge becomes available. Returns the unsubscribe function.
    subscribe(listener: () => void): () => void {
      return services.subscribe(listener)
    },

    pickPackArchive(): Promise<ViewResult<PickedPathView>> {
      return services.pickPackArchive()
    },

    // The name is only a suggestion; the bridge cleans it. It must not be empty.
    pickSavePath(suggestedName: string): Promise<ViewResult<PickedPathView>> {
      const errors: Record<string, InputFormatCode> = {}
      if (suggestedName.trim() === '') errors.suggestedName = 'required'
      if (Object.keys(errors).length > 0) return Promise.resolve(services.rejectInput(errors))
      return services.pickSavePath(suggestedName)
    },

    openMicrophoneSettings(): Promise<ViewResult<SettingsOpenedView>> {
      return services.openMicrophoneSettings()
    },
  }
}

// What the other interface workflows are given instead of this workflow's Routers (R2): Main wires the port with this.
export function nativePickOf(result: ViewResult<PickedPathView>): NativePick {
  switch (result.kind) {
    case 'ok':
      return result.view.path === null || result.view.path === '' ? { kind: 'cancelled' } : { kind: 'path', path: result.view.path }
    case 'rejected':
    case 'unreachable':
    case 'contract_violation':
      return { kind: 'failed', message: result.message }
    default:
      return assertNever(result)
  }
}

// Everything the screens zone needs, importable from this file only (R8).
export type NativeDialogsUiRouters = ReturnType<typeof createNativeDialogsUiRouters>
export type { ViewResult } from '../../shared/results'
export type { PickedPathView, SettingsOpenedView } from './entities'
