import styles from './Button.module.css'

export type ButtonProps = {
  label: string
  onPress: () => void
  disabled?: boolean
  busy?: boolean
  secondary?: boolean
}

export function Button({ label, onPress, disabled = false, busy = false, secondary = false }: ButtonProps) {
  return (
    <button
      type="button"
      className={`${styles.button} ${secondary ? styles.secondary : ''}`}
      disabled={disabled || busy}
      aria-busy={busy}
      onClick={onPress}
    >
      {label}
    </button>
  )
}
