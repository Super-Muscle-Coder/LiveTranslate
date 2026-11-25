import { useEffect, useRef } from 'react'
import type { ChangeEvent, CSSProperties, KeyboardEvent } from 'react'
import styles from './Slider.module.css'

export type SliderProps = {
  id: string
  label: string
  // what the value is called for people ("110%"); also the accessible value text
  valueText: string
  value: number
  min: number
  max: number
  step: number
  // every movement of the thumb: show the new value, do not save it yet
  onPreview: (value: number) => void
  // the movement is over (the pointer was released, the keys were still for `commitDelayMs`, or the focus left): save it
  onCommit: (value: number) => void
  commitDelayMs: number
  disabled?: boolean
}

// A range input that tells "moving" from "done moving". A drag fires onPreview many times and onCommit once; a keyboard
// user presses a key several times and onCommit follows once the keys have been still for a moment. onCommit never fires
// without a movement before it, so a pointer release or a blur that changed nothing saves nothing.
export function Slider({ id, label, valueText, value, min, max, step, onPreview, onCommit, commitDelayMs, disabled = false }: SliderProps) {
  const moved = useRef(false)
  const latest = useRef(value)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)

  function clearTimer(): void {
    if (timer.current !== null) clearTimeout(timer.current)
    timer.current = null
  }
  function commit(): void {
    clearTimer()
    if (!moved.current) return
    moved.current = false
    onCommit(latest.current)
  }
  useEffect(
    () => () => {
      if (timer.current !== null) clearTimeout(timer.current)
    },
    [],
  )

  function onChange(event: ChangeEvent<HTMLInputElement>): void {
    latest.current = Number(event.target.value)
    moved.current = true
    onPreview(latest.current)
  }
  function onKeyUp(event: KeyboardEvent<HTMLInputElement>): void {
    if (!moved.current || event.key === 'Tab') return
    clearTimer()
    timer.current = setTimeout(commit, commitDelayMs)
  }

  return (
    <div className={styles.field}>
      <div className={styles.head}>
        <label htmlFor={id} className={styles.label}>
          {label}
        </label>
        <span className={styles.value} aria-hidden="true">
          {valueText}
        </span>
      </div>
      <input
        id={id}
        className={styles.input}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        style={{ '--fill': `${max > min ? ((value - min) / (max - min)) * 100 : 0}%` } as CSSProperties}
        disabled={disabled}
        aria-valuetext={valueText}
        onChange={onChange}
        onPointerUp={commit}
        onKeyUp={onKeyUp}
        onBlur={commit}
      />
    </div>
  )
}
