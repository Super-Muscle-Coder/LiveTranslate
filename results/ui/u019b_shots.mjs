// U-019 B: screenshots of ui/dist in a real Edge (headless, driven over the DevTools protocol; no packages) against u019b_fake_engine.mjs
// (NOT the product engine). Both modes (ui_theme through PUT /settings), every tab of the menu, two window sizes, plus the subtitle frame
// with long punctuated sentences. The pictures stay on this machine (results/ui/u019b_shots is in .gitignore's png rule? checked by the report).
// Run: node results/ui/u019b_fake_engine.mjs 8794 &   then   node results/ui/u019b_shots.mjs 8794 [out_dir]
import { spawn } from 'node:child_process'
import { mkdirSync, writeFileSync, mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const PORT = Number(process.argv[2] ?? 8794)
const OUT = resolve(process.argv[3] ?? join(import.meta.dirname, 'u019b_shots'))
const API = `http://127.0.0.1:${PORT}`
const TOKEN = 'u019bFakeToken_0123456789abcdef'
const URL_ = `${API}/#api=${encodeURIComponent(API)}&token=${TOKEN}`
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const SIZES = [
  { w: 1366, h: 768 },
  { w: 480, h: 900 },
]
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
mkdirSync(OUT, { recursive: true })

const fake = (p) => fetch(`${API}/__fake/${p}`).then((r) => r.json())
const emit = (items) => fake(`emit?items=${encodeURIComponent(JSON.stringify(items))}`)
async function putSettings(patch) {
  const h = { 'X-LT-Token': TOKEN }
  const cur = await (await fetch(`${API}/settings`, { headers: h })).json()
  await fetch(`${API}/settings`, { method: 'PUT', headers: { ...h, 'content-type': 'application/json' }, body: JSON.stringify({ ...cur, ...patch }) })
}

const profile = mkdtempSync(join(tmpdir(), 'u019b-edge-'))
const edge = spawn(EDGE, ['--headless=new', '--remote-debugging-port=9334', `--user-data-dir=${profile}`, '--no-first-run', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' })
let targets
for (let i = 0; i < 40; i++) {
  try {
    targets = await (await fetch('http://127.0.0.1:9334/json')).json()
    if (targets.some((t) => t.type === 'page')) break
  } catch {}
  await sleep(250)
}
const ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl)
await new Promise((r) => (ws.onopen = r))
let id = 0
const pending = new Map()
ws.onmessage = (m) => {
  const msg = JSON.parse(m.data)
  if (msg.id && pending.has(msg.id)) {
    pending.get(msg.id)(msg)
    pending.delete(msg.id)
  }
}
const send = (method, params = {}) =>
  new Promise((resolveFn) => {
    const n = ++id
    pending.set(n, resolveFn)
    ws.send(JSON.stringify({ id: n, method, params }))
  })
const evalJs = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.result?.value
const shot = async (name) => {
  const r = await send('Page.captureScreenshot', { format: 'png' })
  writeFileSync(join(OUT, `${name}.png`), Buffer.from(r.result.data, 'base64'))
  console.log('wrote', name)
}
const clickText = (text) =>
  evalJs(`(() => { const el = [...document.querySelectorAll('nav button, nav a, [role=tab], button')].find((e) => (e.getAttribute('aria-label') || e.textContent || '').trim() === ${JSON.stringify(text)}); if (!el) return false; el.click(); return true })()`)

await send('Page.enable')
const modes = ['light', 'dark']
const SENTENCES = [
  { kind: 'source_final', segment_id: 1, language: 'vi', text: 'Xin chào các bạn, hôm nay chúng ta sẽ nói về cách một ứng dụng dịch trực tiếp hoạt động, từ micro đến phụ đề, hoàn toàn trên máy của bạn.', stream_ms: 1000 },
  { kind: 'translation', segment_id: 1, language: 'en', text: 'Hello everyone, today we will talk about how a live translation app works, from the microphone to the subtitles, entirely on your own machine.', stream_ms: 1100 },
  { kind: 'source_final', segment_id: 2, language: 'vi', text: 'Không có gì rời khỏi máy; âm thanh và chữ chỉ nằm ở đây, đúng không?', stream_ms: 6000 },
  { kind: 'translation', segment_id: 2, language: 'en', text: 'Nothing leaves the machine; the audio and the text stay right here, correct?', stream_ms: 6100 },
]

const report = []
for (const mode of modes) {
  await putSettings({ ui_theme: mode })
  for (const size of SIZES) {
    await send('Emulation.setDeviceMetricsOverride', { width: size.w, height: size.h, deviceScaleFactor: 1, mobile: false })
    await send('Page.navigate', { url: URL_ })
    await sleep(1800)
    const tabs = await evalJs(`[...document.querySelectorAll('nav button, nav a, [role=tab]')].map((e) => (e.getAttribute('aria-label') || e.textContent || '').trim()).filter(Boolean)`)
    report.push({ mode, size: `${size.w}x${size.h}`, dataTheme: await evalJs(`document.documentElement.getAttribute('data-theme')`), tabs })
    let i = 0
    for (const tab of tabs) {
      i += 1
      if (await clickText(tab)) await sleep(500)
      await shot(`${mode}_${size.w}x${size.h}_tab${i}`)
    }
    // the subtitle frame: start a session on the first tab, then long punctuated sentences
    if (tabs.length > 0) await clickText(tabs[0])
    await sleep(400)
    const started = await evalJs(`(() => { const b = [...document.querySelectorAll('button')].find((e) => /^(Bắt đầu|Start)$/.test((e.textContent || '').trim())); if (!b) return false; b.click(); return true })()`)
    if (started) {
      await sleep(1500)
      await emit(SENTENCES)
      await sleep(1200)
      await shot(`${mode}_${size.w}x${size.h}_subtitles_long`)
      await evalJs(`(() => { const b = [...document.querySelectorAll('button')].find((e) => /^(Dừng|Stop)/.test((e.textContent || '').trim())); if (b) b.click(); return !!b })()`)
      await sleep(600)
    } else report.push({ note: `no Start button in ${mode} ${size.w}x${size.h}` })
  }
}
writeFileSync(join(OUT, 'observed.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report))
ws.close()
edge.kill()
