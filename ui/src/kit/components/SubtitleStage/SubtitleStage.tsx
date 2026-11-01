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
  // true (with `framed`): the frame is as high as its lines, with no minimum height (a preview of a sample sentence)
  fit?: boolean
  // false: the region is not a live region (the page reads the settled sentences from a log of its own)
  live?: boolean
  children: ReactNode
}

// Holds the subtitle lines. aria-live=polite: assistive technology announces what is ADDED; lines that are not yet
// settled are aria-hidden by SubtitleLine, so only settled text is read.
export function SubtitleStage({ label, scale, size = 'large', framed = true, fit = false, live = true, children }: SubtitleStageProps) {
  const style = { '--subtitle-scale': String(scale) } as CSSProperties
  const look = `${framed ? styles.framed : styles.bare} ${framed && fit ? styles.fit : ''} ${size === 'large' ? styles.large : ''}`
  return (
    <section
      className={look}
      style={style}
      aria-label={label}
      aria-live={live ? 'polite' : undefined}
      aria-relevant={live ? 'additions text' : undefined}
    >
      {children}
    </section>
  )
}
