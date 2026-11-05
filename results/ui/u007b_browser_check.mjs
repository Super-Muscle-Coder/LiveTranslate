// U-007b: looks at ui/dist in a real Chromium (Playwright) against results/ui/u007b_fake_engine.mjs (NOT the product engine).
// Run: node results/ui/u007b_fake_engine.mjs 8792 &   then   node results/ui/u007b_browser_check.mjs 8792
// Writes results/ui/u007b_*.png and prints what it observed as JSON lines. The fake engine is stopped by its PID only.
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
const require = createRequire(import.meta.url)
const { chromium } = require('playwright')
const PORT = Number(process.argv[2] ?? 8792)
const API = `http://127.0.0.1:${PORT}`
const URL_ = `${API}/#api=${encodeURIComponent(API)}&token=u007bFakeToken_0123456789abcdef`
const OUT = resolve(import.meta.dirname)
const log = (name, value) => console.log(JSON.stringify({ name, ...value }))
const fake = (path) => fetch(`${API}/__fake/${path}`).then((r) => r.json())
const emit = (items) => fake(`emit?items=${encodeURIComponent(JSON.stringify(items))}`)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await chromium.launch()
async function open(locale) {
  const ctx = await browser.newContext({ locale, viewport: { width: 1100, height: 900 }, deviceScaleFactor: 1, permissions: ['clipboard-read', 'clipboard-write'] })
  const page = await ctx.newPage()
  const errors = []
  const lanePosts = []
  page.on('console', (m) => m.type() === 'error' && !/favicon|404/.test(m.text()) && errors.push(m.text()))
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('request', (r) => r.url().endsWith('/session/lane') && lanePosts.push(r.postData()))
  await page.goto(URL_)
  await page.getByRole('button', { name: /^(Bắt đầu|Start)$/ }).waitFor()
  return { ctx, page, errors, lanePosts }
}
const pressedOf = (page) => page.getByRole('group', { name: /^(Ngôn ngữ đang nghe|Language being heard)$/ }).getByRole('button').evaluateAll((els) => els.map((e) => ({ name: e.getAttribute('aria-label'), pressed: e.getAttribute('aria-pressed'), disabled: e.disabled, waiting: e.getAttribute('data-waiting') })))
const lines = (page) => page.evaluate(() => [...document.querySelectorAll('section[aria-labelledby="subtitles-heading"] p[lang]')].map((e) => `${e.getAttribute('lang')}:${(e.textContent ?? '').trim()}`))

// 1. conversation: start, the second language still loads (locked, turning marker), then it is ready
await fake('lane_delay?ms=2500')
let { ctx, page, errors, lanePosts } = await open('vi-VN')
await page.getByRole('radio', { name: 'Hội thoại' }).click()
await page.getByRole('button', { name: 'Bắt đầu' }).click()
await page.getByRole('group', { name: 'Ngôn ngữ đang nghe' }).waitFor()
await page.screenshot({ path: `${OUT}/u007b_01_conversation_locked_vi.png` })
log('1 locked while loading', { buttons: await pressedOf(page), status: await page.getByText(/Đang nghe|Không nghe/).first().textContent(), bodyHasLane: /làn|lane/i.test(await page.evaluate(() => document.body.innerText)) })
// keys while locked do nothing
await page.keyboard.press('2')
await page.keyboard.press(' ')
await sleep(300)
log('1b keys while locked', { lanePosts: lanePosts.length })
await page.getByRole('button', { name: 'Nghe Tiếng Anh' }).waitFor({ state: 'visible' })
await page.waitForFunction(() => !document.querySelector('[aria-label="Nghe Tiếng Anh"]').disabled, null, { timeout: 8000 })
log('1c ready', { buttons: await pressedOf(page) })

// 2. the shared timeline: frames arrive in the order of the engine, a late final of the first language comes after the first words of the second
await emit([
  { kind: 'source_partial', segment_id: 1, lane_id: 1, language: 'vi', text: 'xin chà', stable_prefix_chars: 3, stream_ms: 1000 },
  { kind: 'source_partial', segment_id: 2, lane_id: 2, language: 'en', text: 'how ar', stable_prefix_chars: 3, stream_ms: 3000 },
  { kind: 'source_final', segment_id: 1, lane_id: 1, language: 'vi', text: 'Xin chào, tôi là An.', stream_ms: 3500 },
  { kind: 'source_final', segment_id: 2, lane_id: 2, language: 'en', text: 'How are you today?', stream_ms: 4200 },
  { kind: 'translation', segment_id: 1, lane_id: 1, language: 'en', text: 'Hello, I am An.', stream_ms: 3600 },
  { kind: 'translation', segment_id: 2, lane_id: 2, language: 'vi', text: 'Hôm nay bạn khỏe không?', stream_ms: 4300 },
  { kind: 'source_final', segment_id: 3, lane_id: 1, language: 'vi', text: 'Tôi khỏe, cảm ơn.', stream_ms: 7000 },
])
await page.getByText('Tôi khỏe, cảm ơn.').first().waitFor()
await page.screenshot({ path: `${OUT}/u007b_02_timeline_read_vi.png` })
log('2 timeline (read in Vietnamese, the interface language)', { lines: await lines(page), readGroup: await page.getByRole('radiogroup', { name: 'Đọc phụ đề bằng' }).locator('[role=radio]').evaluateAll((els) => els.map((e) => [e.textContent, e.getAttribute('aria-checked')])) })

// 3. Space goes round, a number picks, the same number pauses
await page.keyboard.press(' ')
await page.waitForFunction(() => document.querySelector('[aria-label="Nghe Tiếng Anh"]').getAttribute('aria-pressed') === 'true')
await page.screenshot({ path: `${OUT}/u007b_03_space_english_heard_vi.png` })
log('3a Space', { buttons: await pressedOf(page), posts: lanePosts.map((p) => JSON.parse(p)) })
await page.keyboard.press('2') // the one heard: pause
await page.waitForFunction(() => document.querySelector('[aria-label="Nghe Tiếng Anh"]').getAttribute('aria-pressed') === 'false')
log('3b number of the one heard', { buttons: await pressedOf(page), status: await page.getByText('Không nghe').count() })
await page.keyboard.press('1')
await page.waitForFunction(() => document.querySelector('[aria-label="Nghe Tiếng Việt"]').getAttribute('aria-pressed') === 'true')
log('3c number 1', { buttons: await pressedOf(page), posts: lanePosts.map((p) => JSON.parse(p)) })

// 4. read in English, then copy everything
await page.getByRole('radio', { name: 'Tiếng Anh' }).last().click()
await page.waitForFunction(() => [...document.querySelectorAll('section[aria-labelledby="subtitles-heading"] p[lang=en]')].some((e) => /Hello, I am An/.test(e.textContent ?? '')))
await page.screenshot({ path: `${OUT}/u007b_04_read_english_vi.png` })
log('4a read in English', { lines: await lines(page) })
await page.getByRole('button', { name: 'Sao chép toàn bộ' }).click()
await sleep(300)
log('4b copy', { clipboard: await page.evaluate(() => navigator.clipboard.readText()) })

// 5. the connection drops in the middle of the conversation: the page reconnects and the buttons are rebuilt from GET /session/current
await fake('drop')
await sleep(3500)
log('5 after a dropped connection', { buttons: await pressedOf(page), lines: (await lines(page)).length, errors })
await page.screenshot({ path: `${OUT}/u007b_05_after_drop_vi.png` })

// 6. a refusal of the engine (409) is told in one sentence
await fake('lane_status?code=409')
await page.getByRole('button', { name: 'Nghe Tiếng Anh' }).click()
await sleep(300)
log('6 409', { text: await page.getByText('Ngôn ngữ này chưa sẵn sàng').count(), buttons: await pressedOf(page) })
await fake('lane_status?code=')
await page.getByRole('button', { name: 'Dừng' }).click()
await page.getByRole('button', { name: 'Bắt đầu' }).waitFor()
await ctx.close()

// 7. the same in English (interface language saved as English through Settings), and Settings > Advanced
;({ ctx, page, errors, lanePosts } = await open('vi-VN'))
await page.getByRole('button', { name: 'Cài đặt' }).click()
await page.getByRole('radio', { name: 'English' }).click()
await page.getByRole('button', { name: 'Open session' }).waitFor()
await page.getByText('Advanced').click()
await page.getByRole('button', { name: 'Add a pack' }).waitFor()
await page.screenshot({ path: `${OUT}/u007b_06_settings_advanced_en.png`, fullPage: true })
log('7a Settings > Advanced (English)', { texts: await page.evaluate(() => [...document.querySelectorAll('details *')].filter((e) => e.children.length === 0).map((e) => (e.textContent ?? '').trim()).filter(Boolean)), errors })
await page.getByRole('button', { name: 'Open session' }).click()
await page.getByRole('radio', { name: 'Conversation' }).click()
await page.getByRole('button', { name: 'Start' }).click()
await page.getByRole('group', { name: 'Language being heard' }).waitFor()
await page.screenshot({ path: `${OUT}/u007b_07_conversation_locked_en.png` })
log('7b English conversation, locked', { buttons: await pressedOf(page) })
await page.waitForFunction(() => !document.querySelector('[aria-label="Listen to English"]').disabled, null, { timeout: 8000 })
await emit([
  { kind: 'source_final', segment_id: 1, lane_id: 1, language: 'vi', text: 'Xin chào, tôi là An.', stream_ms: 1000 },
  { kind: 'translation', segment_id: 1, lane_id: 1, language: 'en', text: 'Hello, I am An.', stream_ms: 1100 },
  { kind: 'source_final', segment_id: 2, lane_id: 2, language: 'en', text: 'How are you today?', stream_ms: 4200 },
  { kind: 'source_partial', segment_id: 3, lane_id: 1, language: 'vi', text: 'Tôi khỏe, cảm', stable_prefix_chars: 8, stream_ms: 6000 },
])
await page.getByText('How are you today?').first().waitFor()
await page.keyboard.press(' ')
await page.waitForFunction(() => document.querySelector('[aria-label="Listen to English"]').getAttribute('aria-pressed') === 'true')
await page.screenshot({ path: `${OUT}/u007b_08_conversation_running_en.png` })
log('7c English conversation, running (a sentence waits for its translation)', { lines: await lines(page), pending: await page.locator('[data-pending=true]').count(), buttons: await pressedOf(page), errors })
await page.getByRole('button', { name: 'Stop' }).click()
await ctx.close()
await browser.close()
