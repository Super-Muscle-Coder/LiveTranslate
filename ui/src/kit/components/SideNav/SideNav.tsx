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
// The button that hides the bar is not in here: AppShell puts it over the right end of the head (outside the <nav>).
// Labels and the name are cut with an ellipsis when the bar is narrow (the width follows the window, see AppShell).
export function SideNav({ ariaLabel, title, items, activeKey, onSelect }: SideNavProps) {
  return (
    <nav aria-label={ariaLabel} className={styles.nav}>
      <div className={styles.head}>
        <div className={styles.title} title={title}>
          {title}
        </div>
      </div>
      {items.map((item) => {
        const active = item.key === activeKey
        return (
          <button
            key={item.key}
            type="button"
            className={active ? styles.active : styles.item}
            aria-current={active ? 'page' : undefined}
            title={item.label}
            onClick={() => onSelect(item.key)}
          >
            <span className={active ? styles.iconActive : styles.icon}>
              <Icon name={item.icon} glow={active} />
            </span>
            <span className={styles.label}>{item.label}</span>
          </button>
        )
      })}
    </nav>
  )
}
