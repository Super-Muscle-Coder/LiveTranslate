import styles from './SectionHeading.module.css'

export type SectionHeadingProps = { text: string }

// The title of a section inside a page (the page's own title is Heading, level 1).
export function SectionHeading({ text }: SectionHeadingProps) {
  return <h2 className={styles.heading}>{text}</h2>
}
