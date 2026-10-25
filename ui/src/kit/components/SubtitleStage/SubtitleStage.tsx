import type { CSSProperties, ReactNode } from 'react'
import styles from './SubtitleStage.module.css'

export type SubtitleStageProps = {
  // accessible name of the subtitle region
  label: string
  // multiplier of the subtitle font sizes (1 = normal)
  scale: number
  children: ReactNode
}

// Holds the subtitle lines. aria-live=polite: assistive technology announces what is ADDED; lines that are not yet
// settled are aria-hidden by SubtitleLine, so only settled text is read.
export function SubtitleStage({ label, scale, children }: SubtitleStageProps) {
  const style = { '--subtitle-scale': String(scale) } as CSSProperties
  return (
    <section className={styles.stage} style={style} aria-label={label} aria-live="polite" aria-relevant="additions text">
      {children}
    </section>
  )
}
