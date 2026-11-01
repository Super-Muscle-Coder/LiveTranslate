import type { CSSProperties } from 'react'
import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './LevelMeter.module.css'

// The bars are a fixed pattern (heights as a share of the full height, 0..1): the same on every draw, no random numbers.
const BAR_HEIGHTS = [0.45, 0.7, 0.55, 0.9, 0.65, 1, 0.75, 0.5, 0.85, 0.6, 0.95, 0.7, 0.5, 0.8, 0.55, 0.4] as const

export type LevelMeterProps = {
  // accessible name (the meter itself is decoration: the state is told in words somewhere else)
  label: string
} & (
  | {
      // `active` is true while somebody is speaking: the bars dance, otherwise they rest. This is NOT a loudness level.
      mode: 'activity'
      active: boolean
    }
  | {
      // the bars fill up to `fraction` (0..1; null = nothing measured) and stay; `warn` colours the problem
      mode: 'fill'
      fraction: number | null
      tone?: 'normal' | 'warn'
      // a glyph before the bars (what the measurement found: sound, silence, too quiet, did not open)
      icon?: IconName
    }
)

// Motion is CSS only (transform + opacity): React re-renders only when `active` or the fraction changes, never per frame.
export function LevelMeter(props: LevelMeterProps) {
  const lit = props.mode === 'fill' ? Math.round(Math.min(1, Math.max(0, props.fraction ?? 0)) * BAR_HEIGHTS.length) : 0
  const state = props.mode === 'activity' ? (props.active ? styles.active : styles.rest) : props.tone === 'warn' ? styles.warn : styles.fill
  return (
    <div className={`${styles.meter} ${state}`} aria-hidden="true" data-mode={props.mode} data-active={props.mode === 'activity' ? String(props.active) : undefined}>
      {props.mode === 'fill' && props.icon !== undefined ? (
        <span className={styles.glyph}>
          <Icon name={props.icon} size="sm" />
        </span>
      ) : null}
      {BAR_HEIGHTS.map((height, i) => {
        const style = { '--h': String(height), '--i': String(i) } as CSSProperties
        return <span key={i} className={props.mode === 'fill' && i < lit ? styles.barLit : styles.bar} style={style} />
      })}
    </div>
  )
}
