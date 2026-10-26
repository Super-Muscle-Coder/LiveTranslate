import styles from './ProgressBar.module.css'

export type ProgressBarProps = {
  // accessible name of the bar
  label: string
  // 0..100; null = the amount is not known (indeterminate)
  percent: number | null
  // the value in words, read by assistive technology and shown beside the bar
  valueText: string
}

// A progress bar with role "progressbar". The words beside it sit in a polite live region, so a screen reader hears the
// stage ("uploading 20%", "checking") without hearing every percent.
export function ProgressBar({ label, percent, valueText }: ProgressBarProps) {
  const clamped = percent === null ? null : Math.min(100, Math.max(0, percent))
  return (
    <div className={styles.wrap}>
      <div
        className={styles.track}
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped === null ? undefined : Math.round(clamped)}
        aria-valuetext={valueText}
      >
        <div className={clamped === null ? styles.indeterminate : styles.fill} style={clamped === null ? undefined : { inlineSize: `${clamped}%` }} />
      </div>
      <span className={styles.value} aria-live="polite">
        {valueText}
      </span>
    </div>
  )
}
