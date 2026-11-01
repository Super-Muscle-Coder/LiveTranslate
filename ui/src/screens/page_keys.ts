// Keys of the pages (screens/navigation.ts has the table). Separate file so a page can name another page without
// importing the table, which imports every page.
export const PAGE_KEYS = {
  session: 'session',
  connectionStatus: 'connection_status',
  packs: 'packs',
  glossary: 'glossary',
  settings: 'settings',
  machineCheck: 'machine_check',
  diagnostics: 'diagnostics',
  subtitlesOnly: 'subtitles_only',
} as const

export type PageKey = (typeof PAGE_KEYS)[keyof typeof PAGE_KEYS]
