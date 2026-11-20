// ===WCA-CHECKPOINT-START===
// workflow: scaffold_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: scaffold_ui-EXP-001
//     content: >
//       scaffold_ui/adapters.ts is the only place in the layer that touches fetch, WebSocket, sessionStorage, location and history
//       (R4/R5 exemption in eslint.config.js). It classifies nothing against the contract; it only sends, receives and
//       reports "unreachable". Browsers hide the status of a failed WebSocket handshake, so a socket that never opened
//       is reported with wasOpen=false and the caller must probe over HTTP to learn why.
//
//   - id: scaffold_ui-EXP-002
//     content: >
//       U-003 adds three resources: createUploadClient (XMLHttpRequest: multipart, token in the header only, progress, "all
//       sent", only the kind of failure reported), createVisibilitySource (visibilitychange bubbles from the document to the
//       window, so the global listener hears it; document itself stays forbidden here) and createSignal (an in-memory
//       one-way signal between two workflows that must not import each other).
//
//   - id: scaffold_ui-EXP-003
//     content: >
//       U-005 adds createNativeChannel. It reaches the application window's bridge through the bare global `pywebview` (eslint
//       forbids `window` and `globalThis` here) and the event `pywebviewready`; nothing is read once and kept, because the
//       bridge appears after the page loads. It reports like a network call (200 = what the bridge returned, 500 = an error
//       object the bridge RETURNED, unreachable = no bridge or it threw; the exception text is dropped).
//
//   - id: scaffold_ui-EXP-004
//     derived_from: scaffold_ui-EXP-002    # the id this entry had in the Services block before the two blocks were merged (C-002, 20/11/2026)
//     content: >
//       Launch values (#api=...&token=...) are host-environment values, so Main reads the raw fragment (R12) and hands it
//       to resolveLaunchValues. That function clears the fragment BEFORE anything is returned, hence before any client
//       that could use the network exists. Token is kept in per-tab storage so a reload (which has no fragment) works.
//       This differs from plan U-001 Viec 3, which put fragment reading in connect_engine; R12 makes that impossible.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [scaffold_ui-EV-003]
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. upload.test.ts 10 tests with a fake request object (form parts, header, timeout, progress only when the length
//       is known, status + parsed body, three failure kinds). Real engine: four real packs uploaded through it (see manage_packs_ui).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [scaffold_ui-EV-001]
//       2026-10-25 (U-002): localStorage and indexedDB are forbidden in this file by eslint (finding F1 of U-001): a
//       temporary localStorage.setItem here failed `eslint` with no-restricted-globals; restored. Per-call
//       timeouts replace the single 5 s (plan Q5). (createWindowOpener was removed in U-006e: no second subtitle window.)
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//
// NOTES:
//   - content: >
//       C-002 (20/11/2026): the two checkpoint blocks of this workflow (Services and Adapters) were merged into this one, as protocol 07 allows one
//       block per workflow. EXP-001..003 and both EVIDENCE entries come from the former Adapters block; the former Services EXP-002 is now EXP-004.
//     written_at: 2026-11-20
// ===WCA-CHECKPOINT-END===
import type { HostLocation, SessionStore } from '../../shared/resources'
import type { ScaffoldUiConfigs } from './configs'

export type LaunchValues = { api: string; token: string }
// freshClientId: the tab was opened with a fragment, so it must not reuse a client_id copied from another tab's
// sessionStorage (the engine would close that tab's connection with 1000).
// Any other key of the fragment (data_schema 1.3.0: e.g. the former view=subtitles_only) is ignored.
export type LaunchResult =
  | { kind: 'ok'; values: LaunchValues; freshClientId: boolean }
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
  const fromFragment = fragment !== ''
  if (fromFragment) {
    const params = new URLSearchParams(fragment)
    api = params.get(cfg.fragmentKeys.api)
    token = params.get(cfg.fragmentKeys.token)
    // Whatever the fragment held, it must leave the address bar before anything else happens.
    hostLocation.clearFragment()
  } else {
    api = store.get(cfg.storageKeys.api)
    token = store.get(cfg.storageKeys.token)
  }

  const names: string[] = []
  if (api === null || !apiPattern.test(api)) names.push(cfg.fragmentKeys.api)
  if (token === null || !tokenPattern.test(token)) names.push(cfg.fragmentKeys.token)
  if (names.length > 0 || api === null || token === null) return { kind: 'missing', names }

  store.set(cfg.storageKeys.api, api)
  store.set(cfg.storageKeys.token, token)
  return { kind: 'ok', values: { api, token }, freshClientId: fromFragment }
}
