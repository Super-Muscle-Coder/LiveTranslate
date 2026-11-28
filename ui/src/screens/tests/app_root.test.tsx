// U-006a Q1-Q3, Q8: which pages the app root offers and lets a page reach. The page table is replaced by three small pages so the
// test can press goTo / isEnabled directly: 'session' and 'settings' are on, 'packs' is the hidden one.
import { act, cleanup, fireEvent, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AppRoot } from '../app_root'
import { SCREEN_SETTINGS, mountPage } from '../pages/session/tests/support'

vi.mock('../navigation', async () => {
  const { useNavigation } = await import('../navigation_context')
  const Probe = ({ name }: { name: string }) => {
    const nav = useNavigation()
    return (
      <div>
        <p>{`page ${name}`}</p>
        <p>{`packs on: ${String(nav.isEnabled('packs'))}; settings on: ${String(nav.isEnabled('settings'))}`}</p>
        <button type="button" onClick={() => nav.goTo('settings')}>
          go settings
        </button>
        <button type="button" onClick={() => nav.goTo('packs')}>
          go packs
        </button>
        <button type="button" onClick={() => nav.goTo('no_such_page')}>
          go nowhere
        </button>
      </div>
    )
  }
  return {
    NAVIGATION: [
      { key: 'session', titleKey: 'nav.session', layout: 'main', inMenu: true, page: () => <Probe name="session" /> },
      { key: 'settings', titleKey: 'nav.settings', layout: 'main', inMenu: true, page: () => <Probe name="settings" /> },
      { key: 'packs', titleKey: 'nav.packs', layout: 'main', inMenu: true, page: () => <Probe name="packs" /> },
    ],
  }
})

afterEach(cleanup)

const settingsOf = SCREEN_SETTINGS
const menu = () =>
  within(screen.getByRole('navigation', { name: 'Các trang' }))
    .getAllByRole('button')
    .map((b) => b.textContent)
const press = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}

describe('the app root and the pages that are on', () => {
  it('the menu holds only the enabled menu pages, under the name of the application', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    expect(menu()).toEqual(['Mở phiên', 'Cài đặt'])
    expect(within(screen.getByRole('navigation', { name: 'Các trang' })).getByRole('img', { name: 'Live Translate' })).toBeTruthy()
    expect(screen.getByText('page session')).toBeTruthy()
  })

  it('no connection badge in the layout any more', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    expect(screen.queryByText('Đã kết nối')).toBeNull()
  })

  it('the menu button of an enabled page switches to it, and the current page is marked', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    expect(within(screen.getByRole('navigation')).getByRole('button', { name: 'Mở phiên' }).getAttribute('aria-current')).toBe('page')
    fireEvent.click(within(screen.getByRole('navigation')).getByRole('button', { name: 'Cài đặt' }))
    expect(screen.getByText('page settings')).toBeTruthy()
    expect(within(screen.getByRole('navigation')).getByRole('button', { name: 'Cài đặt' }).getAttribute('aria-current')).toBe('page')
  })

  it('goTo an enabled page works', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    await press('go settings')
    expect(screen.getByText('page settings')).toBeTruthy()
  })

  it('goTo a hidden page is refused: the page stays', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    await press('go packs')
    expect(screen.getByText('page session')).toBeTruthy()
    expect(screen.queryByText('page packs')).toBeNull()
  })

  it('goTo an unknown key (such as the former subtitles-only page) is refused too', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    await press('go nowhere')
    expect(screen.getByText('page session')).toBeTruthy()
  })

  it('isEnabled tells a page which other pages are on', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings']} settings={settingsOf} />)
    await act(async () => undefined)
    expect(screen.getByText('packs on: false; settings on: true')).toBeTruthy()
  })

  it('with the full list the hidden page is in the menu, reachable and enabled (the Main-level tests of those pages build it so)', async () => {
    mountPage(<AppRoot enabledPages={['session', 'settings', 'packs']} settings={settingsOf} />)
    await act(async () => undefined)
    expect(menu()).toEqual(['Mở phiên', 'Cài đặt', 'Gói ngôn ngữ'])
    expect(screen.getByText('packs on: true; settings on: true')).toBeTruthy()
    await press('go packs')
    expect(screen.getByText('page packs')).toBeTruthy()
  })
})
