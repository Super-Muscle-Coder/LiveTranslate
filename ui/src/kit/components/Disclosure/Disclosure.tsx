import { useState } from 'react'
import type { ReactNode } from 'react'
import styles from './Disclosure.module.css'

export type DisclosureProps = {
  // the always-visible line that opens and closes the section
  summary: string
  children: ReactNode
  // true: the content is built only while the section is open (its parts do not start working before somebody opens it)
  lazy?: boolean
}

// A section that opens and closes. A native <details>: Enter / Space on the summary toggles it and screen readers say
// whether it is expanded.
export function Disclosure({ summary, children, lazy = false }: DisclosureProps) {
  const [open, setOpen] = useState(false)
  return (
    <details className={styles.details} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className={styles.summary}>{summary}</summary>
      <div className={styles.body}>{lazy && !open ? null : children}</div>
    </details>
  )
}
