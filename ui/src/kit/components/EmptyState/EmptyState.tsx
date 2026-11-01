import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './EmptyState.module.css'

export type EmptyStateProps = { icon: IconName }

// What a scrolling area shows while it holds nothing yet: one dim glyph and no words (the area keeps its accessible name).
export function EmptyState({ icon }: EmptyStateProps) {
  return (
    <div className={styles.state} aria-hidden="true">
      <span className={styles.glyph}>
        <Icon name={icon} size="md" />
      </span>
    </div>
  )
}
