import type { Ref } from 'react'
import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './RecordButton.module.css'

export type RecordState = 'idle' | 'starting' | 'listening' | 'nosound' | 'error'

export type RecordButtonProps = {
  state: RecordState
  // the one word drawn: "Bắt đầu" or "Dừng" (what pressing does)
  label: string
  // the accessible name; when it is not given the label is the name
  ariaLabel?: string | undefined
  // the id of a sentence that says why the button is locked (read with it)
  describedBy?: string | undefined
  onPress: () => void
  disabled?: boolean
  // the press is being worked on (stopping): locked, and said to assistive technology
  busy?: boolean
  // true: the `starting` state can still be pressed (it cancels the wait); otherwise `starting` is locked
  interruptible?: boolean
  // gives the screen the button itself (to move the focus to it)
  buttonRef?: Ref<HTMLButtonElement> | undefined
}

// One glyph, one colour and one kind of motion for each state, so the state never rests on colour alone.
const GLYPH: Record<RecordState, IconName> = {
  idle: 'mic',
  starting: 'spinner',
  listening: 'stop',
  nosound: 'mic-off',
  error: 'warning',
}

export function RecordButton({ state, label, ariaLabel, describedBy, onPress, disabled = false, busy = false, interruptible = false, buttonRef }: RecordButtonProps) {
  const locked = disabled || busy || (state === 'starting' && !interruptible)
  return (
    <button
      ref={buttonRef}
      type="button"
      className={`${styles.button} ${styles[state]}`}
      data-state={state}
      aria-label={ariaLabel}
      aria-describedby={describedBy}
      aria-busy={state === 'starting' || busy}
      disabled={locked}
      onClick={onPress}
    >
      <span className={styles.glyph}>
        <Icon name={GLYPH[state]} size="md" />
      </span>
      <span>{label}</span>
    </button>
  )
}
