import styles from './SessionClock.module.css'

export type SessionClockProps = {
  // the name of the clock for assistive technology ("Thời gian phiên")
  label: string
  // the time that is drawn ("00:12:05")
  text: string
}

// A small chip: a red dot that breathes (still under prefers-reduced-motion) and the time. It is a timer role: it is not read every second
// (aria-live off); a reader that goes to it hears the name and the time then.
export function SessionClock({ label, text }: SessionClockProps) {
  return (
    <span className={styles.chip} role="timer" aria-live="off" aria-label={label} data-session-clock="true">
      <span className={styles.dot} aria-hidden="true" />
      <span className={styles.time}>{text}</span>
    </span>
  )
}
