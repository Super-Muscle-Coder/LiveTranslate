import type { ReactNode } from 'react'
import styles from './Page.module.css'

// wide: use the whole window width (subtitle screens) instead of the reading column.
// fill: the page is a column that takes the height left in its parent and lets one child (a FollowScroll) scroll inside it.
export type PageProps = { children: ReactNode; wide?: boolean; fill?: boolean }

export function Page({ children, wide = false, fill = false }: PageProps) {
  const look = fill ? styles.fill : wide ? styles.wide : styles.page
  return <main className={look}>{children}</main>
}
