import styles from './Heading.module.css'

// visuallyHidden: the title stays for assistive technology (page structure) but takes no room on screen.
export type HeadingProps = { text: string; visuallyHidden?: boolean }

export function Heading({ text, visuallyHidden = false }: HeadingProps) {
  return <h1 className={visuallyHidden ? 'lt-visually-hidden' : styles.heading}>{text}</h1>
}
