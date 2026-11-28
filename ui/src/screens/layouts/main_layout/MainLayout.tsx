import type { ReactNode } from 'react'
import { AppShell, BrandMark, SideNav } from '../../../kit'
import { NAVIGATION_ICONS } from '../../navigation_icons'
import { useText } from '../../i18n'
import type { PageKey } from '../../page_keys'

export type MainLayoutProps = {
  tabs: readonly { key: string; label: string }[]
  activeKey: string
  onSelect: (key: string) => void
  children: ReactNode
  // true while a dialog stops the page (the lost-connection dialog)
  inert?: boolean
}

// The frame of the main window: the navigation bar on the left (the logo of the application at its top), the page beside it.
// The connection is no longer shown here: a lost connection is a page-level matter (the session page warns about it).
export function MainLayout({ tabs, activeKey, onSelect, children, inert = false }: MainLayoutProps) {
  const { t } = useText()
  const items = tabs.map((tab) => ({ ...tab, icon: NAVIGATION_ICONS[tab.key as PageKey] }))
  return (
    <AppShell
      inert={inert}
      navToggleLabel={t('nav.toggle')}
      nav={(control) => (
        <SideNav
          ariaLabel={t('nav.aria')}
          brand={<BrandMark label="Live Translate" />}
          items={items}
          activeKey={activeKey}
          onSelect={(key) => {
            onSelect(key)
            control.afterSelect()
          }}
        />
      )}
    >
      {children}
    </AppShell>
  )
}
