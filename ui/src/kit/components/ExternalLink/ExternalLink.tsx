import styles from './ExternalLink.module.css'

export type ExternalLinkProps = {
  // the address to open; the browser may ask the user first (for example for a link to the Windows Settings)
  href: string
  label: string
}

// A link that leaves the page. It never passes the page address on (no referrer) and cannot reach back into the page.
export function ExternalLink({ href, label }: ExternalLinkProps) {
  return (
    <a className={styles.link} href={href} rel="noopener noreferrer">
      {label}
    </a>
  )
}
