import styles from './StatusBadge.module.css'

export type Tone = 'neutral' | 'positive' | 'warning' | 'danger'

export type StatusBadgeProps = { label: string; tone: Tone }

// The tone is never carried by colour alone: each tone has its own shape glyph next to the label.
const GLYPH: Record<Tone, string> = { neutral: '○', positive: '●', warning: '▲', danger: '■' }

export function StatusBadge({ label, tone }: StatusBadgeProps) {
  return (
    <span className={`${styles.badge} ${styles[tone]}`} role="status">
      <span aria-hidden="true">{GLYPH[tone]}</span>
      <span>{label}</span>
    </span>
  )
}
