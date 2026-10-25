// ===WCA-CHECKPOINT-START===
// workflow: screens
// clause: external
// component: screens
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T09:00:00+07:00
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
//       The subtitles-only window is the page subtitles_only (layout 'bare', not in the menu). Main picks it when the
//       launch fragment carried view=subtitles_only; it shows no controls, so it never starts or stops a session.
//   - id: screens-EXP-005
//     content: >
//       Start-up (use_app_startup): connect once; after the connection is ok and only in the main window, ask for the
//       machine profile (POST /machine/assess, force false). The subtitles-only window never assesses.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: screens-EV-001
//     content: >
//       2026-10-25, `npm run check` x3 exit 0. Page tests: session_setup 35 (every ViewResult kind of prepare, probe,
//       refresh, start, stop; machine states), subtitle_view + subtitles_only 29 (painting, acknowledge only after two
//       animation frames, merged boards, settings kinds, window blocked, connection warning), connection_status 10,
//       walkthrough format 20 (every page in NAVIGATION has a walkthrough.yaml in the I6 format). contract_violation is
//       proved in these page tests for every operation (never shown as success).
//   - id: screens-EV-002
//     content: >
//       Real run, 2026-10-25, built-in browser (Chromium pane) + real engine: session_setup S1 (variant), S2, S6, S9 and
//       subtitles_only S1, S4 (the "Đang nối lại." warning), S5 not run. Screenshots in ui/docs/evidence/. Steps that need
//       a session (subtitle_view S1-S7, subtitles_only S2-S3, session_setup S3-S5, S7, S8, S10) are NOT run: "chưa kiểm".
//       Runner: coding agent U002, no human on the micro.
//
// NOTES:
//   - Pages listed in docs/i1_decomposition.md but not yet in this table are intentional (U-003, U-004).
//   - FALLBACK_DISPLAY (shared/SubtitleBoard.tsx) is what the subtitles look like when GET /settings failed; the failure
//     is shown beside them, never hidden.
// ===WCA-CHECKPOINT-END===
import type { ComponentType } from 'react'
import { PAGE_KEYS } from './page_keys'
import type { PageKey } from './page_keys'
import { ConnectionStatusPage } from './pages/connection_status/ConnectionStatusPage'
import { SessionSetupPage } from './pages/session_setup/SessionSetupPage'
import { SubtitleViewPage } from './pages/subtitle_view/SubtitleViewPage'
import { SubtitlesOnlyPage } from './pages/subtitles_only/SubtitlesOnlyPage'

export type LayoutKey = 'main' | 'bare'

export type NavigationEntry = {
  key: PageKey
  title: string
  layout: LayoutKey
  // listed in the navigation tabs of the main layout
  inMenu: boolean
  page: ComponentType
}

export const NAVIGATION: readonly NavigationEntry[] = [
  { key: PAGE_KEYS.sessionSetup, title: 'Chuẩn bị phiên', layout: 'main', inMenu: true, page: SessionSetupPage },
  { key: PAGE_KEYS.subtitleView, title: 'Phụ đề', layout: 'main', inMenu: true, page: SubtitleViewPage },
  { key: PAGE_KEYS.connectionStatus, title: 'Kết nối', layout: 'main', inMenu: true, page: ConnectionStatusPage },
  { key: PAGE_KEYS.subtitlesOnly, title: 'Chỉ phụ đề', layout: 'bare', inMenu: false, page: SubtitlesOnlyPage },
]
