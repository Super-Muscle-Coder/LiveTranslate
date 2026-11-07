import { useState } from 'react'
import type { ReactNode } from 'react'
import styles from './Disclosure.module.css'

export type DisclosureProps = {
  // the always-visible line that opens and closes the section
  summary: string
  children: ReactNode
  // true: the content is built only while the section is open (its parts do not start working before somebody opens it)
  lazy?: boolean
  // true: the section is open when it first appears (a page that was asked to show it); the person can still close it
  defaultOpen?: boolean
}

// A section that opens and closes. A native <details>: Enter / Space on the summary toggles it and screen readers say
// whether it is expanded.
export function Disclosure({ summary, children, lazy = false, defaultOpen = false }: DisclosureProps) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <details className={styles.details} open={defaultOpen} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className={styles.summary}>{summary}</summary>
      <div className={styles.body}>{lazy && !open ? null : children}</div>
    </details>
  )
}
