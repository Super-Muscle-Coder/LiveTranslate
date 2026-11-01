import type { ReactNode } from 'react'

export type ReadingLogProps = {
  // accessible name of the log
  label: string
  children: ReactNode
}

// A list for assistive technology only (nothing is drawn): a log region, so a screen reader announces what is ADDED to it.
export function ReadingLog({ label, children }: ReadingLogProps) {
  return (
    <div className="lt-visually-hidden" role="log" aria-label={label}>
      {children}
    </div>
  )
}
