// U-019 B: the colour mode of the application. Unit tests of applyTheme (what is put on <html>) and Main driven in jsdom with a stubbed
// engine: ui_theme from the settings rules, 'system' follows prefers-color-scheme and changes the moment Windows changes, nothing is
// kept in the browser (R12), and a mode change does not reload the page.
import { act, cleanup, waitFor } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { applyTheme } from '../apply_theme'
import type { ThemeMode } from '../apply_theme'
import { startTracked as start, unmountApps } from './app_roots'
import { ALL_PAGES } from './all_pages'
import { SRC } from './css_support'

// a matchMedia whose answer a test can flip, like Windows changing its mode
function fakeSystem(startLight: boolean) {
  let light = startLight
  const listeners = new Set<() => void>()
  const list = {
    get matches() {
      return light
    },
    media: '(prefers-color-scheme: light)',
    addEventListener: (_t: string, l: () => void) => listeners.add(l),
    removeEventListener: (_t: string, l: () => void) => listeners.delete(l),
  } as unknown as MediaQueryList
  return {
    matchMedia: (() => list) as unknown as (q: string) => MediaQueryList,
    flip: (toLight: boolean) => {
      light = toLight
      for (const l of [...listeners]) l()
    },
    listenerCount: () => listeners.size,
  }
}

function host(system: ReturnType<typeof fakeSystem> | null) {
  const attrs: Record<string, string> = {}
  let listener: (v: { theme: ThemeMode }) => void = () => undefined
  let subscribed = 0
  return {
    attrs,
    h: {
      root: { setAttribute: (n: string, v: string) => void (attrs[n] = v) },
      matchMedia: system === null ? undefined : system.matchMedia,
      subscribe: (l: (v: { theme: ThemeMode }) => void) => {
        listener = l
        subscribed += 1
        return () => {
          subscribed -= 1
        }
      },
    },
    settings: (theme: ThemeMode) => listener({ theme }),
    subscribed: () => subscribed,
  }
}

describe('applyTheme', () => {
  it('before the settings are read it follows the system (no flash of the wrong colours)', () => {
    const light = host(fakeSystem(true))
    applyTheme(light.h)
    expect(light.attrs['data-theme']).toBe('light')
    const dark = host(fakeSystem(false))
    applyTheme(dark.h)
    expect(dark.attrs['data-theme']).toBe('dark')
  })

  it('an old host without matchMedia gets dark', () => {
    const t = host(null)
    applyTheme(t.h)
    expect(t.attrs['data-theme']).toBe('dark')
  })

  it('the saved mode rules once the settings are read: light and dark ignore the system', () => {
    const system = fakeSystem(false)
    const t = host(system)
    applyTheme(t.h)
    t.settings('light')
    expect(t.attrs['data-theme']).toBe('light')
    system.flip(false)
    expect(t.attrs['data-theme']).toBe('light')
    t.settings('dark')
    system.flip(true)
    expect(t.attrs['data-theme']).toBe('dark')
  })

  it('"system" follows Windows, and changes the moment Windows changes (bite: a copy that ignores the change event stays behind)', () => {
    const system = fakeSystem(false)
    const t = host(system)
    applyTheme(t.h)
    t.settings('system')
    expect(t.attrs['data-theme']).toBe('dark')
    system.flip(true)
    expect(t.attrs['data-theme']).toBe('light')
    system.flip(false)
    expect(t.attrs['data-theme']).toBe('dark')
  })

  it('stopping removes both listeners', () => {
    const system = fakeSystem(true)
    const t = host(system)
    const stop = applyTheme(t.h)
    expect(system.listenerCount()).toBe(1)
    stop()
    expect(system.listenerCount()).toBe(0)
    expect(t.subscribed()).toBe(0)
  })

  it('its source keeps nothing in the browser (no localStorage, no sessionStorage; R12)', () => {
    const source = readFileSync(join(SRC, 'apply_theme.ts'), 'utf8').replace(/\/\/.*$/gm, '')
    expect(source).not.toMatch(/localStorage|sessionStorage|indexedDB|document\.cookie/)
  })
})

// --- Main, end to end ---
const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'

class FakeWebSocket {
  static readonly OPEN = 1
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: unknown }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  constructor(readonly url: URL) {}
  send() {}
  close() {
    this.readyState = 3
  }
}

const settingsWith = (ui_theme: ThemeMode, subtitle_theme: ThemeMode) => ({
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'one_way',
  conversation_languages: [],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1,
  subtitle_theme,
  ui_theme,
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
})

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

function stubEngine(settings: unknown) {
  vi.stubGlobal('fetch', (url: URL) => {
    switch (url.pathname) {
      case '/settings':
        return Promise.resolve(json(settings))
      case '/clock/probe':
        return Promise.resolve(json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() }))
      case '/subtitles/transcript':
        return Promise.resolve(json({ session_id: null, last_seq: 0, truncated: false, messages: [] }))
      case '/audio/devices':
      case '/packs':
        return Promise.resolve(json([]))
      case '/packs/languages':
        return Promise.resolve(json({ speech_languages: [], reachable: [] }))
      default:
        return Promise.resolve(json({ code: 'ERR_NOT_FOUND', message: 'x', details: null }, 404))
    }
  })
}

let container: HTMLElement

beforeEach(() => {
  sessionStorage.clear()
  document.documentElement.removeAttribute('data-theme')
  document.body.innerHTML = '<div id="theme-root"></div>'
  container = document.getElementById('theme-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
  history.replaceState(null, '', `/#api=${encodeURIComponent(API)}&token=${TOKEN}`)
})

afterEach(() => {
  unmountApps()
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  history.replaceState(null, '', '/')
  document.documentElement.removeAttribute('data-theme')
})

const startApp = async () => {
  await act(async () => {
    start(container, window.location.hash, ALL_PAGES)
  })
}
const mode = () => document.documentElement.getAttribute('data-theme')

describe('Main applies ui_theme to <html>', () => {
  it('the engine says light: light, whatever the system says; nothing goes to localStorage', async () => {
    const system = fakeSystem(false)
    vi.stubGlobal('matchMedia', system.matchMedia)
    stubEngine(settingsWith('light', 'dark'))
    await startApp()
    await waitFor(() => expect(mode()).toBe('light'))
    expect(localStorage.length).toBe(0)
  })

  it('the engine says dark while the system is light: dark', async () => {
    vi.stubGlobal('matchMedia', fakeSystem(true).matchMedia)
    stubEngine(settingsWith('dark', 'light'))
    await startApp()
    await waitFor(() => expect(mode()).toBe('dark'))
  })

  it('"system": follows prefers-color-scheme, and flips at once when Windows flips (no reload)', async () => {
    const system = fakeSystem(true)
    vi.stubGlobal('matchMedia', system.matchMedia)
    stubEngine(settingsWith('system', 'dark'))
    await startApp()
    await waitFor(() => expect(mode()).toBe('light'))
    act(() => system.flip(false))
    expect(mode()).toBe('dark')
    act(() => system.flip(true))
    expect(mode()).toBe('light')
  })

  it('before the settings arrive the mode is already set from the system (the first paint is the right one)', async () => {
    vi.stubGlobal('matchMedia', fakeSystem(true).matchMedia)
    vi.stubGlobal('fetch', () => new Promise<Response>(() => undefined)) // the engine never answers
    await startApp()
    expect(mode()).toBe('light')
  })
})
