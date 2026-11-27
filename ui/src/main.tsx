// ===WCA-CHECKPOINT-START===
// workflow: main
// clause: external
// component: main
// last_updated_by: coding-agent@2026-11-27#U024
// last_updated_at: 2026-11-27T12:00:00+07:00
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
//   - id: main-EXP-005
//     content: >
//       U-002 wiring: Main builds five interface workflows. Cross-workflow needs go through resources (R2) that are one
//       line each: frames (connectEngine.onFrame), acknowledger (connectEngine.acknowledgeRender), settings port
//       (manageSettings.load / saveSelection), machine port (checkMachine.reassess); since U-006e also transcripts (connectEngine.onTranscript) and the clipboard (createClipboard).
//       Main also tells connect_engine to make a NEW client_id when the tab was opened with a fragment
//       (launch.freshClientId) and tells the app root which view to show (launch.view).
//
//   - id: mainx-EXP-U007a
//     content: >
//       U-007a: Main makes the translator from the browser language, the ResultMessages from it (shared/messages.ts), hands the translator to the screens as LogicRouters.interfaceText, and applies the saved language at start-up. The glossary workflow is no longer wired.
//
//   - id: main-EXP-U007b
//     content: >
//       U-007b: createShowSubtitlesRouters takes the language-code pattern from SHOW_SUBTITLES_CONFIGS (setReadLanguage refuses anything else); the rest of the wiring is unchanged
//       (the new Routers are methods of the existing ones).
//
//   - id: main-EXP-U024
//     content: >
//       U-024 (cleanup, no behaviour change; contract 2.8.0): stale contract-version comments in logic/ now say 2.8.0; the tab icon ./favicon.ico is declared in ui/index.html (file in ui/public/). Earlier entries of this block stop at U-019; later sessions (U-020..U-023) left their own notes in the kit and in the tests.
//
//   - id: main-EXP-U019-U023
//     content: >
//       U-019B: applyTheme (apply_theme.ts, part of Main) puts data-theme on <html> from ui_theme (13 keys of user_settings, contract 2.8.0); `system` follows prefers-color-scheme with no localStorage.
//       U-020: use_app_startup calls managePacks.autoVerify() once after the connection is ok. U-021 and U-023 changed only kit CSS/motion; U-022 only SessionPage. Wiring unchanged by them.
//   - id: main-EXP-U025
//     content: >
//       U-025 (N7): Main wiring is unchanged; the Routers of choose_session gained pure methods (micFactsReducer, micIssueOf, sessionStartMs...) that moved from screens/pages/session.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [main-EV-001]
//       2026-10-24, `npm ci` then `npm run check` three times from an empty node_modules (Node 24.14.1, npm 11.11.0):
//       tsc, eslint, check_deps, stylelint all clean; vitest 8 files, 166 tests passed, each run, exit 0.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-24
//   - claim: >
//       [main-EV-002]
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
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-003]
//       Contract conformance bite: renaming last_seq -> lastSeq in entities.ts, dropping a notice code, making
//       stable_prefix_chars non-nullable, changing /clock/probe in Configs, and dropping the implicit 401 label each
//       failed exactly one conformance test; restored, 21/21 pass.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-004]
//       Behaviour mutations of connect_engine (last_seq reset on reconnect, 1000 treated as retry, stale-socket check
//       removed (hangs tests), attempt not reset on open, 401 ignored in handshake diagnosis, timers kept on disconnect,
//       safe-integer check removed, extra field in render_ack, back-off cap removed) were each caught by tests.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-005]
//       Real engine (`engine\.venv\Scripts\python engine\main.py --mode web --no-browser`, data root in scratchpad) with
//       the built ui/dist in the built-in browser: fragment gone from the address bar, sessionStorage holds lt.api,
//       lt.token, lt.client_id, localStorage empty; "Da ket noi", clock offset -8 ms, round trip 15 ms; engine log has
//       clock_offset_estimated with the client_id (-8, then -7 after 30 s). Same client_id in a second tab: first tab
//       shows "replaced", no auto-reconnect. Wrong token after reload: "Engine tu choi ma phien". Engine killed:
//       "Dang noi lai" then failed after about 2 minutes (Windows needs ~2 s per refused WebSocket); restarted on the
//       same port with a new token: Retry shows the refusal; opening the new address recovers. Not observed: any frame
//       or render_ack (POST /session/start is 503 until E-008), so ui_rendered was not seen.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-006]
//       2026-10-25 (U-002), `npm ci` from an empty node_modules, then `npm run check` three times (Node 24.14.1, npm 11.11.0):
//       tsc, eslint, check_deps, stylelint clean; vitest 22 files, 507 tests passed, each of the 3 runs, exit 0.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [main-EV-007]
//       Bite evidence U-002 (a temporary edit each, restored afterwards, whole suite green again): 18 of 18 caught.
//       F1 localStorage in scaffold_ui/adapters.ts: eslint no-restricted-globals; acknowledging at receipt, and after one
//       animation frame instead of two: subtitle_view page tests (3 tests fail); sub-window reusing the opener's client_id:
//       connect_engine adapters test + 2 Main tests; subtitle text to console: main_boot test; to sessionStorage: eslint;
//       replay guard removed / locked line accepting a late partial / UTF-16 cut: show_subtitles tests; a notice_code
//       missing: show_subtitles and choose_session tests (+ contract conformance); 503 retry removed; second assess
//       allowed; sub-window assessing the machine; token in the query of the new window; unsettled line not aria-hidden;
//       wrong session id in the acknowledgement; PUT /settings with a missing field.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-008]
//       Real engine + built ui/dist in the built-in browser (Chromium, dark scheme), data root in scratchpad, four real
//       packs imported with POST /packs/import: set-up page lists the real micros (MME, DirectSound, WASAPI, WDM-KS) and
//       the four directions derived from the packs; "Thử micro" on the default micro answered -54,7 dBFS with
//       "bình thường"; machine profile: no engine\calibration clips exist yet, so POST /machine/assess is 404
//       ERR_PACK_MISSING and the page shows that sentence with a retry; "Bắt đầu" gave 503 -> reassess -> 404 -> the
//       ERR_NOT_READY sentence, choices kept, settings.json written by PUT /settings; engine stopped (PID started by this
//       session): header "Đang nối lại", "Thử micro" shows the unreachable sentence with "Thử micro lại"; the
//       subtitles-only tab shows "Đang nối lại.". Engine log: 3 distinct client_ids (first main window, the same tab after it became the subtitles-only window, a second main tab), 0 ui_rendered. NOT
//       observed: any subtitle frame, ui_rendered, a real session (see NOTES).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-009]
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [main-EV-010]
//       Bite evidence U-003, a temporary edit each, restored, whole suite run (runner in the report): 32 of 32 caught. Among them:
//       PUT /settings without a key; glossary_enabled flipped on save; a 0.5 / 3.0 range written into Configs; XMLHttpRequest in
//       the logic zone (eslint); remove without asking; changing glossary direction without asking; choose_session ignoring the
//       packs-changed signal; D1 (no reload on a new fragment / reload on an empty one); D2 (force_recalibration true); D3 (guard
//       removed); measurement mode without confirmation; the token in the upload URL; the app root ignoring the leave guard.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [main-EV-011]
//       Real engine (--mode web, empty data root, started and stopped by this session) + built ui/dist in the built-in browser
//       (Windows 11): the whole U-003 chain, see manage_packs_ui-EV-002, manage_settings_ui-EV-004, manage_glossary_ui-EV-002.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//
// NOTES:
//   - content: >
//       U-006e (02/11/2026): contract 1.3.0. The subtitles-only window is gone (no window opener, no `view` launch value; an unknown fragment key is ignored).
//       Main wires two new one-line resources: transcripts (connectEngine.onTranscript -> show_subtitles) and the clipboard (createClipboard), and gives show_subtitles
//       the tab's session store (the seq that "Xóa phụ đề" cleared). check_machine_ui lost its page: its Routers take no tier list any more.
//     written_at: 2026-11-02
//   - content: >
//       U-006c (01/11/2026): Main also hands LAYER_CONFIGS.speechActivityHoldMs (how long the bars of the session page stay lit after the newest
//       source text) to the app root; connectionLost lost its progressText and gained giveUpMessage. No new Router, no new contract point.
//     written_at: 2026-11-01
//   - content: >
//       U-006b evidence, 2026-11-01: `npm run check` x3 exit 0 (Node of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 67 files, 1177 tests each run (baseline at the start of U-006b: 61 files, 1098). Bite: 7 of 7 temporary edits caught (slider saves while dragging, export POSTed twice, dialog before the first open, dialog that stays, warning hidden when recording is on, cancelled dialog as error, a second font clamp).
//     written_at: 2026-11-01
//   - content: >
//       U-006b (01/11/2026): Main also hands LAYER_CONFIGS.connectionLost (the words and the grace time of the lost-connection dialog) to
//       the app root. Settings, support card and the dialog use only Routers that already existed or were added in their workflows.
//     written_at: 2026-11-01
//   - content: >
//       U-006a (01/11/2026): Main reads LAYER_CONFIGS.enabledPages (the pages that are on: session, settings, subtitles_only) and
//       LAYER_CONFIGS.subtitleFollowResumeMs and hands them to AppRoot. start() takes the list as an optional third argument, so a
//       Main-level test of a hidden page (packs, glossary, machine_check, diagnostics) builds the app with the full list.
//     written_at: 2026-11-01
//   - content: >
//       U-005 (31/10/2026): `npm run check` x3 exit 0 (57 files, 1027 tests; `npm ci` NOT re-run). New interface workflow
//       native_dialogs_ui (the three js_bridge entries of cross_cutting.native_dialogs) and the platform resource createNativeChannel.
//       Main builds its Routers for the screens (LogicContext.nativeDialogs) and a NativeDialogsPort for manage_packs_ui and
//       export_diagnostics_ui (R2). One source, two paths: the bridge present -> Windows dialogs (add pack by path, save diagnostics
//       to a chosen path, open the Windows microphone page); absent -> the old upload / download / ms-settings link. Not run
//       (chưa kiểm): the real dialogs inside the pywebview window - tests use a fake `pywebview`; owner checks common_cases 14, 16, 17.
//     written_at: 2026-10-31
//   - content: >
//       U-004 (27/10/2026): `npm run check` x3 exit 0 (48 files, 944 tests; `npm ci` NOT re-run this session). New: export_diagnostics_ui
//       is wired with createFileDownloader; check_machine_ui gets the tier list; ResultMessages gained timedOut, errors (11 codes) and
//       guides. Real run (web engine, 4 real packs, temp data root, Chromium pane): machine page (hardware table, no profile ->
//       "Chưa đo máy", forced measure -> 404 sentence "Thiếu gói ngôn ngữ hoặc đoạn mẫu dùng để đo máy." + closed "Chi tiết kỹ
//       thuật"; there are no calibration clips under engine\calibration), diagnostics (make, download 200, zip = 5 logs + settings.json).
//       NOT run (chưa kiểm): manual tier on a real profile (needs the clips), turning the Windows microphone permission off (a system
//       setting: left to the owner), steps 4-7 of Việc 6 (need a running session, which needs the clips; Edge "Nhân bản thẻ").
//     written_at: 2026-10-27
//   - content: >
//       U-003 real run: the engine's CSP (connect-src 'self') blocks a page from fetching a local file, and the built-in browser has
//       no native file chooser. So the four packs were handed to the page through a TEST-ONLY node proxy (same origin as the page, no
//       CSP header, Host/Origin rewritten to the engine's, plus /__packs/<zip> straight from E:\LiveTranslate_models\packs): the page
//       fetched the zip as a Blob, put it into the hidden file input and fired change; the real XMLHttpRequest upload, the real
//       engine and the real pages did the rest. The WebSocket was not proxied (header said "Đang kết nối"); nothing in U-003 needs it.
//       The Blob is browser-held, not a native-chooser file. Not done: step 7 (a session by microphone with the new glossary) -
//       engine\calibration clips do not exist yet, and there was no one at the microphone.
//   - content: >
//       Pages are switched by state, so a page is remounted when opened and reads fresh data; the packs-changed signal matters only
//       while the set-up page is mounted.
//   - content: >
//       Việc 4 steps 3-7 of plan U-002 (speak, partial -> final -> translation, ui_rendered per client_id, unplug the micro)
//       need a session, and a session needs the machine profile, which needs engine\calibration\cal_vi.wav and cal_en.wav
//       (recorded after E-009). They are NOT done: "chưa kiểm". The paint/acknowledge logic is proved in jsdom with a manual
//       animation-frame clock and through the real Main (main_boot test), not in a real browser.
//   - content: >
//       The built-in browser pane runs window.open in the SAME tab: the button turned the first tab into the subtitles-only
//       window (fragment removed, lt.view=subtitles_only, new client_id, no menu, no buttons) instead of adding a tab. A
//       second tab opened as a normal main window got another client_id and neither showed "replaced". How Edge or Chrome
//       open the new tab is "chưa kiểm".
// ===WCA-CHECKPOINT-END===
import { createRoot } from 'react-dom/client'
import type { Root } from 'react-dom/client'
import { LAYER_CONFIGS } from './configs/layer_configs'
import { createTranslator, isUiLanguage, languageFromBrowser } from './logic/shared/i18n/translator'
import { createResultMessages } from './logic/shared/messages'
import './kit/styles/global.css'
import './kit/tokens/tokens.css'
import { FatalMessage } from './kit'
import {
  createClipboard,
  createClock,
  createHostLocation,
  createFileDownloader,
  createHttpClient,
  createIdSource,
  createNativeChannel,
  createSessionStore,
  createSignal,
  createSocketOpener,
  createTimers,
  createUploadClient,
  createVisibilitySource,
} from './logic/workflows/scaffold_ui/adapters'
import { SCAFFOLD_UI_CONFIGS } from './logic/workflows/scaffold_ui/configs'
import { resolveLaunchValues } from './logic/workflows/scaffold_ui/services'
import { createCheckMachineUiAdapters } from './logic/workflows/check_machine_ui/adapters'
import { CHECK_MACHINE_UI_CONFIGS } from './logic/workflows/check_machine_ui/configs'
import { createCheckMachineUiRouters } from './logic/workflows/check_machine_ui/routers'
import { createCheckMachineUiServices } from './logic/workflows/check_machine_ui/services'
import { createChooseSessionAdapters } from './logic/workflows/choose_session/adapters'
import { CHOOSE_SESSION_CONFIGS } from './logic/workflows/choose_session/configs'
import { createChooseSessionRouters } from './logic/workflows/choose_session/routers'
import { createChooseSessionServices } from './logic/workflows/choose_session/services'
import { createConnectEngineAdapters } from './logic/workflows/connect_engine/adapters'
import { CONNECT_ENGINE_CONFIGS } from './logic/workflows/connect_engine/configs'
import { createConnectEngineRouters } from './logic/workflows/connect_engine/routers'
import { createConnectEngineServices } from './logic/workflows/connect_engine/services'
import { createExportDiagnosticsUiAdapters } from './logic/workflows/export_diagnostics_ui/adapters'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS } from './logic/workflows/export_diagnostics_ui/configs'
import { createExportDiagnosticsUiRouters } from './logic/workflows/export_diagnostics_ui/routers'
import { createExportDiagnosticsUiServices } from './logic/workflows/export_diagnostics_ui/services'
import { createManagePacksUiAdapters } from './logic/workflows/manage_packs_ui/adapters'
import { MANAGE_PACKS_UI_CONFIGS } from './logic/workflows/manage_packs_ui/configs'
import { createManagePacksUiRouters } from './logic/workflows/manage_packs_ui/routers'
import { createManagePacksUiServices } from './logic/workflows/manage_packs_ui/services'
import { createManageSettingsUiAdapters } from './logic/workflows/manage_settings_ui/adapters'
import { MANAGE_SETTINGS_UI_CONFIGS } from './logic/workflows/manage_settings_ui/configs'
import { createManageSettingsUiRouters } from './logic/workflows/manage_settings_ui/routers'
import { createManageSettingsUiServices } from './logic/workflows/manage_settings_ui/services'
import { createNativeDialogsUiAdapters } from './logic/workflows/native_dialogs_ui/adapters'
import { NATIVE_DIALOGS_UI_CONFIGS } from './logic/workflows/native_dialogs_ui/configs'
import { createNativeDialogsUiRouters, nativePickOf } from './logic/workflows/native_dialogs_ui/routers'
import { createNativeDialogsUiServices } from './logic/workflows/native_dialogs_ui/services'
import { createShowSubtitlesAdapters } from './logic/workflows/show_subtitles/adapters'
import { SHOW_SUBTITLES_CONFIGS } from './logic/workflows/show_subtitles/configs'
import { createShowSubtitlesRouters } from './logic/workflows/show_subtitles/routers'
import { createShowSubtitlesServices } from './logic/workflows/show_subtitles/services'
import type { FrameSource, TranscriptSource } from './logic/shared/frames'
import type { MachinePort, NativeDialogsPort, RenderAcknowledger, SettingsPort } from './logic/shared/resources'
import { applyTheme } from './apply_theme'
import { AppRoot } from './screens/app_root'
import { LogicContext } from './screens/logic_context'

export function start(container: HTMLElement, rawHash: string, enabledPages: readonly string[] = LAYER_CONFIGS.enabledPages): Root {
  const root = createRoot(container)

  // The interface language starts as the browser's (the Windows display language); the saved one replaces it once the settings are read.
  const interfaceText = createTranslator(languageFromBrowser(window.navigator.language))
  const resultMessages = createResultMessages(interfaceText)

  // 1. Launch values - missing or wrong: say which, and stop.
  const store = createSessionStore()
  const launch = resolveLaunchValues(rawHash, store, createHostLocation(), SCAFFOLD_UI_CONFIGS)
  if (launch.kind === 'missing') {
    root.render(
      <FatalMessage
        title={interfaceText.t('startup.title')}
        detail={`${interfaceText.t('startup.missing')}: ${launch.names.join(', ')}`}
        hint={interfaceText.t('startup.hint')}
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
          freshClientId: launch.freshClientId,
        },
        CONNECT_ENGINE_CONFIGS,
      ),
      CONNECT_ENGINE_CONFIGS,
      resultMessages,
    ),
    new RegExp(CONNECT_ENGINE_CONFIGS.sessionIdPattern),
  )

  // The other interface workflows reach each other only through these resources (R2); each is a one-line hand-over.
  const frames: FrameSource = { subscribe: (listener) => connectEngine.onFrame(listener) }
  const transcripts: TranscriptSource = { subscribe: (listener) => connectEngine.onTranscript(listener) }
  const acknowledger: RenderAcknowledger = {
    acknowledge: (seq, sessionId) => {
      const result = connectEngine.acknowledgeRender({ seq, sessionId })
      return result.kind === 'ok' && result.view.sent
    },
  }
  // One signal: manage_packs_ui says "the packs changed", choose_session listens (neither imports the other).
  const packsChanged = createSignal()
  const manageSettings = createManageSettingsUiRouters(
    createManageSettingsUiServices(
      createManageSettingsUiAdapters({ http, visibility: createVisibilitySource() }, MANAGE_SETTINGS_UI_CONFIGS),
      MANAGE_SETTINGS_UI_CONFIGS,
      resultMessages,
      { set: (code) => (isUiLanguage(code) ? interfaceText.setLanguage(code) : undefined) },
    ),
    new RegExp(MANAGE_SETTINGS_UI_CONFIGS.languageCodePattern),
    MANAGE_SETTINGS_UI_CONFIGS.uiLanguages,
  )
  const checkMachine = createCheckMachineUiRouters(
    createCheckMachineUiServices(
      createCheckMachineUiAdapters({ http }, CHECK_MACHINE_UI_CONFIGS),
      CHECK_MACHINE_UI_CONFIGS,
      resultMessages,
    ),
  )
  const settingsPort: SettingsPort = {
    load: async () => {
      const result = await manageSettings.load()
      return result.kind === 'ok' ? result.view.selection : null
    },
    saveSelection: async (selection) => (await manageSettings.saveSelection(selection)).kind === 'ok',
  }
  const machinePort: MachinePort = {
    ensureProfile: async () => (await checkMachine.reassess()).kind === 'ok',
  }
  const showSubtitles = createShowSubtitlesRouters(
    createShowSubtitlesServices(
      createShowSubtitlesAdapters({ frames, transcripts, acknowledger, clipboard: createClipboard(), store }),
      SHOW_SUBTITLES_CONFIGS,
      resultMessages,
    ),
    new RegExp(SHOW_SUBTITLES_CONFIGS.sessionIdPattern),
    new RegExp(SHOW_SUBTITLES_CONFIGS.languageCodePattern),
  )
  const chooseSession = createChooseSessionRouters(
    createChooseSessionServices(
      createChooseSessionAdapters({ http, frames, settings: settingsPort, machine: machinePort, packsChanged }, CHOOSE_SESSION_CONFIGS),
      CHOOSE_SESSION_CONFIGS,
      resultMessages,
    ),
    new RegExp(CHOOSE_SESSION_CONFIGS.languageCodePattern),
    CHOOSE_SESSION_CONFIGS.maxLanes,
  )

  // The dialogs of Windows (only in the application window; in a browser the bridge never appears). The two workflows that
  // use them get a port (R2), the screens get the Routers.
  const nativeDialogs = createNativeDialogsUiRouters(
    createNativeDialogsUiServices(
      createNativeDialogsUiAdapters({ native: createNativeChannel(SCAFFOLD_UI_CONFIGS) }, NATIVE_DIALOGS_UI_CONFIGS),
      NATIVE_DIALOGS_UI_CONFIGS,
      resultMessages,
    ),
  )
  const nativePort: NativeDialogsPort = {
    isAvailable: () => nativeDialogs.isAvailable(),
    pickPackArchive: async () => nativePickOf(await nativeDialogs.pickPackArchive()),
    pickSavePath: async (suggestedName) => nativePickOf(await nativeDialogs.pickSavePath(suggestedName)),
  }

  const managePacks = createManagePacksUiRouters(
    createManagePacksUiServices(
      createManagePacksUiAdapters(
        { http, upload: createUploadClient(api, token, SCAFFOLD_UI_CONFIGS), packsChanged, native: nativePort },
        MANAGE_PACKS_UI_CONFIGS,
      ),
      MANAGE_PACKS_UI_CONFIGS,
      resultMessages,
    ),
  )
  const exportDiagnostics = createExportDiagnosticsUiRouters(
    createExportDiagnosticsUiServices(
      createExportDiagnosticsUiAdapters(
        { http, downloader: createFileDownloader(api, token, SCAFFOLD_UI_CONFIGS), native: nativePort },
        EXPORT_DIAGNOSTICS_UI_CONFIGS,
      ),
      EXPORT_DIAGNOSTICS_UI_CONFIGS,
      resultMessages,
    ),
  )

  // The saved interface language replaces the browser's as soon as the settings are read (U-007a Q2).
  void manageSettings.applySavedLanguage()

  // U-019 B: the colour mode (ui_theme) on <html>; before the settings are read it follows the system.
  applyTheme({ root: document.documentElement, matchMedia: typeof matchMedia === 'function' ? matchMedia.bind(globalThis) : undefined, subscribe: manageSettings.subscribe })

  // 5. Hand the Routers to the screens zone and render.
  root.render(
    <LogicContext.Provider value={{ connectEngine, showSubtitles, chooseSession, checkMachine, manageSettings, managePacks, exportDiagnostics, nativeDialogs, interfaceText }}>
      <AppRoot enabledPages={enabledPages} settings={{ followResumeMs: LAYER_CONFIGS.subtitleFollowResumeMs, speechActivityHoldMs: LAYER_CONFIGS.speechActivityHoldMs, copyDoneMs: LAYER_CONFIGS.copyDoneMs, copyFailedMs: LAYER_CONFIGS.copyFailedMs, connectionLost: LAYER_CONFIGS.connectionLost }} />
    </LogicContext.Provider>,
  )
  return root
}

// What Main needs of the window to watch the address fragment (a plain object in tests).
export type FragmentHost = {
  location: { hash: string; reload(): void }
  addEventListener(type: 'hashchange', listener: () => void): void
  removeEventListener(type: 'hashchange', listener: () => void): void
}

// Pasting a new engine address into a tab that already shows this page (same origin) changes only the fragment:
// the browser does not reload, and the token would stay in the address bar. Reload so the fragment is read and cleared.
// An empty fragment (the one this app itself just removed) must NOT reload, or the page would reload forever.
// Returns the function that stops watching.
export function reloadWhenFragmentArrives(host: FragmentHost): () => void {
  const onChange = () => {
    if (host.location.hash !== '') host.location.reload()
  }
  host.addEventListener('hashchange', onChange)
  return () => host.removeEventListener('hashchange', onChange)
}

const container = document.getElementById('root')
if (container !== null) {
  start(container, window.location.hash)
  reloadWhenFragmentArrives(window)
}
