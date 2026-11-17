import { describe, expect, it } from 'vitest'
import { listenKeyAction } from '../listen_keys'

const key = (k: string, over: Partial<Parameters<typeof listenKeyAction>[0]> = {}) => ({ key: k, ctrlKey: false, altKey: false, metaKey: false, repeat: false, defaultPrevented: false, ...over })
const el = (html: string): HTMLElement => {
  const host = document.createElement('div')
  host.innerHTML = html
  document.body.appendChild(host)
  return host.firstElementChild as HTMLElement
}

describe('which key presses choose a language (D3)', () => {
  it('Space = the next one; 1-9 = that position; 0 and letters mean nothing', () => {
    expect(listenKeyAction(key(' '), document.body)).toEqual({ kind: 'next' })
    expect(listenKeyAction(key('1'), document.body)).toEqual({ kind: 'position', position: 1 })
    expect(listenKeyAction(key('9'), document.body)).toEqual({ kind: 'position', position: 9 })
    expect(listenKeyAction(key('0'), document.body)).toBeNull()
    expect(listenKeyAction(key('a'), document.body)).toBeNull()
    expect(listenKeyAction(key('12'), document.body)).toBeNull()
  })

  it('nothing happens while somebody types, picks from a list or answers a dialog', () => {
    for (const html of ['<input />', '<textarea></textarea>', '<select></select>', '<div contenteditable="true"></div>', '<button role="combobox"></button>', '<ul role="listbox"><li role="option" id="o"></li></ul>', '<div role="dialog"><span id="s"></span></div>', '<div role="alertdialog"><button id="b"></button></div>']) {
      const root = el(html)
      const target = root.querySelector('#o, #s, #b') ?? root
      expect(listenKeyAction(key(' '), target)).toBeNull()
      expect(listenKeyAction(key('1'), target)).toBeNull()
    }
  })

  it('a key with Ctrl, Alt or Meta, a held-down Space, and an event somebody already handled, are not ours', () => {
    expect(listenKeyAction(key('1', { ctrlKey: true }), document.body)).toBeNull()
    expect(listenKeyAction(key('1', { altKey: true }), document.body)).toBeNull()
    expect(listenKeyAction(key(' ', { metaKey: true }), document.body)).toBeNull()
    expect(listenKeyAction(key(' ', { repeat: true }), document.body)).toBeNull()
    expect(listenKeyAction(key(' ', { defaultPrevented: true }), document.body)).toBeNull()
  })

  it('Space on another focused button is left to it (one press must not do two things); Space on a language button is the shortcut; a number works anywhere', () => {
    const other = el('<button>Dừng</button>')
    expect(listenKeyAction(key(' '), other)).toBeNull()
    expect(listenKeyAction(key('2'), other)).toEqual({ kind: 'position', position: 2 })
    const group = el('<div data-choice-toggles="true"><button id="g">Tiếng Việt</button></div>')
    expect(listenKeyAction(key(' '), group.querySelector('#g'))).toEqual({ kind: 'next' })
    expect(listenKeyAction(key(' '), el('<a href="#x">x</a>'))).toBeNull()
    expect(listenKeyAction(key(' '), el('<div role="switch"></div>'))).toBeNull()
  })

  it('no target (the document itself) still works', () => {
    expect(listenKeyAction(key(' '), null)).toEqual({ kind: 'next' })
  })
})

describe('language summary with three languages', () => {
  it('lists all three codes without a "+N" (max summary codes is 3)', async () => {
    const { languageSummary } = await import('../language_summary')
    expect(languageSummary(['vi', 'en', 'ru'])).toBe('VI, EN, RU')
    expect(languageSummary(['vi', 'en', 'ru', 'fr'])).toBe('VI, EN, RU +1')
  })
})
