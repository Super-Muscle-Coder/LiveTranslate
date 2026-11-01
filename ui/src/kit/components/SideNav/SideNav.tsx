import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './SideNav.module.css'

export type SideNavItem = { key: string; label: string; icon: IconName }

export type SideNavProps = {
  // accessible name of the navigation (the kit has no fixed text)
  ariaLabel: string
  // the name of the application, centred at the top
  title: string
  items: readonly SideNavItem[]
  activeKey: string
  onSelect: (key: string) => void
}

// Buttons in a <nav>, aria-current on the chosen one: switching pages is a navigation, not a tab panel.
export function SideNav({ ariaLabel, title, items, activeKey, onSelect }: SideNavProps) {
  return (
    <nav aria-label={ariaLabel} className={styles.nav}>
      <div className={styles.title}>{title}</div>
      {items.map((item) => {
        const active = item.key === activeKey
        return (
          <button
            key={item.key}
            type="button"
            className={active ? styles.active : styles.item}
            aria-current={active ? 'page' : undefined}
            onClick={() => onSelect(item.key)}
          >
            <span className={active ? styles.iconActive : styles.icon}>
              <Icon name={item.icon} glow={active} />
            </span>
            {item.label}
          </button>
        )
      })}
    </nav>
  )
}
