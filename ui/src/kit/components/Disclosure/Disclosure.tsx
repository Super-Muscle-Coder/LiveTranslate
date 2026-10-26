import type { ReactNode } from 'react'
import styles from './Disclosure.module.css'

export type DisclosureProps = {
  // the always-visible line that opens and closes the section
  summary: string
  children: ReactNode
}

// A section that opens and closes. A native <details>: Enter / Space on the summary toggles it and screen readers say
// whether it is expanded.
export function Disclosure({ summary, children }: DisclosureProps) {
  return (
    <details className={styles.details}>
      <summary className={styles.summary}>{summary}</summary>
      <div className={styles.body}>{children}</div>
    </details>
  )
}
