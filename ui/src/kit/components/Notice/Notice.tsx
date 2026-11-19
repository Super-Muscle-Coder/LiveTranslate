import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './Notice.module.css'

// 'warning' and 'danger' interrupt (role=alert); 'info' and 'ok' are polite status text (role=status).
export type NoticeProps = { message: string; tone: 'info' | 'ok' | 'warning' | 'danger' }

// The status colour is never alone: every tone has its own icon shape next to the sentence.
const ICON: Record<NoticeProps['tone'], IconName> = { info: 'info', ok: 'success', warning: 'warning', danger: 'error' }

export function Notice({ message, tone }: NoticeProps) {
  const urgent = tone === 'warning' || tone === 'danger'
  return (
    <div className={`${styles.notice} ${styles[tone]}`} role={urgent ? 'alert' : 'status'}>
      <span className={styles.icon}>
        <Icon name={ICON[tone]} />
      </span>
      <span>{message}</span>
    </div>
  )
}
