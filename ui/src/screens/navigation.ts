// ===WCA-CHECKPOINT-START===
// workflow: screens
// clause: external
// component: screens
// last_updated_by: coding-agent@2026-10-24#U001
// last_updated_at: 2026-10-24T09:00:00+07:00
//
// EXPERIENCES:
//   - id: screens-EXP-001
//     content: >
//       The screen hook of connection_status subscribes before it calls connect(), and disconnects on unmount. State
//       flows from Routers.subscribeState; the ViewResult of connect() only tells the page what to say about the call.
//   - id: screens-EXP-002
//     content: >
//       The page keeps no URL routing yet (R11 forbids location/history in screens). U-002 decides how pages are
//       switched; until then NAVIGATION has one entry and AppRoot renders the first.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE: []
//
// NOTES:
//   - Pages listed in docs/i1_decomposition.md but not yet in this table are intentional (U-002..U-004).
// ===WCA-CHECKPOINT-END===
import type { ComponentType } from 'react'
import { ConnectionStatusPage } from './pages/connection_status/ConnectionStatusPage'

export type LayoutKey = 'main'

export type NavigationEntry = {
  key: string
  title: string
  layout: LayoutKey
  page: ComponentType
}

export const NAVIGATION: readonly NavigationEntry[] = [
  { key: 'connection_status', title: 'Kết nối', layout: 'main', page: ConnectionStatusPage },
]
