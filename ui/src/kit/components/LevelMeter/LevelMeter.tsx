import styles from './LevelMeter.module.css'

export type LevelMeterProps = {
  // accessible name of the meter
  label: string
  // 0..1; null = nothing measured
  fraction: number | null
  // the value in words, read by assistive technology and shown beside the bar (e.g. "-20,0 dBFS")
  valueText: string | null
}

export function LevelMeter({ label, fraction, valueText }: LevelMeterProps) {
  const clamped = fraction === null ? 0 : Math.min(1, Math.max(0, fraction))
  return (
    <div className={styles.meter}>
      <div
        className={styles.track}
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(clamped * 100)}
        aria-valuetext={valueText ?? undefined}
      >
        <div className={styles.fill} style={{ inlineSize: `${clamped * 100}%` }} />
      </div>
      {valueText === null ? null : <span className={styles.value}>{valueText}</span>}
    </div>
  )
}
