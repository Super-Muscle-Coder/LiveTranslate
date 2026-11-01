import type { ReactNode } from 'react'
import styles from './AppShell.module.css'

export type AppShellProps = {
  // the navigation bar (a SideNav)
  nav: ReactNode
  children: ReactNode
  // true while a dialog stops the page: nothing in the shell can be reached or read until it goes
  inert?: boolean
}

// The frame of the main window: navigation on the left, the page beside it. When the window is too narrow for both the
// navigation goes on top of the page (flex-wrap, no fixed breakpoint). The page is as tall as the window and scrolls itself.
export function AppShell({ nav, children, inert = false }: AppShellProps) {
  return (
    <div className={styles.shell} inert={inert}>
      {nav}
      <main className={styles.main}>{children}</main>
    </div>
  )
}
