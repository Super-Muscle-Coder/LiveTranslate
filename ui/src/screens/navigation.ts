// ===WCA-CHECKPOINT-START===
// workflow: screens
// clause: external
// component: screens
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: screens-EXP-001
//     content: >
//       The screen hook of connection_status subscribes to the connection state; since U-002 it no longer connects or
//       disconnects by itself: the app root (use_app_startup) keeps the one connection for the whole window, so
//       switching pages never drops it. State flows from Routers.subscribeState.
//   - id: screens-EXP-002
//     content: >
//       Pages are switched by state in AppRoot (R11 forbids location/history in screens). Pages ask for another page
//       through NavigationContext.goTo (session_setup goes to subtitle_view after a successful start). The only
//       address-bar value the layer reads is the launch fragment, in Main.
//   - id: screens-EXP-003
//     content: >
//       Subtitle painting: use_subtitle_view applies the newest board once per animation frame and acknowledges a frame
//       only after two animation frames following React's commit (ui_rendered = painted). It acknowledges the highest
//       seq of the committed board, never frames that were merged into a later board.
//   - id: screens-EXP-004
//     content: >
//       U-006e Q1: the subtitles-only window (page subtitles_only, layout 'bare', launch fragment view=subtitles_only) is gone, with
//       its button, its notice, the window opener and the `view` launch value. A fragment key that is not api/token is ignored
//       (data_schema 1.3.0), so an old link opens the ordinary app. The only layout left is 'main'.
//   - id: screens-EXP-005
//     content: >
//       Start-up (use_app_startup): connect once; after the connection is ok, ask for the machine profile (POST /machine/assess,
//       force false). U-006e Q2: this is silent - no page shows anything about it; the session page only waits for it when Start
//       is pressed early (use_session_setup.start) and starts by itself when it is done.
//
//   - id: screens-EXP-006
//     content: >
//       U-003: three menu pages (packs, glossary, settings). A page with unsaved work registers a leave guard through
//       NavigationContext.setLeaveGuard; the app root asks "Rời trang này?" (ConfirmDialog) before it switches page and removes
//       the guard on every switch. The glossary page uses it. Pages are switched by state, so the set-up page is re-prepared when
//       it opens; choose_session's packs-changed signal covers a set-up page that is mounted while packs change (not reachable in
//       one tab today).
//   - id: screens-EXP-007
//     content: >
//       The Phụ đề page shows the label "Đang ghi chữ để đo" from SessionView.recordsText of choose_session; the subtitles-only
//       window never shows it (it does not know how the session was started). Settings confirmed on the settings page reach the
//       subtitle hook through manage_settings_ui.subscribe.
//
//   - id: screens-EXP-U006e
//     content: >
//       U-006e: the page 'machine_check' is removed (page, hook, walkthrough, menu entry, key). The session page keeps the whole session in
//       the panel (memoised lines: only the changed line is drawn), scrolls back to its first sentence (FollowScroll as before) and has
//       "Sao chép toàn bộ" next to "Xóa phụ đề". Start pressed before the machine check ends waits (button: the starting glyph, name
//       "Bắt đầu (đang chuẩn bị)", still pressable to cancel) and starts by itself with the choices of the press; changing the microphone
//       or the direction cancels the wait.
//   - id: screens-EXP-008
//     content: >
//       U-006a (Q1-Q3, Q8, Q10): the menu has two pages, session ("Mở phiên": the set-up and the subtitle panel in one page)
//       and settings. Packs, glossary, machine_check, diagnostics and connection_status are HIDDEN, not removed: they stay in
//       this table (so the walkthrough check, the tests and a switch-back keep working) but AppRoot only offers and accepts
//       the pages of `enabledPages` (LAYER_CONFIGS, read by Main). NavigationContext.isEnabled(key) lets a page offer a button
//       to another page only when that page is on. The session page no longer switches page after Start; the panel follows the
//       newest line by itself (kit FollowScroll, resume delay from LAYER_CONFIGS).
//
//   - id: screens-navigation-EXP-U007a
//     content: >
//       U-007a: menu names are dictionary keys (titleKey); the glossary page left the table.
//
//   - id: screens-navigation-EXP-U007c
//     content: >
//       U-007c: goTo(pageKey, section?) can ask the page to open a part of itself (PAGE_SECTIONS in page_keys.ts); the page reads it
//       from NavigationContext.requestedSection (null from the menu). The "Mở trang Gói ngôn ngữ" button of the Open session page
//       now goes to Settings with Advanced open (the packs page is hidden); it shows when no recognition pack is installed.
//
//   - id: screens-EXP-009
//     content: >
//       U-013 to U-017 (17-19/11/2026), what changed in the screens zone: (U-013) three-lane conversation needed no screen code (Space, number keys and
//       languageSummary are general over the lane count; ChoiceToggles wraps whole buttons). (U-014) the set-up block of the session page collapses while a
//       session runs and opens again when it ends, and a packs button was added. (U-015) the block is ONE tree with two states (CompactBar, data-layout):
//       microphone, level bar and Start/Stop are fixed DOM nodes; the expand arrow and use_config_peek.ts are gone; the Start/Stop motion lives in the kit
//       (use_block_morph.ts); focus goes to Stop through use_stop_focus.ts; the session clock chip (SessionClockChip.tsx, session_clock.ts) was added.
//       (U-017) theme only: tokens and kit CSS, with small edits to PacksPage and SettingsPage. U-016 touched a test only. The navigation table itself did
//       not change: pages session, packs, settings, diagnostics, connection_status; enabledPages (layer_configs.ts) switches on session and settings.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [screens-EV-003]
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. Page tests: packs 29, settings 19, glossary 25 (every ViewResult kind of every operation; contract_violation never
//       shown as success), subtitle_view +4, Main-level 14 (src/tests/main_u003.test.tsx: upload with progress through a fake
//       request, packs -> set-up page, settings -> Phụ đề page, measurement mode question, glossary, leave guard, D1, D2).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [screens-EV-004]
//       Real run 2026-10-26, built-in browser + real engine (walkthrough packs S1-S6, S8; settings S1-S3; glossary S2-S4): see
//       main-EV-010. NOT run in a real browser (page tests only): packs S7 (409 with a running session), packs S9 / settings S8 /
//       glossary S9 (engine stopped), settings S4-S7, glossary S1, S5-S8.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [screens-EV-005]
//       2026-11-01 (U-006a), baseline before the change `npm run check` 57 files / 1027 tests; after: `npm run check` three times exit
//       0, 61 files / 1098 tests each. Page tests: session 84 (every ViewResult kind of prepare, probe, refresh, start, stop, the four
//       states of the main button, machine warning only when it matters, the microphone-permission alert in browser and application
//       window, the panel: painting, acknowledging, settings kinds, window button, label of the measurement mode), subtitles_only 8,
//       app_root 9 (menu of enabled pages, goTo refuses a hidden page, isEnabled), hidden_pages 6 (no sentence names a hidden page).
//       Six deliberate bites caught (a-f of the report). Opened in the built-in browser with a TEMPORARY fake-router harness (deleted):
//       1280x800 gives nav 220 px + main 1060 px, cards side by side, the panel fills the height left, the page does not scroll; the
//       follow-scroll paused, counted and returned in a real DOM. NOT run: the real engine, the WebView2 window, Windows 10, text 150%.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
//   - claim: >
//       [screens-EV-001]
//       2026-10-25, `npm run check` x3 exit 0. Page tests: session_setup 35 (every ViewResult kind of prepare, probe,
//       refresh, start, stop; machine states), subtitle_view + subtitles_only 29 (painting, acknowledge only after two
//       animation frames, merged boards, settings kinds, window blocked, connection warning), connection_status 10,
//       walkthrough format 20 (every page in NAVIGATION has a walkthrough.yaml in the I6 format). contract_violation is
//       proved in these page tests for every operation (never shown as success).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [screens-EV-002]
//       Real run, 2026-10-25, built-in browser (Chromium pane) + real engine: session_setup S1 (variant), S2, S6, S9 and
//       subtitles_only S1, S4 (the "Đang nối lại." warning), S5 not run. Screenshots in ui/docs/evidence/. Steps that need
//       a session (subtitle_view S1-S7, subtitles_only S2-S3, session_setup S3-S5, S7, S8, S10) are NOT run: "chưa kiểm".
//       Runner: coding agent U002, no human on the micro.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//
// NOTES:
//   - content: >
//       U-006a: session_setup and subtitle_view are replaced by session (their hooks live in pages/session/).
//   - content: >
//       U-004: two menu pages added (machine_check "Kiểm tra máy", diagnostics "Chẩn đoán"), each with a walkthrough.yaml.
//   - content: >
//       Pages listed in docs/i1_decomposition.md but not yet in this table are intentional.
//   - content: >
//       FALLBACK_DISPLAY (shared/SubtitleBoard.tsx) is what the subtitles look like when GET /settings failed; the failure
//       is shown beside them, never hidden.
//   - content: >
//       C-002 review (20/11/2026), not fixed, for a v5 session: the screens zone holds rules that iWCA section 4/5 assigns to Services: pages/session/mic_access.ts
//       (micFactsReducer, micIssueOf), session_clock.ts (parses the formats.id session code, formats hh:mm:ss), record_state.ts (recordStateOf),
//       language_summary.ts, listen_keys.ts, use_board_mode.ts. They belong in choose_session / show_subtitles Services.
//     written_at: 2026-11-20
//   - content: >
//       U-025 (N7): mic_access.ts and session_clock.ts moved to choose_session (services/routers). record_state.ts stays here (it maps to the kit type RecordState; logic may not import kit). language_summary.ts, listen_keys.ts, use_board_mode.ts were not moved.
//     written_at: 2026-11-27
// ===WCA-CHECKPOINT-END===
import type { ComponentType } from 'react'
import { PAGE_KEYS } from './page_keys'
import type { PageKey } from './page_keys'
import type { TextKey } from '../logic/workflows/manage_settings_ui/routers'
import { ConnectionStatusPage } from './pages/connection_status/ConnectionStatusPage'
import { DiagnosticsPage } from './pages/diagnostics/DiagnosticsPage'
import { PacksPage } from './pages/packs/PacksPage'
import { SettingsPage } from './pages/settings/SettingsPage'
import { SessionPage } from './pages/session/SessionPage'

export type LayoutKey = 'main'

export type NavigationEntry = {
  key: PageKey
  // dictionary key of the name in the menu
  titleKey: TextKey
  layout: LayoutKey
  // listed in the navigation bar of the main layout (when the page is also in enabledPages)
  inMenu: boolean
  page: ComponentType
}

export const NAVIGATION: readonly NavigationEntry[] = [
  { key: PAGE_KEYS.session, titleKey: 'nav.session', layout: 'main', inMenu: true, page: SessionPage },
  { key: PAGE_KEYS.packs, titleKey: 'nav.packs', layout: 'main', inMenu: true, page: PacksPage },
  { key: PAGE_KEYS.settings, titleKey: 'nav.settings', layout: 'main', inMenu: true, page: SettingsPage },
  { key: PAGE_KEYS.diagnostics, titleKey: 'nav.diagnostics', layout: 'main', inMenu: true, page: DiagnosticsPage },
  { key: PAGE_KEYS.connectionStatus, titleKey: 'nav.connection', layout: 'main', inMenu: true, page: ConnectionStatusPage },
]
