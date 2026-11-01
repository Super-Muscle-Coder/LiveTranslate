import type { CSSProperties, ReactNode } from 'react'
import styles from './SubtitleStage.module.css'

export type SubtitleStageProps = {
  // accessible name of the subtitle region
  label: string
  // multiplier of the subtitle font sizes (1 = normal)
  scale: number
  // large: big type (a window of its own, the preview); normal: the size of a panel inside the main window
  size?: 'large' | 'normal'
  // true: a frame of its own (border, background, minimum height); false: bare lines for a container that supplies the frame
  framed?: boolean
  children: ReactNode
}

// Holds the subtitle lines. aria-live=polite: assistive technology announces what is ADDED; lines that are not yet
// settled are aria-hidden by SubtitleLine, so only settled text is read.
export function SubtitleStage({ label, scale, size = 'large', framed = true, children }: SubtitleStageProps) {
  const style = { '--subtitle-scale': String(scale) } as CSSProperties
  const look = `${framed ? styles.framed : styles.bare} ${size === 'large' ? styles.large : ''}`
  return (
    <section className={look} style={style} aria-label={label} aria-live="polite" aria-relevant="additions text">
      {children}
    </section>
  )
}
