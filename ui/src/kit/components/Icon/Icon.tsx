import styles from './Icon.module.css'

export type IconName =
  | 'mic'
  | 'settings'
  | 'refresh'
  | 'warning'
  | 'play'
  | 'stop'
  | 'chevron-down'
  | 'window'
  | 'spinner'
  | 'clear'
  | 'check'
  | 'arrow-down'

export type IconProps = {
  name: IconName
  // 'sm' for the glyph inside a label, 'md' for a control of its own, 'nav' for the navigation bar (glows when `glow`)
  size?: 'sm' | 'md'
  glow?: boolean
}

// Inline SVG glyphs (no file to download). Decorative: aria-hidden, the control that holds the icon carries the name.
function Shape({ name }: { name: IconName }) {
  switch (name) {
    case 'mic':
      return (
        <>
          <rect x="9" y="3" width="6" height="11" rx="3" />
          <path d="M5 11a7 7 0 0 0 14 0" />
          <path d="M12 18v3" />
        </>
      )
    case 'settings':
      return (
        <>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1" />
        </>
      )
    case 'refresh':
      return (
        <>
          <path d="M21 12a9 9 0 1 1-2.6-6.4" />
          <path d="M21 3v6h-6" />
        </>
      )
    case 'warning':
      return (
        <>
          <path d="M12 9v4" />
          <path d="M12 17h.01" />
          <path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
        </>
      )
    case 'play':
      return <path d="M6 4l14 8-14 8z" fill="currentColor" stroke="none" />
    case 'stop':
      return <rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" stroke="none" />
    case 'chevron-down':
      return <path d="M6 9l6 6 6-6" />
    case 'window':
      return (
        <>
          <path d="M15 3h6v6" />
          <path d="M10 14L21 3" />
          <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
        </>
      )
    case 'spinner':
      return <path d="M21 12a9 9 0 1 1-9-9" />
    case 'clear':
      return (
        <>
          <path d="M18 6L6 18" />
          <path d="M6 6l12 12" />
        </>
      )
    case 'check':
      return <path d="M5 12l5 5 9-10" />
    case 'arrow-down':
      return (
        <>
          <path d="M12 5v14" />
          <path d="M6 13l6 6 6-6" />
        </>
      )
    default: {
      const unreachable: never = name
      return unreachable
    }
  }
}

export function Icon({ name, size = 'md', glow = false }: IconProps) {
  const spin = name === 'spinner' ? styles.spin : ''
  return (
    <svg
      className={`${size === 'sm' ? styles.small : styles.medium} ${glow ? styles.glow : ''} ${spin}`}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <Shape name={name} />
    </svg>
  )
}
