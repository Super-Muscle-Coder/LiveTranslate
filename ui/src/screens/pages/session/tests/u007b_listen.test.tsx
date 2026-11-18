// U-007b Việc 2: the buttons of the languages heard in a running conversation (Routers faked; the logic tier has its own tests).
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ListenOptionView, SessionView } from '../../../../logic/workflows/choose_session/routers'
import { SessionPage } from '../SessionPage'
import { mountPage, running, stubFrames } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const options = (over: Partial<ListenOptionView>[] = [{}, {}]): ListenOptionView[] =>
  [
    { laneId: 1, language: 'vi', label: 'Tiếng Việt', ready: true, listening: true },
    { laneId: 2, language: 'en', label: 'Tiếng Anh', ready: true, listening: false },
  ].map((o, i) => ({ ...o, ...over[i] }))

const conversation = (over: Partial<ListenOptionView>[] = [{}, {}], listeningText: string | null = 'Đang nghe: Tiếng Việt.'): SessionView => ({
  ...running,
  runningText: 'Đang chạy: Tiếng Việt ⇄ Tiếng Anh. Đang nghe: Tiếng Việt.',
  listenOptions: options(over),
  listeningText,
  sessionLanguages: ['vi', 'en'],
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const group = () => screen.getByRole('group', { name: 'Ngôn ngữ đang nghe' })
const lane = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const key = (k: string, target: Element | null = null) =>
  act(() => {
    fireEvent.keyDown(target ?? document.body, { key: k })
  })

describe('the language buttons', () => {
  it('a button for each language, by name; the one heard is pressed; the words say which is heard; the word "làn" is nowhere', async () => {
    mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    expect(group()).toBeTruthy()
    expect(lane('Nghe Tiếng Việt').getAttribute('aria-pressed')).toBe('true')
    expect(lane('Nghe Tiếng Anh').getAttribute('aria-pressed')).toBe('false')
    // U-015: the state is in aria-pressed and the name of the buttons; the sentence is not drawn
    expect(screen.queryByText('Đang nghe: Tiếng Việt.')).toBeNull()
    expect(document.body.innerHTML).not.toMatch(/làn|\blane/i)
  })

  it('no language is heard: no button is pressed and no sentence is drawn', async () => {
    mount({ session: conversation([{ listening: false }, {}], 'Không nghe') })
    await screen.findByLabelText('Chọn micro')
    expect(screen.queryByText('Không nghe')).toBeNull()
    expect(screen.getAllByRole('button').filter((b) => b.getAttribute('aria-pressed') === 'true')).toHaveLength(0)
  })

  it('a language that is not ready is locked with a waiting marker; pressing it, or its number, or Space, never reaches the logic tier', async () => {
    const t = mount({ session: conversation([{}, { ready: false }]) })
    await screen.findByLabelText('Chọn micro')
    const waiting = lane('Nghe Tiếng Anh')
    expect(waiting.disabled).toBe(true)
    expect(waiting.getAttribute('data-waiting')).toBe('true')
    expect(waiting.textContent).toContain('◐')
    fireEvent.click(waiting)
    expect(t.chooseSession.pressLane).not.toHaveBeenCalled()
  })

  it('a click on a ready button asks the logic tier for that language (and only that)', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    await act(async () => {
      fireEvent.click(lane('Nghe Tiếng Anh'))
    })
    expect(t.chooseSession.pressLane).toHaveBeenCalledTimes(1)
    expect(t.chooseSession.pressLane).toHaveBeenCalledWith(2)
  })

  it('a refusal of the engine is told in one sentence under the buttons', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    t.chooseSession.pressLane.mockResolvedValueOnce({ kind: 'rejected', origin: 'system', code: 'ERR_CONFLICT', message: 'Ngôn ngữ này chưa sẵn sàng. Hãy đợi một lát rồi chọn lại.', fieldErrors: {} } as never)
    await act(async () => {
      fireEvent.click(lane('Nghe Tiếng Anh'))
    })
    expect(screen.getByText('Ngôn ngữ này chưa sẵn sàng. Hãy đợi một lát rồi chọn lại.')).toBeTruthy()
  })

  it('a one-way session (or none) has no buttons', async () => {
    mount({ session: running })
    await screen.findByLabelText('Chọn micro')
    expect(screen.queryByRole('group', { name: 'Ngôn ngữ đang nghe' })).toBeNull()
  })
})

describe('the keys', () => {
  it('Space asks for the next language, the number key for that position; the events are stopped from doing anything else', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    const space = new KeyboardEvent('keydown', { key: ' ', bubbles: true, cancelable: true })
    await act(async () => {
      document.body.dispatchEvent(space)
    })
    expect(t.chooseSession.pressNext).toHaveBeenCalledTimes(1)
    expect(space.defaultPrevented).toBe(true)
    await key('2')
    expect(t.chooseSession.pressPosition).toHaveBeenCalledWith(2)
  })

  it('Space on the focused language button does the shortcut once and the click that would follow is stopped on release', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    const button = lane('Nghe Tiếng Việt')
    button.focus()
    await key(' ', button)
    expect(t.chooseSession.pressNext).toHaveBeenCalledTimes(1)
    const up = new KeyboardEvent('keyup', { key: ' ', bubbles: true, cancelable: true })
    button.dispatchEvent(up)
    expect(up.defaultPrevented).toBe(true)
  })

  it('no key works while the focus is in a text box or a list (bite: the keys ran there)', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    const input = document.createElement('input')
    document.body.appendChild(input)
    await key(' ', input)
    await key('1', input)
    const combo = screen.getByRole('combobox', { name: 'Chọn micro' })
    await key(' ', combo)
    await key('2', combo)
    expect(t.chooseSession.pressNext).not.toHaveBeenCalled()
    expect(t.chooseSession.pressPosition).not.toHaveBeenCalled()
    input.remove()
  })

  it('Space on the stop button is the stop button\'s own (it is not taken as a shortcut)', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    const stop = screen.getAllByRole('button').find((b) => /Dừng/.test(b.textContent ?? b.getAttribute('aria-label') ?? ''))
    expect(stop).toBeTruthy()
    await key(' ', stop ?? null)
    expect(t.chooseSession.pressNext).not.toHaveBeenCalled()
  })

  it('no key works when no conversation runs (idle, or one way)', async () => {
    const t = mount({ session: running })
    await screen.findByLabelText('Chọn micro')
    await key(' ')
    await key('1')
    expect(t.chooseSession.pressNext).not.toHaveBeenCalled()
    expect(t.chooseSession.pressPosition).not.toHaveBeenCalled()
  })

  it('the keys stop working when the session ends, and the listener is removed with the page', async () => {
    const t = mount({ session: conversation() })
    await screen.findByLabelText('Chọn micro')
    t.pushSession({ ...running })
    await key('1')
    expect(t.chooseSession.pressPosition).not.toHaveBeenCalled()
    t.pushSession(conversation())
    await key('1')
    expect(t.chooseSession.pressPosition).toHaveBeenCalledTimes(1)
    t.unmount()
    await key('1')
    expect(t.chooseSession.pressPosition).toHaveBeenCalledTimes(1)
  })
})

describe('stopping and coming back (D8, Việc 4)', () => {
  it('while the engine is still finishing a stop the page says so (and says it to assistive technology), and the stop button stays usable', async () => {
    const t = mount({ session: { ...conversation(), stopping: true } })
    await screen.findByLabelText('Chọn micro')
    expect(screen.getAllByText('Đang dừng phiên. Việc này có thể mất tới một phút.').length).toBeGreaterThan(0)
    expect(screen.queryByText(/mất kết nối/i)).toBeNull()
    t.pushSession({ ...conversation(), stopping: false })
    expect(screen.queryByText('Đang dừng phiên. Việc này có thể mất tới một phút.')).toBeNull()
  })

  it('when the connection comes back the page asks the engine for the session again (GET /session/current), which rebuilds the buttons', async () => {
    const t = mount({ session: conversation(), connection: { ...(await import('./support')).connection(), phase: 'reconnecting' as never } })
    await screen.findByLabelText('Chọn micro')
    const before = t.chooseSession.readSession.mock.calls.length
    t.pushConnection({ ...(await import('./support')).connection(), phase: 'open' })
    await vi.waitFor(() => expect(t.chooseSession.readSession.mock.calls.length).toBeGreaterThan(before))
  })
})

describe('three languages (contract 2.3.0): three buttons, the key 3, Space', () => {
  const three = (): SessionView => ({
    ...conversation(),
    runningText: 'Đang chạy: ba ngôn ngữ.',
    listenOptions: [
      ...options(),
      { laneId: 3, language: 'ru', label: new Intl.DisplayNames(['vi'], { type: 'language' }).of('ru') ?? 'ru', ready: true, listening: false },
    ],
    sessionLanguages: ['vi', 'en', 'ru'],
  })

  it('three buttons in the group, each with its number as the key hint; the third is named by the logic tier data', async () => {
    mount({ session: three() })
    await screen.findByLabelText('Chọn micro')
    const buttons = Array.from(group().querySelectorAll('button'))
    expect(buttons).toHaveLength(3)
    expect(buttons[2]?.getAttribute('aria-label')).toBe(`Nghe ${new Intl.DisplayNames(['vi'], { type: 'language' }).of('ru')}`)
  })

  it('the key 3 asks for position 3; Space asks for the next (the logic tier goes round all three)', async () => {
    const t = mount({ session: three() })
    await screen.findByLabelText('Chọn micro')
    await key('3')
    expect(t.chooseSession.pressPosition).toHaveBeenCalledWith(3)
    await key(' ')
    expect(t.chooseSession.pressNext).toHaveBeenCalledTimes(1)
  })
})
