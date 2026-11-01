// Test double for the Routers of native_dialogs_ui, as the screens see them. Default: a browser (no bridge).
import { vi } from 'vitest'
import type { NativeDialogsUiRouters, ViewResult, PickedPathView, SettingsOpenedView } from '../../logic/workflows/native_dialogs_ui/routers'

export function fakeNativeDialogs(
  over: {
    available?: boolean
    openMicrophoneSettings?: () => Promise<ViewResult<SettingsOpenedView>>
    pickPackArchive?: () => Promise<ViewResult<PickedPathView>>
  } = {},
) {
  let available = over.available ?? false
  const listeners = new Set<() => void>()
  const routers = {
    isAvailable: vi.fn(() => available),
    subscribe: vi.fn((listener: () => void) => {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    }),
    pickPackArchive: vi.fn(over.pickPackArchive ?? (async (): Promise<ViewResult<PickedPathView>> => ({ kind: 'ok', view: { path: null } }))),
    pickSavePath: vi.fn(async (): Promise<ViewResult<PickedPathView>> => ({ kind: 'ok', view: { path: null } })),
    openMicrophoneSettings: vi.fn(over.openMicrophoneSettings ?? (async (): Promise<ViewResult<SettingsOpenedView>> => ({ kind: 'ok', view: { opened: true } }))),
  }
  return {
    routers: routers as unknown as NativeDialogsUiRouters,
    mocks: routers,
    // the bridge appears after the page painted
    appear() {
      available = true
      for (const listener of [...listeners]) listener()
    },
  }
}
