import { act, cleanup, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SESSION, board, connection, frame, guide, mountPage, paint, settings, stubFrames } from '../../session/tests/support'
import type { MountOptions } from '../../session/tests/support'
import { SubtitlesOnlyPage } from '../SubtitlesOnlyPage'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mount = (opts: MountOptions = {}) => mountPage(<SubtitlesOnlyPage />, opts)

// These cases were the 'only' half of the old subtitle_view page tests; the window is unchanged except that it scrolls like the panel.
describe('the subtitles-only window', () => {
  it('shows the subtitles and the status, and none of the controls', async () => {
    const t = mount()
    t.push(board({ noticeText: 'Mất micro, đang chờ kết nối lại.', noticeSeverity: 'warning' }))
    await frame()
    expect(within(screen.getByRole('region', { name: 'Dòng phụ đề' })).getByText('Xin chào.')).toBeTruthy()
    expect(screen.getByText('Mất micro, đang chờ kết nối lại.')).toBeTruthy()
    expect(screen.queryByRole('button')).toBeNull()
    expect(screen.queryByRole('heading')).toBeNull()
    expect(screen.queryByRole('navigation')).toBeNull()
  })

  it('before the first line it shows the dim glyph and no instruction (U-006c S2; no page of the main window is named)', async () => {
    mount()
    expect(screen.queryByText(/Chưa có phụ đề/)).toBeNull()
    expect(screen.getByRole('group', { name: 'Các dòng phụ đề' }).querySelector('svg')).not.toBeNull()
    expect(screen.queryByText(/Chuẩn bị phiên/)).toBeNull()
  })

  it('acknowledges what it painted, like the main window (its own client_id is the engine side of this)', async () => {
    const t = mount()
    t.push(board({ paintTarget: { seq: 12, sessionId: SESSION } }))
    await paint()
    expect(t.showSubtitles.acknowledgeRendered).toHaveBeenCalledWith({ seq: 12, sessionId: SESSION })
  })

  it('takes the theme from the settings for the whole window', async () => {
    const t = mount({ settings: async () => ({ kind: 'ok', view: settings({ theme: 'light' }) }) })
    await act(async () => undefined)
    t.push(board())
    await frame()
    expect(document.querySelector('[data-theme="light"]')).not.toBeNull()
  })

  it('a connection that is not open is announced here too (this window has no header)', async () => {
    mount({ connection: connection({ phase: 'failed', severity: 'problem', phaseLabel: 'Kết nối thất bại', statusMessage: 'Kết nối này đã bị thay thế.' }) })
    expect((await screen.findByRole('alert')).textContent).toContain('Kết nối này đã bị thay thế.')
  })

  it('the label of a session that writes text to the log is shown here too', async () => {
    mount({ session: { running: true, recordsText: true, runningText: 'x', canStart: false, canStop: true } })
    expect(await screen.findByText('Đang ghi chữ để đo')).toBeTruthy()
  })

  it('mic_silent comes with the Windows permission guide in this window too', async () => {
    const t = mount()
    t.push(board({ noticeText: 'Micro đang im lặng.', noticeSeverity: 'warning', noticeGuide: guide }))
    await frame()
    expect(screen.getByText(guide.title)).toBeTruthy()
    expect((screen.getByRole('link', { name: guide.linkLabel }) as HTMLAnchorElement).getAttribute('href')).toBe('ms-settings:privacy-microphone')
  })

  it('the lines scroll in a named region that the keyboard can reach', async () => {
    mount()
    expect(screen.getByRole('group', { name: 'Các dòng phụ đề' }).getAttribute('tabindex')).toBe('0')
  })
})
