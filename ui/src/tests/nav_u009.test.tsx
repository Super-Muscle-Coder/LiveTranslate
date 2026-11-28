// U-009: the navigation bar that hides (AppShell + SideNav). jsdom measures no layout, so the tests read state and attributes:
// aria-expanded, inert, focus, the drawer closing, the shortcut keys, and the CSS text for motion.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AppShell, BrandMark, SideNav } from '../kit'
import { listenKeyAction } from '../screens/pages/session/listen_keys'
import { TEXTS_EN } from '../logic/shared/i18n/texts_en'
import { TEXTS_VI } from '../logic/shared/i18n/texts_vi'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const ITEMS = [
  { key: 'session', label: 'Mở phiên', icon: 'mic' as const },
  { key: 'settings', label: 'Cài đặt', icon: 'settings' as const },
]

// matchMedia that answers the drawer query with `narrow`; the listeners are kept so a test can resize.
function stubWidth(narrow: boolean) {
  const listeners = new Set<() => void>()
  let matches = narrow
  vi.stubGlobal('matchMedia', (query: string) => ({
    get matches() {
      return query.includes('max-width') ? matches : false
    },
    media: query,
    addEventListener: (_: string, cb: () => void) => listeners.add(cb),
    removeEventListener: (_: string, cb: () => void) => listeners.delete(cb),
  }))
  return {
    resize(next: boolean) {
      matches = next
      listeners.forEach((cb) => cb())
    },
  }
}

function Harness({ onSelect = () => undefined }: { onSelect?: (key: string) => void }) {
  return (
    <AppShell
      navToggleLabel="Thanh điều hướng"
      nav={(control) => (
        <SideNav
          ariaLabel="Các trang"
          brand={<BrandMark label="Live Translate" />}
          items={ITEMS}
          activeKey="session"
          onSelect={(key) => {
            onSelect(key)
            control.afterSelect()
          }}
        />
      )}
    >
      <p>trang</p>
    </AppShell>
  )
}

const pane = (container: HTMLElement) => container.querySelector('nav')!.parentElement!
// the toggle that can be reached now: the one in the head of the navigation while it is shown, the floating one when it is hidden
const toggleButton = () => {
  const reachable = screen.getAllByRole('button', { name: 'Thanh điều hướng' }).filter((b) => b.closest('[inert]') === null)
  expect(reachable).toHaveLength(1)
  return reachable[0]!
}

describe('wide window: the navigation pushes the page', () => {
  it('starts shown; the toggle flips aria-expanded and aria-controls points at the navigation', () => {
    stubWidth(false)
    const { container } = render(<Harness />)
    const toggle = toggleButton()
    expect(toggle.getAttribute('aria-expanded')).toBe('true')
    expect(toggle.getAttribute('aria-controls')).toBe(pane(container).id)
    expect(pane(container).hasAttribute('inert')).toBe(false)
    fireEvent.click(toggle)
    const shown = toggleButton()
    expect(shown.getAttribute('aria-expanded')).toBe('false')
    expect(shown.getAttribute('aria-controls')).toBe(pane(container).id)
    expect(container.firstElementChild!.getAttribute('data-nav')).toBe('closed')
  })

  it('hidden: the navigation is inert (no Tab, not read) and the page stays; shown again: reachable', () => {
    stubWidth(false)
    const { container } = render(<Harness />)
    fireEvent.click(toggleButton())
    expect(pane(container).hasAttribute('inert')).toBe(true)
    expect(screen.getByRole('navigation').closest('[inert]')).toBe(pane(container))
    expect(screen.getByRole('main').textContent).toContain('trang')
    fireEvent.click(toggleButton())
    expect(pane(container).hasAttribute('inert')).toBe(false)
    expect(screen.getByRole('navigation', { name: 'Các trang' })).toBeTruthy()
  })

  it('the focus goes to the other toggle, never to the body', () => {
    stubWidth(false)
    render(<Harness />)
    fireEvent.click(toggleButton())
    expect(document.activeElement).toBe(toggleButton())
    expect(document.activeElement?.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(toggleButton())
    expect(document.activeElement?.hasAttribute('data-nav-toggle')).toBe(true)
    expect(document.activeElement?.getAttribute('aria-expanded')).toBe('true')
  })

  it('choosing a page leaves the navigation where it is; Escape does not hide it', () => {
    stubWidth(false)
    const onSelect = vi.fn()
    const { container } = render(<Harness onSelect={onSelect} />)
    fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }))
    expect(onSelect).toHaveBeenCalledWith('settings')
    expect(container.firstElementChild!.getAttribute('data-nav')).toBe('open')
    fireEvent.keyDown(screen.getByRole('button', { name: 'Cài đặt' }), { key: 'Escape' })
    expect(container.firstElementChild!.getAttribute('data-nav')).toBe('open')
    expect(container.querySelector('[data-nav-scrim]')).toBeNull()
  })
})

describe('very narrow window: the navigation is a drawer', () => {
  it('starts hidden; opening it shows a scrim; choosing a page closes it', () => {
    stubWidth(true)
    const onSelect = vi.fn()
    const { container } = render(<Harness onSelect={onSelect} />)
    const root = container.firstElementChild!
    expect(root.getAttribute('data-mode')).toBe('drawer')
    expect(root.getAttribute('data-nav')).toBe('closed')
    expect(pane(container).hasAttribute('inert')).toBe(true)
    fireEvent.click(toggleButton())
    expect(root.getAttribute('data-nav')).toBe('open')
    expect(container.querySelector('[data-nav-scrim]')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }))
    expect(onSelect).toHaveBeenCalledWith('settings')
    expect(root.getAttribute('data-nav')).toBe('closed')
    expect(document.activeElement?.getAttribute('aria-expanded')).toBe('false')
  })

  it('Escape closes it and the focus goes back to the toggle', () => {
    stubWidth(true)
    const { container } = render(<Harness />)
    fireEvent.click(toggleButton())
    fireEvent.keyDown(screen.getByRole('button', { name: 'Cài đặt' }), { key: 'Escape' })
    expect(container.firstElementChild!.getAttribute('data-nav')).toBe('closed')
    expect(document.activeElement).toBe(toggleButton())
  })

  it('a press outside it (the scrim) closes it', () => {
    stubWidth(true)
    const { container } = render(<Harness />)
    fireEvent.click(toggleButton())
    fireEvent.click(container.querySelector('[data-nav-scrim]')!)
    expect(container.firstElementChild!.getAttribute('data-nav')).toBe('closed')
    expect(container.querySelector('[data-nav-scrim]')).toBeNull()
  })

  it('crossing the width limit picks the default of the new width, once, with the focus left alone', () => {
    const width = stubWidth(false)
    const { container } = render(<Harness />)
    const root = container.firstElementChild!
    expect(root.getAttribute('data-nav')).toBe('open')
    act(() => width.resize(true))
    expect(root.getAttribute('data-mode')).toBe('drawer')
    expect(root.getAttribute('data-nav')).toBe('closed')
    act(() => width.resize(false))
    expect(root.getAttribute('data-mode')).toBe('push')
    expect(root.getAttribute('data-nav')).toBe('open')
  })
})

describe('the shortcut keys of the listening language', () => {
  it('Space on the toggle belongs to the toggle; Space elsewhere is still the shortcut; 1-9 unchanged', () => {
    stubWidth(false)
    render(<Harness />)
    const toggle = toggleButton()
    const key = (k: string) => ({ key: k, ctrlKey: false, altKey: false, metaKey: false, repeat: false, defaultPrevented: false })
    expect(listenKeyAction(key(' '), toggle)).toBeNull()
    expect(listenKeyAction(key(' '), document.body)).toEqual({ kind: 'next' })
    expect(listenKeyAction(key('2'), toggle)).toEqual({ kind: 'position', position: 2 })
  })
})

describe('motion and text', () => {
  it('the slide is switched off under prefers-reduced-motion', () => {
    const css = readFileSync(join(process.cwd(), 'src/kit/components/AppShell/AppShell.module.css'), 'utf8')
    const at = css.indexOf('@media (prefers-reduced-motion: reduce)')
    expect(at).toBeGreaterThan(0)
    const reduced = css.slice(at)
    expect(reduced).toMatch(/\.navPane[\s\S]*transition:\s*none/)
    expect(css.slice(0, at)).toMatch(/transition:\s*margin-inline-start/)
    expect(css.slice(0, at)).toMatch(/transition:\s*transform/)
  })

  it('the name of the toggle exists in Vietnamese and English', () => {
    expect(TEXTS_VI['nav.toggle']).toBeTruthy()
    expect(TEXTS_EN['nav.toggle']).toBeTruthy()
  })

  it('without a label the shell has no toggle and shows the navigation as before', () => {
    stubWidth(false)
    render(
      <AppShell nav={<nav aria-label="n">menu</nav>}>
        <p>trang</p>
      </AppShell>,
    )
    expect(screen.queryByRole('button')).toBeNull()
    expect(screen.getByRole('navigation')).toBeTruthy()
  })

  it('no vertical jump: the floating toggle is out of the flow and the top padding of the page is one value in both states', () => {
    const css = readFileSync(join(process.cwd(), 'src/kit/components/AppShell/AppShell.module.css'), 'utf8')
    const rule = (name: string) => new RegExp(String.raw`\.${name}\s*\{([^}]*)\}`).exec(css)?.[1] ?? ''
    expect(rule('outerToggle')).toMatch(/position:\s*(fixed|sticky)/)
    expect(rule('main')).toMatch(/padding:\s*calc\(/)
    expect(css).not.toMatch(/mainClear/)
    stubWidth(false)
    const { container } = render(<Harness />)
    const before = container.querySelector('main')!.className
    fireEvent.click(toggleButton())
    expect(container.querySelector('main')!.className).toBe(before)
    expect(container.querySelector('main')!.contains(toggleButton())).toBe(false)
  })
})
