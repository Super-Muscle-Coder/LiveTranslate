import type { ReactNode } from 'react'
import styles from './CompactBar.module.css'

export type CompactBarProps = {
  // the name of the strip, for assistive technology
  label: string
  // each child is kept whole: when the window is narrow a child goes down to the next row, it is never squeezed or cut
  children: ReactNode
}

// One short strip of controls (what a running session still needs: the microphone, the bars, the languages, Stop). Its children wrap
// as whole blocks. It appears with a short fade (opacity only, off under prefers-reduced-motion).
export function CompactBar({ label, children }: CompactBarProps) {
  return (
    <div className={styles.bar} role="group" aria-label={label} data-compact-bar="true">
      {children}
    </div>
  )
}
