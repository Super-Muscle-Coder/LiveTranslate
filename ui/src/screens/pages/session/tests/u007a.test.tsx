// U-007a Q1: the two modes of the "Mở phiên" page, with every Router faked (the logic tier has its own tests).
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { chooseOption, optionTexts, selectedValue } from '../../../../tests/select_support'
import { SessionPage } from '../SessionPage'
import { conversationOf, mountPage, openSettings, setupView, stubFrames } from './support'
import type { MountOptions } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mount = (opts: MountOptions = {}) => mountPage(<SessionPage />, opts)
const ready = () => screen.findByLabelText('Chọn micro')
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const mode = (name: string) => screen.getByRole('radio', { name }) as HTMLButtonElement
const dropdown = () => screen.getByRole('button', { name: /Ngôn ngữ tham gia/ }) as HTMLButtonElement
// the box of a language: the list is opened first when it is shut (a shut list is hidden from the accessibility tree)
const language = (name: string) => {
  if (dropdown().getAttribute('aria-expanded') === 'false') fireEvent.click(dropdown())
  return screen.getByRole('checkbox', { name }) as HTMLInputElement
}
const press = async (el: HTMLElement) => {
  await act(async () => {
    fireEvent.click(el)
  })
}
const prepared = (over: Parameters<typeof setupView>[0]) => ({ prepare: vi.fn(async () => ({ kind: 'ok', view: setupView(over) })) })

describe('the mode group', () => {
  it('two named modes, "Một chiều" first; the saved mode is the one on', async () => {
    mount()
    await ready()
    expect(screen.getByRole('radiogroup', { name: 'Chế độ phiên' })).toBeTruthy()
    expect([mode('Một chiều'), mode('Hội thoại')].map((m) => m.getAttribute('aria-checked'))).toEqual(['true', 'false'])
    expect(screen.queryAllByRole('checkbox', { hidden: true })).toHaveLength(0)
  })

  it('a saved conversation opens in conversation mode', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    expect(mode('Hội thoại').getAttribute('aria-checked')).toBe('true')
    expect(dropdown().textContent).toContain('VI, EN')
    expect(screen.queryByLabelText('Ngôn ngữ nghe')).toBeNull()
  })

  it('the word "lane" is nowhere: not in the words, not in the names of the controls', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    expect(document.body.innerHTML).not.toMatch(/làn|\blane/i)
  })
})

describe('one way', () => {
  it('the language heard offers every language heard; the target offers the translations of it and subtitles only', async () => {
    mount()
    await ready()
    expect(optionTexts('Ngôn ngữ nghe')).toEqual(['Tiếng Việt', 'Tiếng Anh'])
    expect(optionTexts('Dịch sang')).toEqual(['Tiếng Anh', 'Chỉ phụ đề'])
  })

  it('changing the language heard changes the targets and keeps a sensible target', async () => {
    mount()
    await ready()
    chooseOption('Ngôn ngữ nghe', 'en')
    expect(optionTexts('Dịch sang')).toEqual(['Tiếng Việt', 'Chỉ phụ đề'])
    // vi -> en was chosen: after the change to "en" the target "en" is not a translation any more, so the first target is taken
    expect(selectedValue('Dịch sang')).toBe('vi')
  })

  it('subtitles only stays subtitles only when the language heard changes', async () => {
    mount()
    await ready()
    chooseOption('Dịch sang', 'vi') // vi heard, shown as vi: subtitles only
    chooseOption('Ngôn ngữ nghe', 'en')
    expect(selectedValue('Dịch sang')).toBe('en')
  })

  it('Start sends the mode, the pair, and the conversation set beside it', async () => {
    const t = mount()
    await ready()
    await press(button('Bắt đầu'))
    expect(t.chooseSession.start).toHaveBeenCalledWith({ deviceId: '', mode: 'one_way', sourceLang: 'vi', targetLang: 'en', conversationLanguages: ['vi', 'en'] })
  })
})

describe('conversation', () => {
  it('a box for each language heard; the ones chosen are on; Start is on for a pair that works', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    expect(['Tiếng Việt', 'Tiếng Anh', 'Tiếng Pháp'].map((n) => String(language(n).checked))).toEqual(['true', 'true', 'false'])
    expect(button('Bắt đầu').disabled).toBe(false)
  })

  it('the language that cannot be added is locked; with the set not full it says why, with the set full it says nothing', async () => {
    mount({ fakes: prepared({ selectedMode: 'conversation', selectedConversationLanguages: ['vi', 'en'] }) })
    await ready()
    expect(language('Tiếng Pháp').disabled).toBe(true)
    expect(screen.queryByText('Chưa có gói dịch giữa các ngôn ngữ này')).toBeNull()
    await press(language('Tiếng Việt')) // vi off: en alone; fr cannot join en
    expect(screen.getByText('Chưa có gói dịch giữa các ngôn ngữ này')).toBeTruthy()
    expect(language('Tiếng Pháp').disabled).toBe(true)
    expect(button('Bắt đầu').disabled).toBe(true)
  })

  it('every press asks the logic tier what is allowed (the screen holds no rule)', async () => {
    const t = mount({ fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    await press(language('Tiếng Anh'))
    expect(t.chooseSession.evaluateConversation).toHaveBeenLastCalledWith(['vi'])
    await press(language('Tiếng Anh'))
    expect(t.chooseSession.evaluateConversation).toHaveBeenLastCalledWith(['vi', 'en'])
  })

  it('Start sends the languages in the order they were chosen', async () => {
    const t = mount({ fakes: prepared({ selectedMode: 'conversation', selectedConversationLanguages: ['vi'], conversation: conversationOf(['vi']) }) })
    await ready()
    await press(language('Tiếng Anh'))
    await press(button('Bắt đầu'))
    expect(t.chooseSession.start).toHaveBeenCalledWith({ deviceId: '', mode: 'conversation', sourceLang: 'vi', targetLang: 'en', conversationLanguages: ['vi', 'en'] })
  })

  it('switching to conversation and back keeps the one-way choice', async () => {
    mount()
    await ready()
    chooseOption('Dịch sang', 'vi')
    await press(mode('Hội thoại'))
    expect(screen.queryByLabelText('Dịch sang')).toBeNull()
    await press(mode('Một chiều'))
    expect(selectedValue('Dịch sang')).toBe('vi')
  })

  it('a rejected conversation set is shown under the language list', async () => {
    mount({
      fakes: {
        ...prepared({ selectedMode: 'conversation' }),
        start: vi.fn(async () => ({ kind: 'rejected', origin: 'input', code: 'INPUT_FORMAT', message: 'x', fieldErrors: { conversationLanguages: 'Giá trị không nằm trong danh sách cho phép.' } })),
      },
    })
    await ready()
    await press(button('Bắt đầu'))
    expect((await screen.findByText('Giá trị không nằm trong danh sách cho phép.')).textContent).toBeTruthy()
  })

  it('while a session runs the modes and the languages cannot be changed', async () => {
    mount({ session: { running: true, recordsText: false, runningText: 'Đang chạy', stopping: false, listenOptions: [], listeningText: null, sessionLanguages: [], canStart: false, canStop: true }, fakes: prepared({ selectedMode: 'conversation' }) })
    await ready()
    openSettings() // U-014: collapsed while running; the arrow opens the locked settings
    expect(mode('Một chiều').disabled).toBe(true)
    expect(dropdown().disabled).toBe(true)
  })
})

describe('no language at all', () => {
  it('only the guiding sentence: no mode group, no language control, Start off', async () => {
    mount({ fakes: prepared({ oneWay: { sources: [], targets: {} }, selectedSourceLang: '', selectedTargetLang: '', noLanguageText: 'Chưa có gói nhận dạng giọng nói.', conversationAvailable: false }) })
    await ready()
    expect(screen.queryByRole('radiogroup', { name: 'Chế độ phiên' })).toBeNull()
    expect(screen.queryByLabelText('Ngôn ngữ nghe')).toBeNull()
    expect(button('Bắt đầu').disabled).toBe(true)
  })
})
