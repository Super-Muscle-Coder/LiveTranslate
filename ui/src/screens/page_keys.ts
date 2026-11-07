// Keys of the pages (screens/navigation.ts has the table). Separate file so a page can name another page without
// importing the table, which imports every page.
export const PAGE_KEYS = {
  session: 'session',
  connectionStatus: 'connection_status',
  packs: 'packs',
  settings: 'settings',
  diagnostics: 'diagnostics',
} as const

// A part of a page that another page can ask to be open on arrival (NavigationApi.goTo).
export const PAGE_SECTIONS = {
  settingsAdvanced: 'advanced',
} as const

export type PageKey = (typeof PAGE_KEYS)[keyof typeof PAGE_KEYS]
