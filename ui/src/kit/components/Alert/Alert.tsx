import type { ReactNode } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './Alert.module.css'

export type AlertProps = {
  title: string
  message: string
  // the one way out of the alert (a Button with the warning look, or a link); omit to show none
  action?: ReactNode
  // a closed section under the button (e.g. the manual way); `moreLabel` is its summary
  moreLabel?: string
  children?: ReactNode
}

// A warning with a way out: icon, title, sentence, one button and an optional closed "do it by hand" section.
export function Alert({ title, message, action, moreLabel, children }: AlertProps) {
  return (
    <div className={styles.alert} role="alert">
      <div className={styles.head}>
        <span className={styles.mark}>
          <Icon name="warning" />
        </span>
        <div className={styles.text}>
          <div className={styles.title}>{title}</div>
          <div className={styles.message}>{message}</div>
        </div>
      </div>
      {action === undefined ? null : <div className={styles.indent}>{action}</div>}
      {moreLabel === undefined || children === undefined ? null : (
        <details className={`${styles.indent} ${styles.more}`}>
          <summary className={styles.summary}>{moreLabel}</summary>
          <div className={styles.body}>{children}</div>
        </details>
      )}
    </div>
  )
}
