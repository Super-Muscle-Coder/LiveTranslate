import { useId } from 'react'
import styles from './Switch.module.css'

export type SwitchProps = {
  label: string
  // a sentence under the label that is read with it; null = none
  description?: string | null
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
}

// An on/off setting: the label (and its sentence) on the left, the switch on the right. A button with role "switch", so the
// keyboard (Space, Enter) and screen readers work as for any switch.
export function Switch({ label, description = null, checked, onChange, disabled = false }: SwitchProps) {
  const labelId = useId()
  const descriptionId = useId()
  return (
    <div className={styles.row}>
      <div className={styles.text}>
        <span id={labelId} className={styles.label}>
          {label}
        </span>
        {description === null ? null : (
          <span id={descriptionId} className={styles.description}>
            {description}
          </span>
        )}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-labelledby={labelId}
        aria-describedby={description === null ? undefined : descriptionId}
        disabled={disabled}
        className={checked ? styles.on : styles.off}
        onClick={() => onChange(!checked)}
      >
        <span className={styles.knob} aria-hidden="true" />
      </button>
    </div>
  )
}
