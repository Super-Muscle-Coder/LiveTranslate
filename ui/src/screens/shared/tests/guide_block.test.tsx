// Plan U-005 Viec 2.3: the microphone guide's link is a button that opens the Windows page through the bridge, in the
// application window only.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import type { GuideContent } from '../../../logic/workflows/choose_session/routers'
import { LogicContext } from '../../logic_context'
import type { LogicRouters } from '../../logic_context'
import { fakeNativeDialogs } from '../../tests/fake_native_dialogs'
import { GuideBlock } from '../GuideBlock'

afterEach(cleanup)

const guide: GuideContent = {
  title: 'Cho phép ứng dụng máy tính dùng micro',
  steps: ['Mở Cài đặt của Windows.', 'Chọn Micro.'],
  linkLabel: 'Mở trang Micro trong Cài đặt Windows',
  linkHref: 'ms-settings:privacy-microphone',
  note: 'Quyền micro của trình duyệt không liên quan.',
}

function mount(native = fakeNativeDialogs()) {
  render(
    <LogicContext.Provider value={{ nativeDialogs: native.routers } as unknown as LogicRouters}>
      <GuideBlock guide={guide} />
    </LogicContext.Provider>,
  )
  return native
}

describe('in a browser (no bridge)', () => {
  it('the link to ms-settings: stays, exactly as before, and no button', () => {
    const t = mount()
    const link = screen.getByRole('link', { name: guide.linkLabel }) as HTMLAnchorElement
    expect(link.getAttribute('href')).toBe('ms-settings:privacy-microphone')
    expect(link.getAttribute('rel')).toContain('noopener')
    expect(screen.queryByRole('button')).toBeNull()
    expect(t.mocks.openMicrophoneSettings).not.toHaveBeenCalled()
  })
})

describe('in the application window (bridge present)', () => {
  it('a button with the same words asks Routers to open the settings; there is no link', async () => {
    const t = mount(fakeNativeDialogs({ available: true }))
    expect(screen.queryByRole('link')).toBeNull()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: guide.linkLabel }))
    })
    expect(t.mocks.openMicrophoneSettings).toHaveBeenCalledOnce()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('the steps and the note are still there', () => {
    mount(fakeNativeDialogs({ available: true }))
    expect(screen.getByText(guide.title)).toBeTruthy()
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(screen.getByText(guide.note)).toBeTruthy()
  })

  it('a bridge that could not open the page: the sentence, shown as an alert, and the guide stays usable', async () => {
    const t = mount(
      fakeNativeDialogs({
        available: true,
        openMicrophoneSettings: async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_INTERNAL', message: 'Không mở được Cài đặt của Windows.', fieldErrors: {} }),
      }),
    )
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: guide.linkLabel }))
    })
    expect((await screen.findByRole('alert')).textContent).toBe('Không mở được Cài đặt của Windows.')
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(t.mocks.openMicrophoneSettings).toHaveBeenCalledOnce()
  })

  it('the failure sentence goes away after a later success', async () => {
    let calls = 0
    mount(
      fakeNativeDialogs({
        available: true,
        openMicrophoneSettings: async () => {
          calls += 1
          return calls === 1
            ? { kind: 'unreachable', message: 'Không mở được Cài đặt của Windows.' }
            : { kind: 'ok', view: { opened: true } }
        },
      }),
    )
    const press = () =>
      act(async () => {
        fireEvent.click(screen.getByRole('button', { name: guide.linkLabel }))
      })
    await press()
    expect(screen.getByRole('alert')).toBeTruthy()
    await press()
    expect(screen.queryByRole('alert')).toBeNull()
  })
})

describe('the bridge appears after the page painted', () => {
  it('link first, button after the bridge says it is ready', async () => {
    const t = mount()
    expect(screen.getByRole('link', { name: guide.linkLabel })).toBeTruthy()
    await act(async () => {
      t.appear()
    })
    expect(screen.queryByRole('link')).toBeNull()
    expect(screen.getByRole('button', { name: guide.linkLabel })).toBeTruthy()
  })
})
