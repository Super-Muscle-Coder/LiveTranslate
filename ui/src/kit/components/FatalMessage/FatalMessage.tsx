import styles from './FatalMessage.module.css'

export type FatalMessageProps = { title: string; detail: string; hint: string }

export function FatalMessage({ title, detail, hint }: FatalMessageProps) {
  return (
    <section className={styles.fatal} role="alert">
      <h1 className={styles.title}>{title}</h1>
      <p className={styles.line}>{detail}</p>
      <p className={styles.line}>{hint}</p>
    </section>
  )
}
