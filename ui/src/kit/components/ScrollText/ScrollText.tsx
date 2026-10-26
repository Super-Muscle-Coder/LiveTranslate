import styles from './ScrollText.module.css'

export type ScrollTextProps = {
  // accessible name of the text box
  label: string
  text: string
}

// A long fixed-width text (a licence) in a box of limited height. The box can take focus, so the keyboard can scroll it.
export function ScrollText({ label, text }: ScrollTextProps) {
  return (
    <pre className={styles.box} tabIndex={0} aria-label={label}>
      {text}
    </pre>
  )
}
