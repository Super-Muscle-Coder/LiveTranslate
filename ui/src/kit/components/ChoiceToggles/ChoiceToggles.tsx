import styles from './ChoiceToggles.module.css'

export type ChoiceToggle = {
  value: string
  // what is drawn
  label: string
  // the name for assistive technology ("Nghe tiếng Việt"); defaults to the label
  ariaLabel?: string
  // a short key hint drawn in the corner ("1"); no words
  keyHint?: string
  // true: this one is on
  pressed: boolean
  // true: it is not available yet; it is drawn locked with a turning marker and ignores presses
  waiting: boolean
  // said (as the title) while it waits
  waitingTitle?: string
}

export type ChoiceTogglesProps = {
  // the name of the group, for assistive technology
  label: string
  options: readonly ChoiceToggle[]
  onToggle: (value: string) => void
}

// A few toggle buttons side by side where at most one is on, and pressing the one that is on turns it off (nothing chosen).
// Each is a button with aria-pressed. A button that waits is disabled and shows a marker that turns (it stops under reduced motion).
export function ChoiceToggles({ label, options, onToggle }: ChoiceTogglesProps) {
  return (
    <div className={styles.group} role="group" aria-label={label} data-choice-toggles="true">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          className={option.pressed ? styles.on : styles.off}
          aria-pressed={option.pressed}
          aria-label={option.ariaLabel}
          aria-busy={option.waiting ? true : undefined}
          title={option.waiting ? option.waitingTitle : undefined}
          disabled={option.waiting}
          data-waiting={option.waiting ? 'true' : undefined}
          onClick={() => onToggle(option.value)}
        >
          {option.waiting ? (
            <span className={styles.marker} aria-hidden="true">
              ◐
            </span>
          ) : null}
          <span>{option.label}</span>
          {option.keyHint === undefined ? null : (
            <span className={styles.hint} aria-hidden="true">
              {option.keyHint}
            </span>
          )}
        </button>
      ))}
    </div>
  )
}
