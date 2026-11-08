import { Icon } from '../Icon/Icon'
import styles from './HintLine.module.css'

export type HintLineProps = { message: string; id?: string }

// A light notice without a frame: an amber glyph and one short sentence that says what to do. A polite status, not an alert.
export function HintLine({ message, id }: HintLineProps) {
  return (
    <p id={id} className={styles.hint} role="status">
      <span className={styles.mark}>
        <Icon name="warning" size="sm" />
      </span>
      {message}
    </p>
  )
}
