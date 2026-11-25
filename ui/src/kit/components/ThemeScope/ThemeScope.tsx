import type { ReactNode } from 'react'
import styles from './ThemeScope.module.css'

export type ThemeScopeProps = {
  // 'system' follows prefers-color-scheme (light palette when the system is light, else the dark one); 'light' / 'dark' force the role tokens inside this element
  // omitted (the application's own mode, which the whole page follows) or forced for this element only
  theme?: 'light' | 'dark' | 'system'
  // true: the scope fills the whole window (a window of its own); false: it only wraps its content
  fill?: boolean
  // true: the scope is a column that takes the height left in its parent (the body of a panel)
  stretch?: boolean
  children: ReactNode
}

export function ThemeScope({ theme, fill = false, stretch = false, children }: ThemeScopeProps) {
  return (
    <div className={fill ? styles.fill : stretch ? styles.stretch : styles.scope} data-theme={theme}>
      {children}
    </div>
  )
}
