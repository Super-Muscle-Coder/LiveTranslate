// U-010: the session page asks the board to follow the saved choice when no session runs and the board holds text; the label of the
// "show the source line" switch says it is for one-way. Routers faked.
import { cleanup, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionPage } from '../SessionPage'
import { board, frame, line, mountPage, running, settings, stubFrames } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const withSelection = (sessionMode: 'one_way' | 'conversation', conversationLanguages: string[]) => async () => ({
  kind: 'ok' as const,
  view: settings({ selection: { ...settings().selection, sessionMode, conversationLanguages } }),
})

async function mountWithText(opts: Parameters<typeof mountPage>[1]) {
  const t = mountPage(<SessionPage />, opts)
  await screen.findByLabelText('Chọn micro')
  t.push(board({ lines: [line()] }))
  await frame()
  return t
}

describe('reload with no running session', () => {
  it('saved conversation + text on the board: the board is asked to restore with the saved choice', async () => {
    const t = await mountWithText({ settings: withSelection('conversation', ['vi', 'en']) })
    expect(t.showSubtitles.restoreConversation).toHaveBeenLastCalledWith('conversation', ['vi', 'en'])
  })

  it('saved one-way: asked with one_way', async () => {
    const t = await mountWithText({ settings: withSelection('one_way', ['vi', 'en']) })
    expect(t.showSubtitles.restoreConversation).toHaveBeenLastCalledWith('one_way', ['vi', 'en'])
  })

  it('settings that could not be read: asked with null (the plain board)', async () => {
    const t = await mountWithText({ settings: async () => ({ kind: 'unreachable', message: 'x' }) })
    expect(t.showSubtitles.restoreConversation).toHaveBeenLastCalledWith(null, [])
  })

  it('no text on the board: not asked', async () => {
    const t = mountPage(<SessionPage />, { settings: withSelection('conversation', ['vi', 'en']) })
    await screen.findByLabelText('Chọn micro')
    await frame()
    expect(t.showSubtitles.restoreConversation).not.toHaveBeenCalled()
  })

  it('(v) a running session: the board follows the session as before, the saved choice is not used', async () => {
    const t = mountPage(<SessionPage />, { session: { ...running, listenOptions: [], sessionLanguages: [] }, settings: withSelection('conversation', ['vi', 'en']) })
    await screen.findByLabelText('Chọn micro')
    t.push(board({ lines: [line()] }))
    await frame()
    expect(t.showSubtitles.restoreConversation).not.toHaveBeenCalled()
    expect(t.showSubtitles.setConversation).toHaveBeenCalled()
  })
})
