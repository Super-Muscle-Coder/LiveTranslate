// U-007a: looks at ui/dist in a real Chromium (Playwright) against results/ui/u007a_fake_engine.mjs (NOT the product engine).
// Run: node results/ui/u007a_fake_engine.mjs 8791 &   then   node results/ui/u007a_browser_check.mjs 8791
// Writes results/ui/u007a_*.png and prints what it observed as JSON lines. The fake engine is stopped by its PID only.
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
const require = createRequire(import.meta.url)
const { chromium } = require('playwright')
const PORT = Number(process.argv[2] ?? 8791)
const API = `http://127.0.0.1:${PORT}`
const URL_ = `${API}/#api=${encodeURIComponent(API)}&token=u007aFakeToken_0123456789abcdef`
const OUT = resolve(import.meta.dirname)
const log = (name, value) => console.log(JSON.stringify({ name, ...value }))
const fake = (path) => fetch(`${API}/__fake/${path}`).then((r) => r.json())

const browser = await chromium.launch()
async function open(locale, { shot } = {}) {
  const ctx = await browser.newContext({ locale, viewport: { width: 1100, height: 760 }, deviceScaleFactor: 1 })
  const page = await ctx.newPage()
  const errors = []
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  page.on('pageerror', (e) => errors.push(String(e)))
  await page.goto(URL_)
  await page.getByRole('button', { name: /^(Bắt đầu|Start)$/ }).waitFor()
  return { ctx, page, errors }
}
const texts = (page) => page.evaluate(() => [...document.querySelectorAll('main *, nav *')].filter((e) => e.children.length === 0).map((e) => (e.textContent ?? '').trim()).filter(Boolean))
const lsKeys = (page) => page.evaluate(() => Object.keys(localStorage))

// 1. a Vietnamese browser, nothing saved by the user: Vietnamese page, one way
await fake('languages?mode=both')
let { ctx, page, errors } = await open('vi-VN')
await page.screenshot({ path: `${OUT}/u007a_01_oneway_vi.png` })
log('1 one way, vi browser', { heading: await page.getByRole('heading', { level: 1 }).textContent(), texts: await texts(page), localStorage: await lsKeys(page), errors })

// 2. conversation mode
await page.getByRole('radio', { name: 'Hội thoại' }).click()
await page.screenshot({ path: `${OUT}/u007a_02_conversation_vi.png` })
log('2 conversation', { switches: await page.getByRole('switch').evaluateAll((els) => els.map((e) => [e.getAttribute('aria-label') ?? e.textContent, e.getAttribute('aria-checked'), e.disabled])), bodyHasLane: /làn|lane/i.test(await page.evaluate(() => document.body.innerText)) })

// 3. start the conversation: two lanes in the request
const requests = []
page.on('request', (r) => r.url().endsWith('/session/start') && requests.push(r.postData()))
await page.getByRole('button', { name: 'Bắt đầu' }).click()
await page.getByRole('button', { name: 'Dừng' }).waitFor()
await page.screenshot({ path: `${OUT}/u007a_03_conversation_running_vi.png` })
log('3 conversation started', { request: JSON.parse(requests[0] ?? 'null'), modeDisabled: await page.getByRole('radio', { name: 'Một chiều' }).isDisabled() })
await page.getByRole('button', { name: 'Dừng' }).click()
await page.getByRole('button', { name: 'Bắt đầu' }).waitFor()
await ctx.close()

// 4. a language that does not translate both ways: locked with its reason
await fake('languages?mode=french')
;({ ctx, page } = await open('vi-VN'))
await page.getByRole('radio', { name: 'Hội thoại' }).click()
await page.getByRole('switch', { name: 'Tiếng Việt' }).click() // vi off: en alone
await page.screenshot({ path: `${OUT}/u007a_04_conversation_locked_vi.png` })
log('4 locked', { french: await page.getByRole('switch', { name: 'Tiếng Pháp' }).isDisabled(), reasonShown: await page.getByText('Chưa có gói dịch giữa các ngôn ngữ này').count(), startDisabled: await page.getByRole('button', { name: 'Bắt đầu' }).isDisabled() })
await ctx.close()
await fake('languages?mode=both')

// 5. an English browser, nothing ever saved. The engine's default ui_language is "vi" (engine/workflows/manage_settings/configs.toml), so "never
//    saved" and "saved vi" cannot be told apart in GET /settings: the page is Vietnamese. This is the gap written in the report.
;({ ctx, page, errors } = await open('en-US'))
await page.screenshot({ path: `${OUT}/u007a_05_gap_english_browser_default_vi.png` })
log('5 english browser, engine default vi (the gap)', { heading: await page.getByRole('heading', { level: 1 }).textContent(), errors })

// 6. Settings -> English: at once, no reload, saved by the engine, nothing in localStorage
await page.getByRole('button', { name: 'Cài đặt' }).click()
await page.getByRole('radiogroup', { name: 'Ngôn ngữ / Language' }).waitFor()
const urlBefore = page.url()
await page.getByRole('radio', { name: 'English' }).click()
await page.getByRole('radiogroup', { name: 'Subtitle panel color' }).waitFor()
await page.screenshot({ path: `${OUT}/u007a_06_settings_en.png` })
log('6 Settings -> English', { sameDocument: page.url() === urlBefore, menu: await page.getByRole('navigation').getByRole('button').allTextContents(), localStorage: await lsKeys(page), saved: (await (await fetch(`${API}/settings`, { headers: { 'X-LT-Token': 'u007aFakeToken_0123456789abcdef' } })).json()).ui_language })
await ctx.close()

// 7. a new English browser: the saved English is used; one way and conversation in English
;({ ctx, page, errors } = await open('en-US'))
await page.screenshot({ path: `${OUT}/u007a_07_oneway_en.png` })
log('7 english, saved en', { heading: await page.getByRole('heading', { level: 1 }).textContent(), texts: await texts(page), errors })
await page.getByRole('radio', { name: 'Conversation' }).click()
await page.screenshot({ path: `${OUT}/u007a_08_conversation_en.png` })
log('8 conversation in English', { switches: await page.getByRole('switch').evaluateAll((els) => els.map((e) => [e.getAttribute('aria-label') ?? e.textContent, e.getAttribute('aria-checked')])), texts: await texts(page) })
await fake('languages?mode=french')
await page.reload()
await page.getByRole('button', { name: /^(Bắt đầu|Start)$/ }).waitFor().catch(() => undefined)
await ctx.close()
await fake('languages?mode=both')

// 8. back to Vietnamese from Settings
;({ ctx, page } = await open('en-US'))
await page.getByRole('button', { name: 'Settings' }).click()
await page.getByRole('radio', { name: 'Tiếng Việt' }).click()
await page.getByRole('radiogroup', { name: 'Màu khung phụ đề' }).waitFor()
await page.screenshot({ path: `${OUT}/u007a_09_settings_vi.png` })
log('9 back to Vietnamese', { menu: await page.getByRole('navigation').getByRole('button').allTextContents() })
await ctx.close()
await browser.close()
