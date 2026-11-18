// U-007a through Main, in jsdom: real Adapters, Services and pages; a fake engine (with the shapes of contract 2.0.0) behind stubbed
// fetch / WebSocket. The interface language, and the two modes of the "Mở phiên" page up to the request that starts the session.
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { startTracked as start, unmountApps } from './app_roots'
import { chooseOption, selectedValue } from './select_support'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'
const HASH = `#api=${encodeURIComponent(API)}&token=${TOKEN}`

const profile = {
  tier: 'minimum',
  tier_source: 'calibration',
  tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
  measurements: { asr_rtf: 0.6, finalize_ms: 1331, translate_ms: 400 },
  advice: [],
  calibrated_wall_ms: 1_700_000_000_000,
  pack_fingerprint: 'x',
}
const SESSION_ID = 's20261104T090000-a1b2'
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

type Call = { method: string; path: string; body: unknown }
let calls: Call[]
let settings: Record<string, unknown>
let languages: { speech_languages: string[]; reachable: Array<{ source_lang: string; target_lang: string }> }
let settingsUnreachable: boolean

const BOTH_WAYS = { speech_languages: ['vi', 'en'], reachable: [{ source_lang: 'vi', target_lang: 'en' }, { source_lang: 'en', target_lang: 'vi' }] }
// fr is heard and can be translated to English, but nothing comes back: no pair with fr works both ways
const WITH_FRENCH = {
  speech_languages: ['vi', 'en', 'fr'],
  reachable: [...BOTH_WAYS.reachable, { source_lang: 'fr', target_lang: 'en' }],
}

const baseSettings = () => ({
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'one_way',
  conversation_languages: [],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1,
  subtitle_theme: 'system',
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
})

function stubFetch() {
  vi.stubGlobal('fetch', (url: URL, init: RequestInit) => {
    const method = init.method ?? 'GET'
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : null
    calls.push({ method, path: url.pathname, body })
    switch (`${method} ${url.pathname}`) {
      case 'POST /clock/probe':
        return Promise.resolve(json({ client_wall_ms: Date.now(), engine_wall_ms: Date.now() - 20 }))
      case 'GET /machine/profile':
      case 'POST /machine/assess':
        return Promise.resolve(json(profile))
      case 'GET /settings':
        return settingsUnreachable ? Promise.reject(new TypeError('refused')) : Promise.resolve(json(settings))
      case 'PUT /settings':
        settings = body as Record<string, unknown>
        return Promise.resolve(json(settings))
      case 'GET /audio/devices':
        return Promise.resolve(json([]))
      case 'GET /packs/languages':
        return Promise.resolve(json(languages))
      case 'POST /session/start': {
        const request = body as { lanes: Array<{ source_lang: string; target_langs: string[] }> }
        return Promise.resolve(
          json({
            session_id: SESSION_ID,
            lanes: request.lanes.map((l, i) => ({ lane_id: i + 1, source_lang: l.source_lang, target_langs: l.target_langs, pivot_used: false, ready: i === 0 })),
            active_lane_id: 1,
            partials_enabled: true,
            tier: 'minimum',
            log_path: 'logs/x.jsonl',
            log_text: false,
          }),
        )
      }
      case 'GET /subtitles/transcript':
        return Promise.resolve(json({ session_id: null, last_seq: 0, truncated: false, messages: [] }))
      default:
        return Promise.resolve(json({ active: false, current: null }))
    }
  })
}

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

let container: HTMLElement
const setBrowserLanguage = (value: string | undefined) => Object.defineProperty(window.navigator, 'language', { value, configurable: true })

async function boot(heading: string) {
  stubFetch()
  await act(async () => {
    start(container, HASH)
  })
  await screen.findByRole('heading', { name: heading })
  await act(async () => undefined)
}
const menuButton = (name: string) => within(screen.getByRole('navigation')).getByRole('button', { name })
const click = async (name: string) => {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name }))
  })
}
// the languages list of a conversation is shut at first: open it so its boxes can be read
const openLanguages = async () => {
  const toggle = await screen.findByRole('button', { name: /Ngôn ngữ tham gia/ })
  if (toggle.getAttribute('aria-expanded') === 'false') {
    await act(async () => {
      fireEvent.click(toggle)
    })
  }
}
const callsTo = (method: string, path: string) => calls.filter((c) => c.method === method && c.path === path)

beforeEach(() => {
  calls = []
  settings = baseSettings()
  languages = BOTH_WAYS
  settingsUnreachable = false
  sessionStorage.clear()
  localStorage.clear()
  document.body.innerHTML = '<div id="boot-root"></div>'
  container = document.getElementById('boot-root') as HTMLElement
  vi.stubGlobal('WebSocket', FakeWebSocket)
  for (const m of ['log', 'info', 'warn', 'error', 'debug'] as const) vi.spyOn(console, m).mockImplementation(() => undefined)
})

afterEach(() => {
  unmountApps()
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  setBrowserLanguage('vi-VN') // what the setup file of the tests says (src/tests/setup_language.ts)
})

describe('the interface language (Q2)', () => {
  it('the saved language wins over the browser: saved "en" under a Vietnamese browser shows English', async () => {
    settings = { ...baseSettings(), ui_language: 'en' }
    await boot('Open session')
    expect(menuButton('Settings')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Start' })).toBeTruthy()
  })

  it.each([
    ['vi-VN', 'Mở phiên'],
    ['vi', 'Mở phiên'],
    ['en-US', 'Open session'],
    ['ru', 'Open session'],
  ])('the engine cannot be read: the language of the browser (%s) decides', async (browser, heading) => {
    setBrowserLanguage(browser)
    settingsUnreachable = true
    await boot(heading)
  })

  it('a saved code the application does not have ("ru") leaves the browser language in place', async () => {
    setBrowserLanguage('en-US')
    settings = { ...baseSettings(), ui_language: 'ru' }
    await boot('Open session')
  })

  it('Settings -> English: one PUT with ui_language "en" and the other fields as they were, the page changes at once, nothing in localStorage', async () => {
    await boot('Mở phiên')
    const setItem = vi.spyOn(Storage.prototype, 'setItem')
    await act(async () => {
      fireEvent.click(menuButton('Cài đặt'))
    })
    await screen.findByRole('radiogroup', { name: 'Ngôn ngữ / Language' })
    await act(async () => {
      fireEvent.click(screen.getByRole('radio', { name: 'English' }))
    })
    await screen.findByRole('radiogroup', { name: 'Subtitle panel color' })
    const puts = callsTo('PUT', '/settings')
    expect(puts).toHaveLength(1)
    expect(puts[0]?.body).toEqual({ ...baseSettings(), ui_language: 'en' })
    // the menu is in English now, with no reload and no new connection
    expect(menuButton('Settings')).toBeTruthy()
    expect(menuButton('Open session')).toBeTruthy()
    expect(setItem).not.toHaveBeenCalled()
    expect(localStorage.length).toBe(0)
    // and back
    await act(async () => {
      fireEvent.click(screen.getByRole('radio', { name: 'Tiếng Việt' }))
    })
    await screen.findByRole('radiogroup', { name: 'Màu khung phụ đề' })
    expect(callsTo('PUT', '/settings')).toHaveLength(2)
    expect(settings.ui_language).toBe('vi')
  })

  it('English is complete: no Vietnamese letter is left on the two pages the menu offers', async () => {
    settings = { ...baseSettings(), ui_language: 'en' }
    await boot('Open session')
    const vietnamese = /[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i
    const visible = () => [...container.querySelectorAll('*')].flatMap((e) => [e.getAttribute('aria-label') ?? '', e.getAttribute('title') ?? '', ...[...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent ?? '')])
    // the name of the other interface language is written in that language ("Tiếng Việt") and is the one allowed exception
    expect(visible().filter((t) => vietnamese.test(t))).toEqual([])
    await act(async () => {
      fireEvent.click(menuButton('Settings'))
    })
    await screen.findByRole('radiogroup', { name: 'Subtitle panel color' })
    expect(visible().filter((t) => vietnamese.test(t) && t !== 'Tiếng Việt' && t !== 'Ngôn ngữ / Language' && !/^Xin chào/.test(t))).toEqual([])
  })
})

describe('the "Mở phiên" page: two modes (Q1)', () => {
  const pickMode = async (name: string) => {
    await act(async () => {
      fireEvent.click(screen.getByRole('radio', { name }))
    })
  }

  it('one way: the language heard and the language to show; the request has ONE lane with ONE target and no "direction"', async () => {
    await boot('Mở phiên')
    await screen.findByLabelText('Ngôn ngữ nghe')
    expect(selectedValue('Ngôn ngữ nghe')).toBe('vi')
    expect(selectedValue('Dịch sang')).toBe('en')
    await click('Bắt đầu')
    await waitFor(() => expect(callsTo('POST', '/session/start')).toHaveLength(1))
    const body = callsTo('POST', '/session/start')[0]?.body as Record<string, unknown>
    expect(Object.keys(body).sort()).toEqual(['lanes', 'log_text', 'source'])
    expect(body.lanes).toEqual([{ source_lang: 'vi', target_langs: ['en'] }])
    // the choice is remembered with the mode
    expect(settings).toMatchObject({ session_mode: 'one_way', direction: { source_lang: 'vi', target_lang: 'en' } })
  })

  it('subtitles only: the target is the language itself', async () => {
    await boot('Mở phiên')
    await screen.findByLabelText('Dịch sang')
    chooseOption('Dịch sang', 'vi')
    await click('Bắt đầu')
    await waitFor(() => expect(callsTo('POST', '/session/start')).toHaveLength(1))
    expect((callsTo('POST', '/session/start')[0]?.body as { lanes: unknown }).lanes).toEqual([{ source_lang: 'vi', target_langs: ['vi'] }])
  })

  it('conversation: the person only chooses languages (no word "làn"/"lane"); two lanes, each hears one language and shows the other', async () => {
    await boot('Mở phiên')
    await screen.findByLabelText('Ngôn ngữ nghe')
    await pickMode('Hội thoại')
    expect(screen.queryByLabelText('Ngôn ngữ nghe')).toBeNull()
    await openLanguages()
    const boxes = screen.getAllByRole('checkbox') as HTMLInputElement[]
    expect(boxes.map((b) => [String(b.checked)])).toEqual([['true'], ['true']])
    expect(document.body.textContent ?? '').not.toMatch(/làn|lane/i)
    await click('Bắt đầu')
    await waitFor(() => expect(callsTo('POST', '/session/start')).toHaveLength(1))
    expect((callsTo('POST', '/session/start')[0]?.body as { lanes: unknown }).lanes).toEqual([
      { source_lang: 'vi', target_langs: ['en'] },
      { source_lang: 'en', target_langs: ['vi'] },
    ])
    expect(settings).toMatchObject({ session_mode: 'conversation', conversation_languages: ['vi', 'en'] })
  })

  it('conversation with a language that does not translate both ways: it is locked with a reason, Start is off until the set is a pair that works', async () => {
    languages = WITH_FRENCH
    settings = { ...baseSettings(), session_mode: 'conversation', conversation_languages: ['vi', 'en'] }
    await boot('Mở phiên')
    await openLanguages()
    const french = () => screen.getByRole('checkbox', { name: 'Tiếng Pháp' }) as HTMLInputElement
    // vi + en selected: the set has room (3 from contract 2.3.0), but fr -> vi does not translate: French is locked WITH the reason
    expect(french().disabled).toBe(true)
    expect(screen.getByText('Chưa có gói dịch giữa các ngôn ngữ này')).toBeTruthy()
    // take Vietnamese away: now "en" alone, and French (fr -> en only) is locked WITH the reason
    await act(async () => {
      fireEvent.click(screen.getByRole('checkbox', { name: 'Tiếng Việt' }))
    })
    expect(french().disabled).toBe(true)
    expect(screen.getByText('Chưa có gói dịch giữa các ngôn ngữ này')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement).disabled).toBe(true)
    // put Vietnamese back: a pair that works, Start on
    await act(async () => {
      fireEvent.click(screen.getByRole('checkbox', { name: 'Tiếng Việt' }))
    })
    expect((screen.getByRole('button', { name: 'Bắt đầu' }) as HTMLButtonElement).disabled).toBe(false)
    expect(callsTo('POST', '/session/start')).toHaveLength(0)
  })

  it('a running conversation shows without breaking, with the language being heard named in the announcement', async () => {
    await boot('Mở phiên')
    await screen.findByLabelText('Ngôn ngữ nghe')
    await pickMode('Hội thoại')
    await click('Bắt đầu')
    await screen.findByRole('button', { name: 'Dừng' })
    // U-014: the settings of a running session are collapsed; the arrow opens them (read-only)
    await click('Xem cấu hình phiên')
    // the mode and the languages cannot be changed while it runs
    expect((screen.getByRole('radio', { name: 'Một chiều' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('button', { name: /Ngôn ngữ tham gia/ }) as HTMLButtonElement).disabled).toBe(true)
    await waitFor(() => expect(document.body.textContent ?? '').toContain('Đang nghe: Tiếng Việt.'))
  })
})
