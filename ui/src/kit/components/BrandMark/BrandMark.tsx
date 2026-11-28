import styles from './BrandMark.module.css'

export type BrandMarkProps = {
  // accessible name of the mark (the kit has no fixed text); without it the mark is decoration and hidden from assistive technology
  label?: string
}

// The logo of the application. One flat-colour picture used as a mask and filled with --color-brand-mark, so the colour follows the
// theme (light, dark, follow Windows) with no script and no second file.
export function BrandMark({ label }: BrandMarkProps) {
  return label === undefined ? (
    <span className={styles.mark} aria-hidden="true" />
  ) : (
    <span className={styles.mark} role="img" aria-label={label} title={label} />
  )
}
