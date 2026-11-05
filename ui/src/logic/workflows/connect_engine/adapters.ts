import type { CallResult, ErrorBody } from '../../shared/results'
import type { Clock, HttpClient, IdSource, SessionStore, SocketOpener, TimerHandle, Timers, Transport } from '../../shared/resources'
import type { ConnectEngineConfigs } from './configs'
import type {
  ClockProbe,
  ClockProbeReply,
  DisplayItem,
  NoticeCode,
  LaneInfo,
  SessionNotice,
  SessionStarted,
  SessionState,
  SessionTranscript,
  StreamMessage,
  SubscribeRequest,
  Subscription,
  SubscriptionHandlers,
  RenderAck,
  TierName,
} from './entities'

type Read<T> = { ok: true; value: T } | { ok: false; reason: string }

const fail = (reason: string): { ok: false; reason: string } => ({ ok: false, reason })

function isRecord(x: unknown): x is Record<string, unknown> {
  return typeof x === 'object' && x !== null && !Array.isArray(x)
}

// Reasons name the field and the kind of mistake, never the value: values may be subtitle text.
function readString(o: Record<string, unknown>, key: string, path: string): Read<string> {
  const v = o[key]
  return typeof v === 'string' ? { ok: true, value: v } : fail(`${path}.${key}: expected string`)
}

function readNullableString(o: Record<string, unknown>, key: string, path: string): Read<string | null> {
  const v = o[key]
  if (v === null) return { ok: true, value: null }
  return typeof v === 'string' ? { ok: true, value: v } : fail(`${path}.${key}: expected string or null`)
}

function readBoolean(o: Record<string, unknown>, key: string, path: string): Read<boolean> {
  const v = o[key]
  return typeof v === 'boolean' ? { ok: true, value: v } : fail(`${path}.${key}: expected boolean`)
}

// Every integer in a body must be a safe integer (a JSON parser may silently round large ones).
function readInteger(o: Record<string, unknown>, key: string, path: string, min: number | null): Read<number> {
  const v = o[key]
  if (typeof v !== 'number' || !Number.isSafeInteger(v)) return fail(`${path}.${key}: expected safe integer`)
  if (min !== null && v < min) return fail(`${path}.${key}: below minimum`)
  return { ok: true, value: v }
}

function readNullableInteger(o: Record<string, unknown>, key: string, path: string, min: number | null): Read<number | null> {
  if (o[key] === null) return { ok: true, value: null }
  return readInteger(o, key, path, min)
}

function readList<T>(x: unknown, path: string, readItem: (item: unknown, itemPath: string) => Read<T>): Read<T[]> {
  if (!Array.isArray(x)) return fail(`${path}: expected list`)
  const out: T[] = []
  for (let i = 0; i < x.length; i += 1) {
    const r = readItem(x[i], `${path}[${i}]`)
    if (!r.ok) return r
    out.push(r.value)
  }
  return { ok: true, value: out }
}

function readEnum<T extends string>(o: Record<string, unknown>, key: string, path: string, allowed: readonly T[]): Read<T> {
  const v = o[key]
  const hit = allowed.find((a) => a === v)
  return hit !== undefined ? { ok: true, value: hit } : fail(`${path}.${key}: not an allowed value`)
}

function readPattern(o: Record<string, unknown>, key: string, path: string, pattern: RegExp): Read<string> {
  const v = o[key]
  return typeof v === 'string' && pattern.test(v) ? { ok: true, value: v } : fail(`${path}.${key}: wrong format`)
}

function readObject(x: unknown, path: string): Read<Record<string, unknown>> {
  return isRecord(x) ? { ok: true, value: x } : fail(`${path}: expected object`)
}

const TIERS: readonly TierName[] = ['below_minimum', 'minimum', 'recommended']
const DISPLAY_KINDS = ['source_partial', 'source_final', 'translation'] as const
const NOTICE_LEVELS = ['info', 'warn', 'error'] as const
const CHANNELS = ['subtitle', 'notice'] as const
const NOTICE_CODES: readonly NoticeCode[] = [
  'lane_ready',
  'lane_switched',
  'session_ready',
  'source_ended',
  'session_stopped',
  'mic_silent',
  'mic_lost',
  'mic_recovered',
  'audio_dropped',
  'low_quality_microphone',
  'partials_paused_overload',
  'mt_fallback_active',
  'recognition_failed',
  'translation_failed',
]

export function createConnectEngineAdapters(
  resources: {
    http: HttpClient
    sockets: SocketOpener
    store: SessionStore
    timers: Timers
    clock: Clock
    ids: IdSource
    // true: the first connect of this page load makes a new client_id even if the store holds one (see scaffold_ui)
    freshClientId: boolean
  },
  cfg: ConnectEngineConfigs,
) {
  const sessionIdPattern = new RegExp(cfg.sessionIdPattern)
  const clientIdPattern = new RegExp(cfg.clientIdPattern)
  const languagePattern = new RegExp(cfg.languageCodePattern)
  let renewed = false

  function readErrorBody(x: unknown): Read<ErrorBody> {
    const o = readObject(x, 'error_body')
    if (!o.ok) return o
    const code = readString(o.value, 'code', 'error_body')
    if (!code.ok) return code
    const message = readString(o.value, 'message', 'error_body')
    if (!message.ok) return message
    const details = readNullableString(o.value, 'details', 'error_body')
    if (!details.ok) return details
    return { ok: true, value: { code: code.value, message: message.value, details: details.value } }
  }

  function readLaneInfo(x: unknown, p: string): Read<LaneInfo> {
    const o = readObject(x, p)
    if (!o.ok) return o
    const laneId = readInteger(o.value, 'lane_id', p, 1)
    if (!laneId.ok) return laneId
    const source = readPattern(o.value, 'source_lang', p, languagePattern)
    if (!source.ok) return source
    const targets = readList(o.value.target_langs, `${p}.target_langs`, (item, ip) =>
      typeof item === 'string' && languagePattern.test(item) ? { ok: true, value: item } : fail(`${ip}: wrong format`),
    )
    if (!targets.ok) return targets
    const pivot = readBoolean(o.value, 'pivot_used', p)
    if (!pivot.ok) return pivot
    const ready = readBoolean(o.value, 'ready', p)
    if (!ready.ok) return ready
    return { ok: true, value: { lane_id: laneId.value, source_lang: source.value, target_langs: targets.value, pivot_used: pivot.value, ready: ready.value } }
  }

  function readSessionStarted(x: unknown): Read<SessionStarted> {
    const p = 'session_started'
    const o = readObject(x, p)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', p, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const lanes = readList(o.value.lanes, `${p}.lanes`, readLaneInfo)
    if (!lanes.ok) return lanes
    if (lanes.value.length < 1 || lanes.value.length > cfg.maxLanes) return fail(`${p}.lanes: wrong number of lanes`)
    const active = readNullableInteger(o.value, 'active_lane_id', p, 1)
    if (!active.ok) return active
    const partials = readBoolean(o.value, 'partials_enabled', p)
    if (!partials.ok) return partials
    const tier = readEnum(o.value, 'tier', p, TIERS)
    if (!tier.ok) return tier
    const logPath = readString(o.value, 'log_path', p)
    if (!logPath.ok) return logPath
    const logText = readBoolean(o.value, 'log_text', p)
    if (!logText.ok) return logText
    return {
      ok: true,
      value: {
        session_id: sessionId.value,
        lanes: lanes.value,
        active_lane_id: active.value,
        partials_enabled: partials.value,
        tier: tier.value,
        log_path: logPath.value,
        log_text: logText.value,
      },
    }
  }

  function readSessionState(x: unknown): Read<SessionState> {
    const o = readObject(x, 'session_state')
    if (!o.ok) return o
    const active = readBoolean(o.value, 'active', 'session_state')
    if (!active.ok) return active
    if (o.value.current === null) return { ok: true, value: { active: active.value, current: null } }
    const current = readSessionStarted(o.value.current)
    if (!current.ok) return current
    return { ok: true, value: { active: active.value, current: current.value } }
  }

  function readClockProbeReply(x: unknown): Read<ClockProbeReply> {
    const o = readObject(x, 'clock_probe_reply')
    if (!o.ok) return o
    const client = readInteger(o.value, 'client_wall_ms', 'clock_probe_reply', null)
    if (!client.ok) return client
    const engine = readInteger(o.value, 'engine_wall_ms', 'clock_probe_reply', null)
    if (!engine.ok) return engine
    return { ok: true, value: { client_wall_ms: client.value, engine_wall_ms: engine.value } }
  }

  function readDisplayItem(x: unknown): Read<DisplayItem> {
    const p = 'display_item'
    const o = readObject(x, p)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', p, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const laneId = readInteger(o.value, 'lane_id', p, 1)
    if (!laneId.ok) return laneId
    const kind = readEnum(o.value, 'kind', p, DISPLAY_KINDS)
    if (!kind.ok) return kind
    const segment = readInteger(o.value, 'segment_id', p, 1)
    if (!segment.ok) return segment
    const language = readPattern(o.value, 'language', p, languagePattern)
    if (!language.ok) return language
    const text = readString(o.value, 'text', p)
    if (!text.ok) return text
    const stable = readNullableInteger(o.value, 'stable_prefix_chars', p, 0)
    if (!stable.ok) return stable
    const stream = readInteger(o.value, 'stream_ms', p, 0)
    if (!stream.ok) return stream
    return {
      ok: true,
      value: {
        session_id: sessionId.value,
        lane_id: laneId.value,
        kind: kind.value,
        segment_id: segment.value,
        language: language.value,
        text: text.value,
        stable_prefix_chars: stable.value,
        stream_ms: stream.value,
      },
    }
  }

  function readSessionNotice(x: unknown): Read<SessionNotice> {
    const p = 'session_notice'
    const o = readObject(x, p)
    if (!o.ok) return o
    const sessionId = readPattern(o.value, 'session_id', p, sessionIdPattern)
    if (!sessionId.ok) return sessionId
    const level = readEnum(o.value, 'level', p, NOTICE_LEVELS)
    if (!level.ok) return level
    const code = readEnum(o.value, 'code', p, NOTICE_CODES)
    if (!code.ok) return code
    const detail = readNullableString(o.value, 'detail', p)
    if (!detail.ok) return detail
    const stream = readNullableInteger(o.value, 'stream_ms', p, 0)
    if (!stream.ok) return stream
    return {
      ok: true,
      value: { session_id: sessionId.value, level: level.value, code: code.value, detail: detail.value, stream_ms: stream.value },
    }
  }

  function readStreamMessage(x: unknown): Read<StreamMessage> {
    const p = 'stream_message'
    const o = readObject(x, p)
    if (!o.ok) return o
    const seq = readInteger(o.value, 'seq', p, 0)
    if (!seq.ok) return seq
    const channel = readEnum(o.value, 'channel', p, CHANNELS)
    if (!channel.ok) return channel
    const wall = readInteger(o.value, 'engine_wall_ms', p, null)
    if (!wall.ok) return wall
    let subtitle: DisplayItem | null = null
    if (o.value.subtitle !== null) {
      const s = readDisplayItem(o.value.subtitle)
      if (!s.ok) return s
      subtitle = s.value
    }
    let notice: SessionNotice | null = null
    if (o.value.notice !== null) {
      const n = readSessionNotice(o.value.notice)
      if (!n.ok) return n
      notice = n.value
    }
    return { ok: true, value: { seq: seq.value, channel: channel.value, engine_wall_ms: wall.value, subtitle, notice } }
  }

  function readSessionTranscript(x: unknown): Read<SessionTranscript> {
    const p = 'session_transcript'
    const o = readObject(x, p)
    if (!o.ok) return o
    let sessionId: string | null = null
    if (o.value.session_id !== null) {
      const id = readPattern(o.value, 'session_id', p, sessionIdPattern)
      if (!id.ok) return id
      sessionId = id.value
    }
    const lastSeq = readInteger(o.value, 'last_seq', p, 0)
    if (!lastSeq.ok) return lastSeq
    const truncated = readBoolean(o.value, 'truncated', p)
    if (!truncated.ok) return truncated
    if (!Array.isArray(o.value.messages)) return fail(`${p}.messages: expected list`)
    const messages: StreamMessage[] = []
    for (const raw of o.value.messages) {
      const m = readStreamMessage(raw)
      if (!m.ok) return m
      messages.push(m.value)
    }
    return { ok: true, value: { session_id: sessionId, last_seq: lastSeq.value, truncated: truncated.value, messages } }
  }

  function violation<T>(reason: string): CallResult<T> {
    console.error(`[connect_engine] contract violation: ${reason}`)
    return { kind: 'contract_violation', reason }
  }

  // The four-step classification of iWCA I3.3, in this order.
  function classify<T>(
    name: string,
    labels: Record<string, string>,
    t: Transport,
    reader: (body: unknown) => Read<T>,
  ): CallResult<T> {
    // 1. not reachable
    if (t.kind === 'unreachable') {
      console.error(`[connect_engine] unreachable: ${name}: ${t.reason}`)
      return { kind: 'unreachable', reason: t.reason }
    }
    // 2. label not declared
    const declared = labels[String(t.label)]
    if (declared === undefined) return violation(`${name}: label ${t.label} is not declared`)
    // 3. label that carries data
    if (declared === 'ok') {
      const r = reader(t.body)
      return r.ok ? { kind: 'ok', label: t.label, data: r.value } : violation(`${name}: ${r.reason}`)
    }
    // 4. label that carries a declared error
    const err = readErrorBody(t.body)
    if (!err.ok) return violation(`${name}: ${err.reason}`)
    if (err.value.code !== declared) return violation(`${name}: code does not match label ${t.label}`)
    return { kind: 'declared_error', label: t.label, error: err.value }
  }

  return {
    // The id lives in per-tab storage so a reload keeps it; a stored value of the wrong shape is replaced.
    ensureClientId(): string {
      const stored = resources.store.get(cfg.clientIdStorageKey)
      const mayReuse = !resources.freshClientId || renewed
      renewed = true
      if (mayReuse && stored !== null && clientIdPattern.test(stored)) return stored
      const fresh = resources.ids.newClientId()
      resources.store.set(cfg.clientIdStorageKey, fresh)
      return fresh
    },

    // A new client_id after the engine closed this one as `replaced`: the same tab keeps working, the id changes.
    renewClientId(): string {
      const fresh = resources.ids.newClientId()
      resources.store.set(cfg.clientIdStorageKey, fresh)
      return fresh
    },

    async getSessionState(): Promise<CallResult<SessionState>> {
      const ep = cfg.endpoints.getSessionState
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classify('get_session_state', ep.labels, t, readSessionState)
    },

    async getTranscript(): Promise<CallResult<SessionTranscript>> {
      const ep = cfg.endpoints.getTranscript
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classify('get_transcript', ep.labels, t, readSessionTranscript)
    },

    async probeClock(input: ClockProbe): Promise<CallResult<ClockProbeReply>> {
      const ep = cfg.endpoints.probeClock
      // Exactly the contract's fields, nothing else.
      const body = { client_id: input.client_id, client_wall_ms: input.client_wall_ms }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classify('probe_clock', ep.labels, t, readClockProbeReply)
    },

    openSubscription(input: SubscribeRequest, handlers: SubscriptionHandlers): Subscription {
      const ep = cfg.endpoints.subtitleStream
      const query = { client_id: input.client_id, last_seq: String(input.last_seq) }
      const connection = resources.sockets.open(ep.path, query, {
        onOpen: () => handlers.onOpen(),
        onText: (text) => {
          let parsed: unknown
          try {
            parsed = JSON.parse(text)
          } catch {
            handlers.onFrame(violation('stream_message: frame is not JSON'))
            return
          }
          const r = readStreamMessage(parsed)
          handlers.onFrame(
            r.ok ? { kind: 'ok', label: 200, data: r.value } : violation(`stream_message: ${r.reason}`),
          )
        },
        onNonText: () => handlers.onFrame(violation('stream_message: frame is not text')),
        onClose: (closure) => {
          if (closure.code === cfg.subtitleStreamCloseCodes.message_too_big) {
            violation('subtitle_stream: the engine closed the stream because a message we sent was too big')
          }
          handlers.onClose(closure)
        },
      })
      return {
        sendRenderAck(ack: RenderAck): boolean {
          const body = {
            client_id: ack.client_id,
            session_id: ack.session_id,
            seq: ack.seq,
            rendered_wall_ms: ack.rendered_wall_ms,
          }
          return connection.sendText(JSON.stringify(body))
        },
        close(code: number, reason: string): void {
          connection.close(code, reason)
        },
      }
    },

    // Timers and clock are host facilities: Services reaches them only through here.
    after(ms: number, run: () => void): TimerHandle {
      return resources.timers.after(ms, run)
    },
    every(ms: number, run: () => void): TimerHandle {
      return resources.timers.every(ms, run)
    },
    cancel(handle: TimerHandle): void {
      resources.timers.cancel(handle)
    },
    nowWallMs(): number {
      return resources.clock.nowWallMs()
    },
  }
}

export type ConnectEngineAdapters = ReturnType<typeof createConnectEngineAdapters>
