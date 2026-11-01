import type { ReactNode } from 'react'
import styles from './CardRow.module.css'

export type CardRowProps = { children: ReactNode }

// Cards side by side; each takes an equal share and drops to its own line when there is no room.
export function CardRow({ children }: CardRowProps) {
  return <div className={styles.row}>{children}</div>
}
