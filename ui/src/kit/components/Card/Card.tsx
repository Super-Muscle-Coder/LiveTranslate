import type { ReactNode } from 'react'
import styles from './Card.module.css'

export type CardProps = {
  // the small heading of the card; it also names the card (aria-labelledby)
  title: string
  id: string
  children: ReactNode
  // how near the card is to the light (the rim of its edge): the first block of a page is 'strong', the lowest 'soft'
  rim?: 'strong' | 'mid' | 'soft'
}

// A titled block on the page background. Cards sit in a CardRow and share its width; they wrap when the window is narrow.
export function Card({ title, id, children, rim = 'mid' }: CardProps) {
  const headingId = `${id}-heading`
  return (
    <section className={`${styles.card} ${rim === 'strong' ? styles.rimStrong : rim === 'soft' ? styles.rimSoft : ''}`} aria-labelledby={headingId}>
      <h2 id={headingId} className={styles.title}>
        {title}
      </h2>
      {children}
    </section>
  )
}
