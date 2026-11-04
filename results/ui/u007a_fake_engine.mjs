// U-007a (copied from u006e_fake_engine.mjs, which stays as it was): a FAKE engine speaking contract 2.0.0: GET /packs/languages, lanes in
// session_started, lane_id in every display_item, settings with twelve fields. NOT the product engine; for looking at ui/dist in a real browser.
// (Original header:) U-006e: a FAKE engine for looking at ui/dist in a real browser (not the product engine; the real E-012 transcript endpoint does not
// exist yet when this was written). Node only, no packages. It answers the endpoints the page calls with contract-shaped bodies, keeps
// every frame of the latest session (partials included) the way the engine's stream history does, and serves GET /subtitles/transcript
// from the settled ones (session_transcript, contract 1.3.0).
//
// Run:   node results/ui/u006e_fake_engine.mjs [port]      (prints the URL with #api=...&token=...)
// Stop:  by its PID only (never by image name).
// Control (no token, 127.0.0.1 only, for the test driver):
//   GET /__fake/fill?n=3000      adds n settled sentences (source_final + translation) to the running session at once
//   GET /__fake/partials?hz=5    starts sending tentative text to the newest sentence at hz per second (hz=0 stops)
//   GET /__fake/assess_delay?ms=6000   makes POST /machine/assess take that long (the silent check that Start must wait for)
//   GET /__fake/assess_fail?code=ERR_PACK_MISSING   makes it fail (empty code = works again)
//   GET /__fake/state            what the fake engine holds
import { createServer } from 'node:http'
import { createHash } from 'node:crypto'
import { readFileSync, existsSync } from 'node:fs'
import { extname, join, normalize, resolve } from 'node:path'

const PORT = Number(process.argv[2] ?? 8765)
const TOKEN = 'u007aFakeToken_0123456789abcdef'
const DIST = resolve(import.meta.dirname, '../../ui/dist')
const API = `http://127.0.0.1:${PORT}`

let seq = 0
let sessionId = null
let started = null
let history = [] // every stream_message of the latest session and the ones after it (like the engine's history)
let segment = 0
let assessDelayMs = 0
let assessFail = ''
let profileReady = false
let partialTimer = null
let partialStep = 0
let languageMode = 'both'
const sockets = new Set()

const json = (res, body, status = 200) => {
  res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' })
  res.end(JSON.stringify(body))
}
const err = (res, code, status, details = null) => json(res, { code, message: 'fake', details }, status)

const stamp = () => new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)
const newSessionId = () => `s${stamp()}-${Math.floor(Math.random() * 65536).toString(16).padStart(4, '0')}`

const SENTENCES = [
  ['Xin chào các bạn, hôm nay chúng ta sẽ nói về dự án.', 'Hello everyone, today we will talk about the project.'],
  ['Phần đầu tiên là giới thiệu ngắn gọn.', 'The first part is a short introduction.'],
  ['Máy tính chỉ có bộ xử lý, không cần card đồ họa.', 'The computer has only a processor, no graphics card.'],
  ['Mọi thứ chạy ngay trên máy của bạn.', 'Everything runs right on your machine.'],
]
const sentenceOf = (i) => {
  const [vi, en] = SENTENCES[i % SENTENCES.length]
  return [`${i + 1}. ${vi}`, `${i + 1}. ${en}`]
}

function frame(channel, payload) {
  seq += 1
  const m = { seq, channel, engine_wall_ms: Date.now(), subtitle: channel === 'subtitle' ? payload : null, notice: channel === 'notice' ? payload : null }
  history.push(m)
  for (const s of sockets) s.send(JSON.stringify(m))
  return m
}
const item = (kind, seg, text, lang, stable) => ({
  session_id: sessionId,
  lane_id: 1,
  kind,
  segment_id: seg,
  language: lang,
  text,
  stable_prefix_chars: stable,
  stream_ms: Date.now() % 100000,
})
const notice = (code, level = 'info') => ({ session_id: sessionId, level, code, detail: null, stream_ms: null })

function addSentence() {
  const i = segment
  segment += 1
  const [vi, en] = sentenceOf(i)
  frame('subtitle', item('source_final', segment, vi, 'vi', null))
  frame('subtitle', item('translation', segment, en, 'en', null))
}

function profile() {
  return {
    tier: 'recommended',
    tier_source: 'calibration',
    tuning: { asr_threads: 1, mt_threads: 2, partials_enabled: true, partial_interval_min_ms: 300, partial_interval_max_ms: 1500 },
    measurements: { asr_rtf: 0.5, finalize_ms: 800, translate_ms: 300 },
    advice: [],
    calibrated_wall_ms: Date.now(),
    pack_fingerprint: 'fake',
  }
}

const PACKS = [
  { pack_id: 'asr-vi', version: '1.0.0', kind: 'asr', languages: ['vi'], directions: [], engine_type: 'sherpa_offline_transducer', min_tier: 'minimum', size_bytes: 1, integrity: 'ok', license_name: 'MIT', bundled: true },
  { pack_id: 'asr-en', version: '1.0.0', kind: 'asr', languages: ['en'], directions: [], engine_type: 'sherpa_streaming', min_tier: 'minimum', size_bytes: 1, integrity: 'ok', license_name: 'MIT', bundled: true },
  { pack_id: 'mt-envit5', version: '1.0.0', kind: 'mt', languages: ['en', 'vi'], directions: [{ source_lang: 'en', target_lang: 'vi' }, { source_lang: 'vi', target_lang: 'en' }], engine_type: 'ct2_seq2seq', min_tier: 'minimum', size_bytes: 1, integrity: 'ok', license_name: 'MIT', bundled: true },
]
let settings = {
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'one_way',
  conversation_languages: [],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1,
  subtitle_theme: 'light',
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
}

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json' }

function authorised(req, url) {
  return req.headers['x-lt-token'] === TOKEN || url.searchParams.get('token') === TOKEN
}

async function readBody(req) {
  const chunks = []
  for await (const c of req) chunks.push(c)
  const text = Buffer.concat(chunks).toString('utf8')
  return text === '' ? null : JSON.parse(text)
}

const server = createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', API)
  const path = url.pathname
  // ---- test driver (not part of any contract) ----
  if (path.startsWith('/__fake/')) {
    if (path === '/__fake/fill') {
      if (sessionId === null) return json(res, { ok: false, reason: 'no session' }, 409)
      const n = Number(url.searchParams.get('n') ?? 100)
      for (let i = 0; i < n; i += 1) addSentence()
      return json(res, { ok: true, segments: segment, seq })
    }
    if (path === '/__fake/partials') {
      const hz = Number(url.searchParams.get('hz') ?? 5)
      if (partialTimer !== null) clearInterval(partialTimer)
      partialTimer = null
      if (hz > 0 && sessionId !== null) {
        partialTimer = setInterval(() => {
          partialStep += 1
          const seg = segment + 1
          const text = `đang nói câu tiếp theo, chữ tạm số ${partialStep}`
          frame('subtitle', item('source_partial', seg, text, 'vi', Math.max(0, text.length - 12)))
          if (partialStep % 8 === 0) {
            segment += 1
            const [vi, en] = sentenceOf(segment - 1)
            frame('subtitle', item('source_final', segment, vi, 'vi', null))
            frame('subtitle', item('translation', segment, en, 'en', null))
          }
        }, 1000 / hz)
      }
      return json(res, { ok: true, hz })
    }
    if (path === '/__fake/languages') {
      languageMode = url.searchParams.get('mode') ?? 'both'
      return json(res, { ok: true, languageMode })
    }
    if (path === '/__fake/assess_delay') {
      assessDelayMs = Number(url.searchParams.get('ms') ?? 0)
      profileReady = false
      return json(res, { ok: true, assessDelayMs })
    }
    if (path === '/__fake/assess_fail') {
      assessFail = url.searchParams.get('code') ?? ''
      profileReady = false
      return json(res, { ok: true, assessFail })
    }
    if (path === '/__fake/stop_session') {
      if (partialTimer !== null) clearInterval(partialTimer)
      partialTimer = null
      if (sessionId !== null) frame('notice', notice('session_stopped'))
      started = null
      return json(res, { ok: true })
    }
    return json(res, { seq, sessionId, segment, history: history.length, sockets: sockets.size, started: started !== null })
  }
  // ---- the built page ----
  if (!path.startsWith('/ws/') && !['/session', '/clock', '/machine', '/settings', '/audio', '/packs', '/subtitles', '/diagnostics', '/glossary'].some((p) => path.startsWith(p))) {
    const file = normalize(join(DIST, path === '/' ? 'index.html' : path))
    if (!file.startsWith(DIST) || !existsSync(file)) {
      res.writeHead(404)
      return res.end('not found')
    }
    res.writeHead(200, { 'content-type': MIME[extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store' })
    return res.end(readFileSync(file))
  }
  // ---- the engine's endpoints ----
  if (!authorised(req, url)) return err(res, 'ERR_UNAUTHORIZED', 401)
  const key = `${req.method} ${path}`
  switch (key) {
    case 'GET /session/current':
      return json(res, { active: started !== null, current: started })
    case 'POST /clock/probe': {
      const body = await readBody(req)
      return json(res, { client_wall_ms: body.client_wall_ms, engine_wall_ms: Date.now() })
    }
    case 'GET /subtitles/transcript': {
      const finals = history.filter((m) => m.channel === 'subtitle' && m.subtitle !== null && (m.subtitle.kind === 'source_final' || m.subtitle.kind === 'translation') && m.subtitle.session_id === sessionId)
      return json(res, { session_id: sessionId, last_seq: seq, truncated: false, messages: finals })
    }
    case 'GET /machine/profile':
      return profileReady ? json(res, profile()) : err(res, 'ERR_NOT_FOUND', 404)
    case 'POST /machine/assess': {
      await new Promise((r) => setTimeout(r, assessDelayMs))
      if (assessFail !== '') return err(res, assessFail, assessFail === 'ERR_PACK_INVALID' ? 422 : 404, 'cal_vi.wav')
      profileReady = true
      return json(res, profile())
    }
    case 'GET /settings':
      return json(res, settings)
    case 'PUT /settings':
      settings = await readBody(req)
      return json(res, settings)
    case 'GET /audio/devices':
      return json(res, [])
    case 'GET /packs':
      return json(res, PACKS)
    case 'GET /packs/languages': {
      // what the engine will answer (E-014): the languages an asr pack hears and the directions of the mt packs; /__fake/languages?mode=vi_only
      // or mode=french changes it for the look at the locked states
      if (languageMode === 'vi_only') return json(res, { speech_languages: ['vi'], reachable: [] })
      if (languageMode === 'french') {
        return json(res, {
          speech_languages: ['vi', 'en', 'fr'],
          reachable: [{ source_lang: 'vi', target_lang: 'en' }, { source_lang: 'en', target_lang: 'vi' }, { source_lang: 'fr', target_lang: 'en' }],
        })
      }
      return json(res, { speech_languages: ['vi', 'en'], reachable: [{ source_lang: 'vi', target_lang: 'en' }, { source_lang: 'en', target_lang: 'vi' }] })
    }
    case 'POST /session/start': {
      if (!profileReady) return err(res, 'ERR_NOT_READY', 503)
      const body = await readBody(req)
      sessionId = newSessionId()
      segment = 0
      history = []
      started = {
        session_id: sessionId,
        lanes: body.lanes.map((l, i) => ({ lane_id: i + 1, source_lang: l.source_lang, target_langs: l.target_langs, pivot_used: false, ready: i === 0 })),
        active_lane_id: 1,
        partials_enabled: true,
        tier: 'recommended',
        log_path: 'logs/fake.jsonl',
        log_text: false,
      }
      frame('notice', notice('session_ready'))
      return json(res, started)
    }
    case 'POST /session/lane': {
      return err(res, 'ERR_NOT_FOUND', 404) // U-007b
    }
    case 'POST /session/stop': {
      if (partialTimer !== null) clearInterval(partialTimer)
      partialTimer = null
      const id = sessionId
      started = null
      frame('notice', notice('session_stopped'))
      return json(res, { session_id: id, ended_reason: 'user_stop', error_code: null, audio_duration_ms: 1000, final_segment_count: segment, translated_segment_count: segment, chunks_dropped: 0, log_path: 'logs/fake.jsonl' })
    }
    default:
      return err(res, 'ERR_NOT_FOUND', 404)
  }
})

// ---- WebSocket (RFC 6455, server side, text frames only) ----
function encode(text) {
  const payload = Buffer.from(text, 'utf8')
  const n = payload.length
  const head = n < 126 ? Buffer.from([0x81, n]) : n < 65536 ? Buffer.from([0x81, 126, n >> 8, n & 255]) : Buffer.concat([Buffer.from([0x81, 127, 0, 0, 0, 0]), Buffer.from([(n >> 24) & 255, (n >> 16) & 255, (n >> 8) & 255, n & 255])])
  return Buffer.concat([head, payload])
}

server.on('upgrade', (req, socket) => {
  const url = new URL(req.url ?? '/', API)
  if (url.pathname !== '/ws/subtitles' || url.searchParams.get('token') !== TOKEN) {
    socket.write('HTTP/1.1 403 Forbidden\r\n\r\n')
    return socket.destroy()
  }
  const accept = createHash('sha1').update(`${req.headers['sec-websocket-key']}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest('base64')
  socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`)
  const clientId = url.searchParams.get('client_id')
  const lastSeq = Number(url.searchParams.get('last_seq') ?? 0)
  const peer = { clientId, send: (text) => socket.write(encode(text)) }
  // one connection per client_id: the old one is closed with 1000 (replaced)
  for (const other of sockets) {
    if (other.clientId === clientId) {
      other.close()
      sockets.delete(other)
    }
  }
  peer.close = () => socket.write(Buffer.from([0x88, 2, 0x03, 0xe8]))
  sockets.add(peer)
  // the history after last_seq, in order (what the engine does for a reconnecting page)
  for (const m of history) if (m.seq > lastSeq) peer.send(JSON.stringify(m))
  const done = () => sockets.delete(peer)
  socket.on('data', (buf) => {
    if ((buf[0] & 0x0f) === 0x8) {
      socket.end(Buffer.from([0x88, 0]))
      done()
    }
  })
  socket.on('close', done)
  socket.on('error', done)
})

server.listen(PORT, '127.0.0.1', () => {
  console.log(`fake engine pid ${process.pid}`)
  console.log(`${API}/#api=${encodeURIComponent(API)}&token=${TOKEN}`)
})
