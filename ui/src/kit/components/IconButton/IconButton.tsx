import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './IconButton.module.css'

export type IconButtonProps = {
  // the accessible name and the tooltip: the control shows no text
  label: string
  icon: IconName
  onPress: () => void
  disabled?: boolean
  busy?: boolean
  // a button that opens and closes something: whether it is open now (aria-expanded; the glyph turns over when it is)
  expanded?: boolean | undefined
}

// A square button that shows only a glyph (refresh, clear, open the big window...).
export function IconButton({ label, icon, onPress, disabled = false, busy = false, expanded }: IconButtonProps) {
  return (
    <button type="button" className={styles.button} aria-label={label} title={label} aria-busy={busy} aria-expanded={expanded} data-expanded={expanded === true ? 'true' : undefined} disabled={disabled || busy} onClick={onPress}>
      <Icon name={busy ? 'spinner' : icon} size="md" />
    </button>
  )
}
