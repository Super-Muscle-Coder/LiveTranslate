import styles from './Select.module.css'

export type SelectOption = { value: string; label: string }

export type SelectProps = {
  id: string
  label: string
  options: readonly SelectOption[]
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  // sentence under the field when the value is not acceptable; null = none
  error?: string | null
  // text shown (and read) when there is nothing to choose from
  emptyLabel?: string
}

export function Select({ id, label, options, value, onChange, disabled = false, error = null, emptyLabel = '' }: SelectProps) {
  const errorId = `${id}-error`
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <select
        id={id}
        className={error === null ? styles.select : styles.selectError}
        value={value}
        disabled={disabled || options.length === 0}
        aria-invalid={error !== null}
        aria-describedby={error === null ? undefined : errorId}
        onChange={(e) => onChange(e.target.value)}
      >
        {options.length === 0 ? <option value="">{emptyLabel}</option> : null}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {error === null ? null : (
        <p id={errorId} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  )
}
