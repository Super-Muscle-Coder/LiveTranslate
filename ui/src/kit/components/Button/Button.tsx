import styles from './Button.module.css'

export type ButtonProps = {
  label: string
  onPress: () => void
  disabled?: boolean
  busy?: boolean
  secondary?: boolean
  // accessible name when the visible label alone is not enough (the same label repeats in a table)
  ariaLabel?: string
}

export function Button({ label, onPress, disabled = false, busy = false, secondary = false, ariaLabel }: ButtonProps) {
  return (
    <button
      type="button"
      className={`${styles.button} ${secondary ? styles.secondary : ''}`}
      disabled={disabled || busy}
      aria-busy={busy}
      aria-label={ariaLabel}
      onClick={onPress}
    >
      {label}
    </button>
  )
}
