import type { ReactNode } from 'react'
import { AppShell, SideNav } from '../../../kit'
import { NAVIGATION_ICONS } from '../../navigation_icons'
import type { PageKey } from '../../page_keys'

export type MainLayoutProps = {
  tabs: readonly { key: string; label: string }[]
  activeKey: string
  onSelect: (key: string) => void
  children: ReactNode
}

// The frame of the main window: the navigation bar on the left (the name of the application at its top), the page beside it.
// The connection is no longer shown here: a lost connection is a page-level matter (the session page warns about it).
export function MainLayout({ tabs, activeKey, onSelect, children }: MainLayoutProps) {
  const items = tabs.map((tab) => ({ ...tab, icon: NAVIGATION_ICONS[tab.key as PageKey] }))
  return (
    <AppShell nav={<SideNav ariaLabel="Các trang" title="Live Translate" items={items} activeKey={activeKey} onSelect={onSelect} />}>
      {children}
    </AppShell>
  )
}
