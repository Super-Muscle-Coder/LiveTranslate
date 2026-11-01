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
}

// A square button that shows only a glyph (refresh, clear, open the big window...).
export function IconButton({ label, icon, onPress, disabled = false, busy = false }: IconButtonProps) {
  return (
    <button type="button" className={styles.button} aria-label={label} title={label} aria-busy={busy} disabled={disabled || busy} onClick={onPress}>
      <Icon name={busy ? 'spinner' : icon} size="md" />
    </button>
  )
}
