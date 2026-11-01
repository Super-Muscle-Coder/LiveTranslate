import { useId, useRef } from 'react'
import type { KeyboardEvent } from 'react'
import styles from './SegmentedControl.module.css'

export type SegmentOption = { value: string; label: string }

export type SegmentedControlProps = {
  label: string
  options: readonly SegmentOption[]
  value: string
  onChange: (value: string) => void
  disabled?: boolean
}

// Choose one of a few short options (a radio group drawn as one bar). Arrow keys move the choice, as for radio buttons;
// only the chosen one is in the Tab order.
export function SegmentedControl({ label, options, value, onChange, disabled = false }: SegmentedControlProps) {
  const labelId = useId()
  const buttons = useRef<(HTMLButtonElement | null)[]>([])

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    const index = options.findIndex((o) => o.value === value)
    const step = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0
    if (step === 0 || index < 0 || options.length === 0) return
    event.preventDefault()
    const nextIndex = (index + step + options.length) % options.length
    const next = options[nextIndex]
    if (next === undefined) return
    onChange(next.value)
    buttons.current[nextIndex]?.focus()
  }

  return (
    <div className={styles.field}>
      <span id={labelId} className={styles.label}>
        {label}
      </span>
      <div className={styles.group} role="radiogroup" aria-labelledby={labelId} onKeyDown={onKeyDown}>
        {options.map((option, i) => {
          const checked = option.value === value
          return (
            <button
              key={option.value}
              ref={(el) => {
                buttons.current[i] = el
              }}
              type="button"
              role="radio"
              aria-checked={checked}
              tabIndex={checked ? 0 : -1}
              disabled={disabled}
              className={checked ? styles.selected : styles.segment}
              onClick={() => onChange(option.value)}
            >
              {option.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
