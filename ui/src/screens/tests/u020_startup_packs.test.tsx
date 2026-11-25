// U-020: once the connection is ok the packs are checked in the background, once; it blocks nothing.
import { act, cleanup, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { AppRoot } from '../app_root'
import { SCREEN_SETTINGS, connection, mountPage } from '../pages/session/tests/support'

afterEach(cleanup)

describe('the check of the packs at the start', () => {
  it('is asked once after the connection is ok and does not stop the machine check or the page', async () => {
    const t = mountPage(<AppRoot enabledPages={['session', 'settings']} settings={SCREEN_SETTINGS} />, { connection: connection() })
    await act(async () => undefined)
    expect(t.managePacks.autoVerify).toHaveBeenCalledTimes(1)
    expect(t.checkMachine.ensureProfile).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('navigation', { name: 'Các trang' })).toBeTruthy()
  })
})
