import styles from './Icon.module.css'

export type IconName =
  | 'mic'
  | 'settings'
  | 'refresh'
  | 'warning'
  | 'play'
  | 'stop'
  | 'chevron-down'
  | 'chevron-left'
  | 'menu'
  | 'copy'
  | 'spinner'
  | 'clear'
  | 'check'
  | 'arrow-down'
  | 'mic-off'
  | 'mic-low'
  | 'download'
  | 'monitor'
  | 'moon'
  | 'sun'
  | 'trash'
  | 'subtitles'
  | 'info'
  | 'success'
  | 'error'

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
    case 'chevron-left':
      return <path d="M15 6l-6 6 6 6" />
    case 'menu':
      return <path d="M4 7h16M4 12h16M4 17h16" />
    case 'copy':
      return (
        <>
          <rect x="9" y="9" width="11" height="11" rx="2" />
          <path d="M5 15V6a2 2 0 0 1 2-2h9" />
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
    case 'mic-off':
      return (
        <>
          <path d="M9 9v2a3 3 0 0 0 5.1 2.1" />
          <path d="M15 9.3V6a3 3 0 0 0-5.9-.8" />
          <path d="M5 11a7 7 0 0 0 11.2 5.6M19 11a7 7 0 0 1-.5 2.6" />
          <path d="M12 18v3" />
          <path d="M3 3l18 18" />
        </>
      )
    case 'mic-low':
      return (
        <>
          <rect x="9" y="7" width="6" height="7" rx="3" />
          <path d="M5 11a7 7 0 0 0 14 0" />
          <path d="M12 18v3" />
        </>
      )
    case 'download':
      return (
        <>
          <path d="M12 4v11" />
          <path d="M7 11l5 5 5-5" />
          <path d="M5 20h14" />
        </>
      )
    case 'monitor':
      return (
        <>
          <rect x="3" y="4" width="18" height="12" rx="2" />
          <path d="M8 20h8M12 16v4" />
        </>
      )
    case 'moon':
      return <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" />
    case 'sun':
      return (
        <>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </>
      )
    case 'trash':
      return (
        <>
          <path d="M4 7h16" />
          <path d="M9 7V4h6v3" />
          <path d="M6 7l1 13h10l1-13" />
        </>
      )
    case 'subtitles':
      return (
        <>
          <rect x="3" y="5" width="18" height="14" rx="3" />
          <path d="M7 11h4M13 11h4M7 15h7" />
        </>
      )
    case 'info':
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5" />
          <path d="M12 8h.01" />
        </>
      )
    case 'success':
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M8 12.5l3 3 5-6" />
        </>
      )
    case 'error':
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M9 9l6 6M15 9l-6 6" />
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
