import type { ReactNode } from 'react'
import styles from './Page.module.css'

// wide: use the whole window width (subtitle screens) instead of the reading column.
export type PageProps = { children: ReactNode; wide?: boolean }

export function Page({ children, wide = false }: PageProps) {
  return <main className={wide ? styles.wide : styles.page}>{children}</main>
}
