import styles from './NavTabs.module.css'

export type NavTab = { key: string; label: string }

export type NavTabsProps = {
  // accessible name of the navigation (the kit has no fixed text)
  ariaLabel: string
  tabs: readonly NavTab[]
  activeKey: string
  onSelect: (key: string) => void
}

// Buttons in a <nav>, with aria-current on the active one: switching pages is a navigation, not a tab panel.
export function NavTabs({ ariaLabel, tabs, activeKey, onSelect }: NavTabsProps) {
  return (
    <nav aria-label={ariaLabel} className={styles.nav}>
      {tabs.map((tab) => (
        <button
          key={tab.key}
          type="button"
          className={tab.key === activeKey ? styles.active : styles.tab}
          aria-current={tab.key === activeKey ? 'page' : undefined}
          onClick={() => onSelect(tab.key)}
        >
          {tab.label}
        </button>
      ))}
    </nav>
  )
}
