import styles from './Text.module.css'

export type TextProps = { text: string; muted?: boolean }

export function Text({ text, muted = false }: TextProps) {
  return <p className={`${styles.text} ${muted ? styles.muted : ''}`}>{text}</p>
}
