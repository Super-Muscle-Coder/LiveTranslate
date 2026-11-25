// Main's: puts the colour mode on <html> (data-theme="light" | "dark") so tokens.css picks the set. Not a screen: it touches the host.
// Before the settings have been read the mode follows the system (no flash of the wrong colours); once read, `ui_theme` rules.
// 'system' follows prefers-color-scheme and changes at once when Windows changes. Nothing is stored in the browser (R12): the engine keeps ui_theme.
export type ThemeMode = 'light' | 'dark' | 'system'
export type ResolvedTheme = 'light' | 'dark'

export type ThemeHost = {
  root: { setAttribute(name: string, value: string): void }
  // window.matchMedia (absent in an old host: then dark)
  matchMedia: ((query: string) => MediaQueryList) | undefined
  // the settings views as the engine confirms them; returns the way to stop listening
  subscribe: (listener: (view: { theme: ThemeMode }) => void) => () => void
}

const LIGHT_QUERY = '(prefers-color-scheme: light)'

export function applyTheme(host: ThemeHost): () => void {
  const query = host.matchMedia === undefined ? null : host.matchMedia(LIGHT_QUERY)
  let mode: ThemeMode = 'system'
  const resolve = (): ResolvedTheme => (mode === 'system' ? (query?.matches === true ? 'light' : 'dark') : mode)
  const paint = () => host.root.setAttribute('data-theme', resolve())
  const onSystem = () => {
    if (mode === 'system') paint()
  }
  paint()
  query?.addEventListener('change', onSystem)
  const stop = host.subscribe((view) => {
    mode = view.theme
    paint()
  })
  return () => {
    stop()
    query?.removeEventListener('change', onSystem)
  }
}
