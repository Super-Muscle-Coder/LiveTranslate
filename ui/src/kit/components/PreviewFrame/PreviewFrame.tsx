import type { ReactNode } from 'react'
import styles from './PreviewFrame.module.css'

export type PreviewFrameProps = { children: ReactNode }

// A bordered sample of something shown elsewhere (for example how subtitles will look). It is hidden from assistive
// technology: the sample text would only be noise; the setting it illustrates has its own labelled control.
export function PreviewFrame({ children }: PreviewFrameProps) {
  return (
    <div className={styles.frame} aria-hidden="true">
      {children}
    </div>
  )
}
