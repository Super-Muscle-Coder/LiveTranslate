import styles from './Toggle.module.css'

export type ToggleProps = {
  id: string
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
  // a sentence under the switch that is read with it (what it does); null = none
  description?: string | null
}

// A switch built on a native checkbox (role "switch"): the keyboard and screen readers work as they do for a checkbox.
export function Toggle({ id, label, checked, onChange, disabled = false, description = null }: ToggleProps) {
  const descriptionId = `${id}-description`
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.row}>
        <input
          id={id}
          type="checkbox"
          role="switch"
          className={styles.input}
          checked={checked}
          disabled={disabled}
          aria-describedby={description === null ? undefined : descriptionId}
          onChange={(e) => onChange(e.target.checked)}
        />
        <span className={styles.label}>{label}</span>
      </label>
      {description === null ? null : (
        <p id={descriptionId} className={styles.description}>
          {description}
        </p>
      )}
    </div>
  )
}
