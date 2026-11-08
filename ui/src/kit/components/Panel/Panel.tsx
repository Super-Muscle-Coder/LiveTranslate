import type { ReactNode } from 'react'
import styles from './Panel.module.css'

export type PanelProps = {
  title: string
  id: string
  // small text beside the title (a note that must stay visible); null = none
  note?: string | null
  // controls at the right of the header
  actions?: ReactNode
  // a strip under the header that stays where it is while the body scrolls; absent = none
  toolbar?: ReactNode
  children: ReactNode
}

// A block that fills the height left on the page: a header (title, note, actions) and a body that scrolls inside.
export function Panel({ title, id, note = null, actions, toolbar, children }: PanelProps) {
  const headingId = `${id}-heading`
  return (
    <section className={styles.panel} aria-labelledby={headingId}>
      <div className={styles.header}>
        <div className={styles.heading}>
          <h2 id={headingId} className={styles.title}>
            {title}
          </h2>
          {note === null ? null : <span className={styles.note}>{note}</span>}
        </div>
        {actions === undefined ? null : <div className={styles.actions}>{actions}</div>}
      </div>
      {toolbar === undefined || toolbar === null ? null : <div className={styles.toolbar}>{toolbar}</div>}
      <div className={styles.body}>{children}</div>
    </section>
  )
}
