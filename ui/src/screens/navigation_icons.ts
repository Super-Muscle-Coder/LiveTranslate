import type { IconName } from '../kit'
import type { PageKey } from './page_keys'

// The glyph of each page in the navigation bar (the kit knows icons, not pages).
export const NAVIGATION_ICONS: Record<PageKey, IconName> = {
  session: 'mic',
  settings: 'settings',
  packs: 'settings',
  glossary: 'settings',
  machine_check: 'settings',
  diagnostics: 'settings',
  connection_status: 'settings',
  subtitles_only: 'window',
}
