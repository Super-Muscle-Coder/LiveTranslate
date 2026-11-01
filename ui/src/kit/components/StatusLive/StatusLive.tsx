import styles from './StatusLive.module.css'

export type StatusLiveProps = {
  // what is happening now; an empty string keeps the region on the page but says nothing
  text: string
  // true: the text is for assistive technology only (nothing is drawn)
  hidden?: boolean
}

// A polite live region for a state that changes without the user moving the focus (for example "measuring the machine").
// The region always exists, so a screen reader announces the text when it appears.
export function StatusLive({ text, hidden = false }: StatusLiveProps) {
  return (
    <div className={hidden ? 'lt-visually-hidden' : styles.live} role="status" aria-live="polite">
      {text}
    </div>
  )
}
