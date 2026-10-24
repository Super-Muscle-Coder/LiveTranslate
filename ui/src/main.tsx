// ===WCA-CHECKPOINT-START===
// workflow: main
// clause: external
// component: main
// last_updated_by: coding-agent@2026-10-24#U001
// last_updated_at: 2026-10-24T09:00:00+07:00
//
// EXPERIENCES:
//   - id: main-EXP-001
//     content: >
//       Main reads the raw URL fragment (the only launch value, R12) and passes it to scaffold_ui's resolveLaunchValues,
//       which removes the fragment from the address bar before any HTTP client or socket opener exists. Missing or
//       malformed api/token: Main renders the startup failure screen and stops (no defaults, no network).
//   - id: main-EXP-002
//     content: >
//       start() takes the container and the raw hash as arguments so tests can drive Main without a page load. The
//       self-start at the bottom runs only when #root exists, so importing this file in a test has no side effect.
//   - id: main-EXP-003
//     content: >
//       Machine checks: `npm run check` = tsc, eslint (R4, R5, R10-R13, boundaries per zone), scripts/check_deps.mjs
//       (R1, R2, R3, R6, R8, R9, R14, no CSS in screens), stylelint (R7), vitest. R-rule bite evidence is in EVIDENCE.
//
//   - id: main-EXP-004
//     content: >
//       A fragment-only navigation (pasting a new engine address into the same tab, same origin) fires hashchange but
//       does not reload, which would leave the token visible in the address bar. Found with the real engine;
//       Main reloads on a non-empty hash so the fragment is read and cleared again.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: main-EV-001
//     content: >
//       2026-10-24, `npm ci` then `npm run check` three times from an empty node_modules (Node 24.14.1, npm 11.11.0):
//       tsc, eslint, check_deps, stylelint all clean; vitest 8 files, 166 tests passed, each run, exit 0.
//   - id: main-EV-002
//     content: >
//       Bite evidence for every rule R1-R14, a temp file with one deliberate violation each, removed afterwards,
//       baseline clean again. Caught by: R1 (react, kit, main imports from logic) check_deps; R2 sibling workflow
//       check_deps; R3 shared->workflows check_deps; R4 window / location / globalThis.window eslint
//       no-restricted-globals; R5 fetch / WebSocket / sessionStorage / localStorage outside platform adapters eslint,
//       and exemption is narrow (window inside scaffold_ui adapters still fails) while fetch there passes; R6 kit->logic
//       and kit->screens check_deps; R7 hex, rgb(), named colour, px, ms, var(--base-*) in a component stylelint, with
//       tokens.css (hex, px) passing; R8 screens->Services, value import from Routers, screens->logic/shared check_deps;
//       R9 deep kit import check_deps; R10 className, style prop eslint react/forbid-dom-props, CSS import check_deps;
//       R11 fetch / localStorage / window in screens eslint; R12 import.meta.env in screens, logic, kit eslint (main.tsx
//       passes); R13 non-exhaustive switch in screens and `default` not counting as exhaustive in logic eslint
//       switch-exhaustiveness-check; R14 value import of workflow/layer Configs from screens, logic, kit check_deps,
//       with main.tsx (value) and services.ts (type) passing. Sample raw lines: "R2 logic/workflows/connect_engine/_v.ts:
//       workflow connect_engine may import only itself and logic/shared (import '../scaffold_ui/configs')";
//       "1:18 error Unexpected use of 'window'. forbidden global in this zone: window no-restricted-globals";
//       "Unexpected hex color "#fff" color-no-hex"; "Switch is not exhaustive. Cases not matched:
//       "contract_violation" | "declared_error" | "unreachable"".
//   - id: main-EV-003
//     content: >
//       Contract conformance bite: renaming last_seq -> lastSeq in entities.ts, dropping a notice code, making
//       stable_prefix_chars non-nullable, changing /clock/probe in Configs, and dropping the implicit 401 label each
//       failed exactly one conformance test; restored, 21/21 pass.
//   - id: main-EV-004
//     content: >
//       Behaviour mutations of connect_engine (last_seq reset on reconnect, 1000 treated as retry, stale-socket check
//       removed (hangs tests), attempt not reset on open, 401 ignored in handshake diagnosis, timers kept on disconnect,
//       safe-integer check removed, extra field in render_ack, back-off cap removed) were each caught by tests.
//   - id: main-EV-005
//     content: >
//       Real engine (`engine\.venv\Scripts\python engine\main.py --mode web --no-browser`, data root in scratchpad) with
//       the built ui/dist in the built-in browser: fragment gone from the address bar, sessionStorage holds lt.api,
//       lt.token, lt.client_id, localStorage empty; "Da ket noi", clock offset -8 ms, round trip 15 ms; engine log has
//       clock_offset_estimated with the client_id (-8, then -7 after 30 s). Same client_id in a second tab: first tab
//       shows "replaced", no auto-reconnect. Wrong token after reload: "Engine tu choi ma phien". Engine killed:
//       "Dang noi lai" then failed after about 2 minutes (Windows needs ~2 s per refused WebSocket); restarted on the
//       same port with a new token: Retry shows the refusal; opening the new address recovers. Not observed: any frame
//       or render_ack (POST /session/start is 503 until E-008), so ui_rendered was not seen.
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { createRoot } from 'react-dom/client'
import type { Root } from 'react-dom/client'
import { LAYER_CONFIGS } from './configs/layer_configs'
import './kit/styles/global.css'
import './kit/tokens/tokens.css'
import { FatalMessage } from './kit'
import {
  createClock,
  createHostLocation,
  createHttpClient,
  createIdSource,
  createSessionStore,
  createSocketOpener,
  createTimers,
} from './logic/workflows/scaffold_ui/adapters'
import { SCAFFOLD_UI_CONFIGS } from './logic/workflows/scaffold_ui/configs'
import { resolveLaunchValues } from './logic/workflows/scaffold_ui/services'
import { createConnectEngineAdapters } from './logic/workflows/connect_engine/adapters'
import { CONNECT_ENGINE_CONFIGS } from './logic/workflows/connect_engine/configs'
import { createConnectEngineRouters } from './logic/workflows/connect_engine/routers'
import { createConnectEngineServices } from './logic/workflows/connect_engine/services'
import { AppRoot } from './screens/app_root'
import { LogicContext } from './screens/logic_context'

export function start(container: HTMLElement, rawHash: string): Root {
  const root = createRoot(container)

  // 1. Launch values - missing or wrong: say which, and stop.
  const store = createSessionStore()
  const launch = resolveLaunchValues(rawHash, store, createHostLocation(), SCAFFOLD_UI_CONFIGS)
  if (launch.kind === 'missing') {
    root.render(
      <FatalMessage
        title={LAYER_CONFIGS.startupFailure.title}
        detail={`${LAYER_CONFIGS.startupFailure.missingLaunchValue}: ${launch.names.join(', ')}`}
        hint={LAYER_CONFIGS.startupFailure.hint}
      />,
    )
    return root
  }

  // 2-3. Configs are imported above; the platform workflow prepares the resources.
  const { api, token } = launch.values
  const http = createHttpClient(api, token, SCAFFOLD_UI_CONFIGS)
  const sockets = createSocketOpener(api, token, SCAFFOLD_UI_CONFIGS)

  // 4. Wire each interface workflow: Adapters -> Services -> Routers.
  const connectEngine = createConnectEngineRouters(
    createConnectEngineServices(
      createConnectEngineAdapters(
        {
          http,
          sockets,
          store,
          timers: createTimers(),
          clock: createClock(),
          ids: createIdSource(SCAFFOLD_UI_CONFIGS),
        },
        CONNECT_ENGINE_CONFIGS,
      ),
      CONNECT_ENGINE_CONFIGS,
      LAYER_CONFIGS.resultMessages,
    ),
    new RegExp(CONNECT_ENGINE_CONFIGS.sessionIdPattern),
  )

  // 5. Hand the Routers to the screens zone and render.
  root.render(
    <LogicContext.Provider value={{ connectEngine }}>
      <AppRoot />
    </LogicContext.Provider>,
  )
  return root
}

const container = document.getElementById('root')
if (container !== null) {
  start(container, window.location.hash)
  // Pasting a new engine address into a tab that already shows this page (same origin) changes only the fragment:
  // the browser does not reload, and the token would stay in the address bar. Reload so the fragment is read and cleared.
  window.addEventListener('hashchange', () => {
    if (window.location.hash !== '') window.location.reload()
  })
}
