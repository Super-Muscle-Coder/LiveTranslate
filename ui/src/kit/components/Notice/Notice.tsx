import styles from './Notice.module.css'

// 'warning' and 'danger' interrupt (role=alert); 'info' and 'ok' are polite status text (role=status).
export type NoticeProps = { message: string; tone: 'info' | 'ok' | 'warning' | 'danger' }

export function Notice({ message, tone }: NoticeProps) {
  const urgent = tone === 'warning' || tone === 'danger'
  return (
    <div className={`${styles.notice} ${styles[tone]}`} role={urgent ? 'alert' : 'status'}>
      {message}
    </div>
  )
}
