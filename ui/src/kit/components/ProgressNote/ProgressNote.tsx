import styles from './ProgressNote.module.css'

export type ProgressNoteProps = { text: string }

// A waiting message (role=status, aria-busy). The pulsing marker stops under prefers-reduced-motion.
export function ProgressNote({ text }: ProgressNoteProps) {
  return (
    <div className={styles.note} role="status" aria-busy="true">
      <span className={styles.marker} aria-hidden="true">
        ◐
      </span>
      <span>{text}</span>
    </div>
  )
}
