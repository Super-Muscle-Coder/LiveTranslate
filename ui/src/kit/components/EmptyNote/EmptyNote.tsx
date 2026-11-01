import styles from './EmptyNote.module.css'

export type EmptyNoteProps = { text: string }

// What a scrolling area says while it holds nothing yet: one centred sentence.
export function EmptyNote({ text }: EmptyNoteProps) {
  return <p className={styles.note}>{text}</p>
}
