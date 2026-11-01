import { useId, useRef } from 'react'
import type { CSSProperties, KeyboardEvent } from 'react'
import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './SegmentedControl.module.css'

// `icon` set: the segment draws that glyph only (`label` is then its accessible name and tooltip); otherwise it draws the label.
export type SegmentOption = { value: string; label: string; icon?: IconName }

export type SegmentedControlProps = {
  label: string
  options: readonly SegmentOption[]
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  // the name is kept for assistive technology but not drawn (a row of icons says it itself)
  hideLabel?: boolean
}

// Choose one of a few short options (a radio group drawn as one bar). Arrow keys move the choice, as for radio buttons;
// only the chosen one is in the Tab order. The lit cell slides to the chosen segment (transform only).
export function SegmentedControl({ label, options, value, onChange, disabled = false, hideLabel = false }: SegmentedControlProps) {
  const labelId = useId()
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const index = options.findIndex((o) => o.value === value)

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    const step = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0
    if (step === 0 || index < 0 || options.length === 0) return
    event.preventDefault()
    const nextIndex = (index + step + options.length) % options.length
    const next = options[nextIndex]
    if (next === undefined) return
    onChange(next.value)
    buttons.current[nextIndex]?.focus()
  }

  const style = { '--count': String(options.length), '--index': String(Math.max(0, index)) } as CSSProperties
  return (
    <div className={styles.field}>
      <span id={labelId} className={hideLabel ? 'lt-visually-hidden' : styles.label}>
        {label}
      </span>
      <div className={styles.group} role="radiogroup" aria-labelledby={labelId} onKeyDown={onKeyDown} style={style}>
        <span className={styles.thumb} aria-hidden="true" />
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
              aria-label={option.icon === undefined ? undefined : option.label}
              title={option.icon === undefined ? undefined : option.label}
              tabIndex={checked ? 0 : -1}
              disabled={disabled}
              className={checked ? styles.selected : styles.segment}
              onClick={() => onChange(option.value)}
            >
              {option.icon === undefined ? option.label : <Icon name={option.icon} size="md" />}
            </button>
          )
        })}
      </div>
    </div>
  )
}
