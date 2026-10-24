import type { ReactNode } from 'react'
import styles from './Stack.module.css'

export type Scale = 'xs' | 'sm' | 'md' | 'lg' | 'xl'

export type StackProps = {
  gap: Scale
  direction?: 'column' | 'row'
  children: ReactNode
}

const GAP_CLASS: Record<Scale, string> = {
  xs: styles['gap-xs'] ?? '',
  sm: styles['gap-sm'] ?? '',
  md: styles['gap-md'] ?? '',
  lg: styles['gap-lg'] ?? '',
  xl: styles['gap-xl'] ?? '',
}

export function Stack({ gap, direction = 'column', children }: StackProps) {
  const orientation = direction === 'row' ? styles.row : styles.column
  return <div className={`${styles.stack} ${orientation} ${GAP_CLASS[gap]}`}>{children}</div>
}
