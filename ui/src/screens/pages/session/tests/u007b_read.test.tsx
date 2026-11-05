// U-007b Việc 3: the choice of the language the subtitles are read in (Routers faked).
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionPage } from '../SessionPage'
import { board, line, mountPage, running, settings, stubFrames } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const READ = { options: [{ code: 'vi', label: 'Tiếng Việt' }, { code: 'en', label: 'Tiếng Anh' }], selected: 'vi' }
const mount = (opts: MountOptions = {}, view: typeof READ | null = READ) => {
  const t = mountPage(<SessionPage />, { session: running, ...opts })
  t.chooseSession.readLanguageView.mockReturnValue(view)
  return t
}
const readGroup = () => screen.queryByRole('radiogroup', { name: 'Đọc phụ đề bằng' })

describe('the choice of the language read', () => {
  it('a group of the languages of the session, the one read is on; the board is told that language while the session runs', async () => {
    const t = mountPage(<SessionPage />, { session: running })
    t.chooseSession.readLanguageView.mockReturnValue(READ)
    t.pushSession({ ...running })
    await screen.findByLabelText('Chọn micro')
    expect(readGroup()).toBeTruthy()
    expect((screen.getByRole('radio', { name: 'Tiếng Việt' }) as HTMLElement).getAttribute('aria-checked')).toBe('true')
    expect((screen.getByRole('radio', { name: 'Tiếng Anh' }) as HTMLElement).getAttribute('aria-checked')).toBe('false')
    expect(t.showSubtitles.setReadLanguage).toHaveBeenLastCalledWith('vi')
  })

  it('choosing a language saves it as the setting (one call) and does nothing else', async () => {
    const t = mountPage(<SessionPage />, { session: running })
    t.chooseSession.readLanguageView.mockReturnValue(READ)
    t.pushSession({ ...running })
    await screen.findByLabelText('Chọn micro')
    await act(async () => {
      fireEvent.click(screen.getByRole('radio', { name: 'Tiếng Anh' }))
    })
    expect(t.manageSettings.setReadLanguage).toHaveBeenCalledTimes(1)
    expect(t.manageSettings.setReadLanguage).toHaveBeenCalledWith('en')
  })

  it('a refusal of the engine is told in a sentence', async () => {
    const t = mountPage(<SessionPage />, { session: running })
    t.chooseSession.readLanguageView.mockReturnValue(READ)
    t.manageSettings.setReadLanguage.mockResolvedValueOnce({ kind: 'rejected', origin: 'system', code: 'ERR_VALIDATION', message: 'Không lưu được ngôn ngữ đọc.', fieldErrors: {} } as never)
    t.pushSession({ ...running })
    await screen.findByLabelText('Chọn micro')
    await act(async () => {
      fireEvent.click(screen.getByRole('radio', { name: 'Tiếng Anh' }))
    })
    expect(screen.getByText('Không lưu được ngôn ngữ đọc.')).toBeTruthy()
  })

  it('a one-way session (no view) shows no choice and tells the board to read as it comes (null)', async () => {
    const t = mount({}, null)
    t.pushSession({ ...running })
    await screen.findByLabelText('Chọn micro')
    expect(readGroup()).toBeNull()
    expect(t.showSubtitles.setReadLanguage).toHaveBeenLastCalledWith(null)
  })

  it('the saved read_language of the settings is what the logic tier is asked about (bite: read_language ignored)', async () => {
    const t = mountPage(<SessionPage />, { session: running, settings: async () => ({ kind: 'ok', view: settings({ readLanguage: 'en' }) }) })
    t.chooseSession.readLanguageView.mockReturnValue(READ)
    t.pushSession({ ...running })
    await screen.findByLabelText('Chọn micro')
    await vi.waitFor(() => expect(t.chooseSession.readLanguageView).toHaveBeenCalledWith('en', 'vi'))
  })

  it('nothing is told to the board when no session runs (it keeps the language it had)', async () => {
    const t = mountPage(<SessionPage />)
    await screen.findByLabelText('Chọn micro')
    expect(t.showSubtitles.setReadLanguage).not.toHaveBeenCalled()
  })
})

describe('what the board draws (D5)', () => {
  it('a sentence waiting for its translation has a mark; who spoke is written above when several languages share the board', async () => {
    const t = mountPage(<SessionPage />)
    await screen.findByLabelText('Chọn micro')
    t.push(board({ lines: [line({ translation: null, translationLang: null, pending: true, languageLabel: 'Tiếng Việt' }), line({ key: 'x:2', sourceStable: 'Hello.', translation: null, sourceLang: 'en', languageLabel: 'Tiếng Anh' })] }))
    await act(async () => {
      await Promise.resolve()
    })
    const { frame } = await import('./support')
    await frame()
    expect(document.querySelector('[data-pending="true"]')).toBeTruthy()
    expect(document.querySelector('[data-pending="true"]')?.getAttribute('title')).toBe('Đang chờ bản dịch')
    expect(screen.getAllByText('Tiếng Việt').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Tiếng Anh').length).toBeGreaterThan(0)
  })

  it('with one language nothing says who spoke and nothing waits', async () => {
    const t = mountPage(<SessionPage />)
    await screen.findByLabelText('Chọn micro')
    t.push(board())
    const { frame } = await import('./support')
    await frame()
    expect(document.querySelector('[data-pending="true"]')).toBeNull()
  })
})
