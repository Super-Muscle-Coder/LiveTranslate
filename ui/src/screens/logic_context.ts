import { createContext, useContext } from 'react'
import type { CheckMachineUiRouters } from '../logic/workflows/check_machine_ui/routers'
import type { ChooseSessionRouters } from '../logic/workflows/choose_session/routers'
import type { ConnectEngineRouters } from '../logic/workflows/connect_engine/routers'
import type { ExportDiagnosticsUiRouters } from '../logic/workflows/export_diagnostics_ui/routers'
import type { ManageGlossaryUiRouters } from '../logic/workflows/manage_glossary_ui/routers'
import type { ManagePacksUiRouters } from '../logic/workflows/manage_packs_ui/routers'
import type { ManageSettingsUiRouters } from '../logic/workflows/manage_settings_ui/routers'
import type { NativeDialogsUiRouters } from '../logic/workflows/native_dialogs_ui/routers'
import type { ShowSubtitlesRouters } from '../logic/workflows/show_subtitles/routers'

// The Routers Main hands to the screens zone. Its type is the union of every interface workflow's Routers type.
export type LogicRouters = {
  connectEngine: ConnectEngineRouters
  showSubtitles: ShowSubtitlesRouters
  chooseSession: ChooseSessionRouters
  checkMachine: CheckMachineUiRouters
  manageSettings: ManageSettingsUiRouters
  managePacks: ManagePacksUiRouters
  manageGlossary: ManageGlossaryUiRouters
  exportDiagnostics: ExportDiagnosticsUiRouters
  nativeDialogs: NativeDialogsUiRouters
}

export const LogicContext = createContext<LogicRouters | null>(null)

export function useLogic(): LogicRouters {
  const value = useContext(LogicContext)
  if (value === null) throw new Error('LogicContext is missing: Main must provide the Routers')
  return value
}
