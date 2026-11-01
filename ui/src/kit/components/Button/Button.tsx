import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './Button.module.css'

// primary: the one main action; ghost: any other action; warning: the action offered inside a warning; stop: ends a running thing
export type ButtonVariant = 'primary' | 'ghost' | 'warning' | 'stop'

export type ButtonProps = {
  label: string
  onPress: () => void
  disabled?: boolean
  busy?: boolean
  // old name of the ghost look, kept so every existing use stays as it was
  secondary?: boolean
  variant?: ButtonVariant
  // a glyph before the label
  icon?: IconName
  // only the glyph is drawn; `label` is then the accessible name and the tooltip (square control)
  iconOnly?: boolean
  // text shown instead of `label` while `busy` (with the spinner)
  busyLabel?: string
  // accessible name when the visible label alone is not enough (the same label repeats in a table)
  ariaLabel?: string
}

export function Button({
  label,
  onPress,
  disabled = false,
  busy = false,
  secondary = false,
  variant,
  icon,
  iconOnly = false,
  busyLabel,
  ariaLabel,
}: ButtonProps) {
  const look = variant ?? (secondary ? 'ghost' : 'primary')
  const shown = busy && busyLabel !== undefined ? busyLabel : label
  return (
    <button
      type="button"
      className={`${styles.button} ${styles[look]} ${iconOnly ? styles.iconOnly : ''}`}
      disabled={disabled || busy}
      aria-busy={busy}
      aria-label={iconOnly ? label : ariaLabel}
      title={iconOnly ? label : undefined}
      onClick={onPress}
    >
      {busy ? <Icon name="spinner" size="sm" /> : icon === undefined ? null : <Icon name={icon} size={iconOnly ? 'md' : 'sm'} />}
      {iconOnly ? null : shown}
    </button>
  )
}
