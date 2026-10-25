// ===WCA-CHECKPOINT-START===
// workflow: scaffold_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T09:00:00+07:00
//
// EXPERIENCES:
//   - id: scaffold_ui-EXP-002
//     content: >
//       Launch values (#api=...&token=...) are host-environment values, so Main reads the raw fragment (R12) and hands it
//       to resolveLaunchValues. That function clears the fragment BEFORE anything is returned, hence before any client
//       that could use the network exists. Token is kept in per-tab storage so a reload (which has no fragment) works.
//       This differs from plan U-001 Viec 3, which put fragment reading in connect_engine; R12 makes that impossible.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE: []
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import type { HostLocation, SessionStore } from '../../shared/resources'
import type { ScaffoldUiConfigs } from './configs'

export type LaunchValues = { api: string; token: string }
// view: which screen set this tab shows. freshClientId: the tab was opened with a fragment, so it must not reuse a
// client_id copied from the opener's sessionStorage (the engine would close the opener's connection with 1000).
export type LaunchView = 'subtitles_only' | null
export type LaunchResult =
  | { kind: 'ok'; values: LaunchValues; view: LaunchView; freshClientId: boolean }
  | { kind: 'missing'; names: string[] }

export function resolveLaunchValues(
  rawHash: string,
  store: SessionStore,
  hostLocation: HostLocation,
  cfg: ScaffoldUiConfigs,
): LaunchResult {
  const apiPattern = new RegExp(cfg.apiPattern)
  const tokenPattern = new RegExp(cfg.tokenPattern)
  const fragment = rawHash.startsWith('#') ? rawHash.slice(1) : rawHash

  let api: string | null
  let token: string | null
  let viewText: string | null
  const fromFragment = fragment !== ''
  if (fromFragment) {
    const params = new URLSearchParams(fragment)
    api = params.get(cfg.fragmentKeys.api)
    token = params.get(cfg.fragmentKeys.token)
    viewText = params.get(cfg.fragmentKeys.view)
    // Whatever the fragment held, it must leave the address bar before anything else happens.
    hostLocation.clearFragment()
  } else {
    api = store.get(cfg.storageKeys.api)
    token = store.get(cfg.storageKeys.token)
    viewText = store.get(cfg.storageKeys.view)
  }

  const names: string[] = []
  if (api === null || !apiPattern.test(api)) names.push(cfg.fragmentKeys.api)
  if (token === null || !tokenPattern.test(token)) names.push(cfg.fragmentKeys.token)
  if (names.length > 0 || api === null || token === null) return { kind: 'missing', names }

  store.set(cfg.storageKeys.api, api)
  store.set(cfg.storageKeys.token, token)
  const view: LaunchView = viewText === cfg.subtitlesOnlyView ? 'subtitles_only' : null
  store.set(cfg.storageKeys.view, view ?? '')
  return { kind: 'ok', values: { api, token }, view, freshClientId: fromFragment }
}
