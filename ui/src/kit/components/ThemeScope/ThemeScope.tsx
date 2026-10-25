import type { ReactNode } from 'react'
import styles from './ThemeScope.module.css'

export type ThemeScopeProps = {
  // 'system' follows prefers-color-scheme; 'light' / 'dark' force the role tokens inside this element
  theme: 'light' | 'dark' | 'system'
  // true: the scope fills the whole window (a window of its own); false: it only wraps its content
  fill?: boolean
  children: ReactNode
}

export function ThemeScope({ theme, fill = false, children }: ThemeScopeProps) {
  return (
    <div className={fill ? styles.fill : styles.scope} data-theme={theme === 'system' ? undefined : theme}>
      {children}
    </div>
  )
}
