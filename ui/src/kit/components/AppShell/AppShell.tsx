import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { KeyboardEvent, ReactNode } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './AppShell.module.css'

// [UI-ONLY] named configuration: below this width the navigation is a drawer over the page (hidden at first); above it
// the navigation pushes the page (shown at first). Media queries cannot read tokens, so the one value lives here and the
// CSS follows the data-mode attribute.
const DRAWER_QUERY = '(max-width: 40rem)'

export type AppShellNavControl = {
  // call after a page was chosen: closes the navigation when it is a drawer, leaves it when it pushes the page
  afterSelect: () => void
}

export type AppShellProps = {
  // the navigation bar (a SideNav), or a function that gets the controls to wire into it
  nav: ReactNode | ((control: AppShellNavControl) => ReactNode)
  children: ReactNode
  // true while a dialog stops the page: nothing in the shell can be reached or read until it goes
  inert?: boolean
  // accessible name of the show / hide button; without it the navigation cannot be hidden
  navToggleLabel?: string
}

function isDrawerWidth(): boolean {
  return typeof matchMedia === 'function' && matchMedia(DRAWER_QUERY).matches
}

// The frame of the main window: navigation on the left, the page beside it. The navigation is as wide as the window allows
// (clamp of tokens) and slides out to the left when hidden, the page slides over the space. In a very narrow window it is a
// drawer over the page: Escape, a press outside it or choosing a page closes it. Shown or hidden is held in memory only.
export function AppShell({ nav, children, inert = false, navToggleLabel }: AppShellProps) {
  const navId = useId()
  const [drawer, setDrawer] = useState(isDrawerWidth)
  const [open, setOpen] = useState(() => !isDrawerWidth())
  const outerToggle = useRef<HTMLButtonElement>(null)
  const navPane = useRef<HTMLDivElement>(null)
  // which button gets the focus after the next change: set by the person's action, never by a resize
  const focusAfter = useRef<'outer' | 'inner' | null>(null)

  useEffect(() => {
    if (typeof matchMedia !== 'function') return undefined
    const query = matchMedia(DRAWER_QUERY)
    const onChange = () => {
      setDrawer(query.matches)
      setOpen(!query.matches)
    }
    query.addEventListener?.('change', onChange)
    return () => query.removeEventListener?.('change', onChange)
  }, [])

  useEffect(() => {
    const target = focusAfter.current
    focusAfter.current = null
    if (target === 'outer') outerToggle.current?.focus()
    else if (target === 'inner') navPane.current?.querySelector<HTMLElement>('[data-nav-toggle]')?.focus()
  }, [open])

  const toggle = useCallback(() => {
    focusAfter.current = open ? 'outer' : 'inner'
    setOpen(!open)
  }, [open])
  const close = useCallback(() => {
    focusAfter.current = 'outer'
    setOpen(false)
  }, [])

  const canHide = navToggleLabel !== undefined
  const control: AppShellNavControl = {
    afterSelect: () => {
      if (drawer && open) close()
    },
  }

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape' && drawer && open && !event.defaultPrevented) {
      event.stopPropagation()
      close()
    }
  }

  return (
    <div className={styles.shell} inert={inert} data-mode={drawer ? 'drawer' : 'push'} data-nav={open ? 'open' : 'closed'} onKeyDown={onKeyDown}>
      <div id={navId} ref={navPane} className={styles.navPane} inert={!open}>
        {typeof nav === 'function' ? nav(control) : nav}
        {canHide ? (
          <button
            type="button"
            className={styles.innerToggle}
            data-nav-toggle=""
            aria-label={navToggleLabel}
            title={navToggleLabel}
            aria-expanded={open}
            aria-controls={navId}
            onClick={toggle}
          >
            <Icon name="chevron-left" size="md" />
          </button>
        ) : null}
      </div>
      {drawer && open ? <div className={styles.scrim} data-nav-scrim="" aria-hidden="true" onClick={close} /> : null}
      {canHide && !open ? (
        <button
          ref={outerToggle}
          type="button"
          className={styles.outerToggle}
          aria-label={navToggleLabel}
          title={navToggleLabel}
          aria-expanded={false}
          aria-controls={navId}
          onClick={toggle}
        >
          <Icon name="menu" size="md" />
        </button>
      ) : null}
      <main className={canHide && !open ? `${styles.main} ${styles.mainClear}` : styles.main}>{children}</main>
    </div>
  )
}
