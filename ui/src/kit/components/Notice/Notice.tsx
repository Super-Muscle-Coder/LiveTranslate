import styles from './Notice.module.css'

export type NoticeProps = { message: string; tone: 'warning' | 'danger' }

export function Notice({ message, tone }: NoticeProps) {
  return (
    <div className={`${styles.notice} ${styles[tone]}`} role="alert">
      {message}
    </div>
  )
}
