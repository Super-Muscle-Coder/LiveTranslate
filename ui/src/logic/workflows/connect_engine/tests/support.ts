// Test doubles for the platform resources, plus contract-shaped sample data.
import type {
  Clock,
  HttpClient,
  IdSource,
  SessionStore,
  SocketClosure,
  SocketConnection,
  SocketHandlers,
  SocketOpener,
  TimerHandle,
  Timers,
  Transport,
} from '../../../shared/resources'

export type HttpCall = { method: string; path: string; query: Record<string, string> | null; body: unknown }

export class FakeHttp implements HttpClient {
  readonly calls: HttpCall[] = []
  constructor(public handler: (call: HttpCall) => Transport | Promise<Transport>) {}
  async send(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    path: string,
    options: { query: Record<string, string> | null; body: unknown | null },
  ): Promise<Transport> {
    const call: HttpCall = { method, path, query: options.query, body: options.body }
    this.calls.push(call)
    return this.handler(call)
  }
}

export class FakeSocket {
  isOpen = false
  readonly sent: string[] = []
  closedWith: { code: number; reason: string } | null = null
  constructor(
    readonly path: string,
    readonly query: Record<string, string>,
    private readonly handlers: SocketHandlers,
  ) {}
  // --- test-side controls ---
  serverOpens(): void {
    this.isOpen = true
    this.handlers.onOpen()
  }
  serverSends(frame: unknown): void {
    this.handlers.onText(typeof frame === 'string' ? frame : JSON.stringify(frame))
  }
  serverSendsBinary(): void {
    this.handlers.onNonText()
  }
  serverCloses(code: number, wasOpen = this.isOpen): void {
    this.isOpen = false
    const closure: SocketClosure = { code, wasOpen }
    this.handlers.onClose(closure)
  }
  // --- resource side ---
  connection(): SocketConnection {
    return {
      sendText: (text) => {
        if (!this.isOpen) return false
        this.sent.push(text)
        return true
      },
      close: (code, reason) => {
        this.closedWith = { code, reason }
        this.isOpen = false
      },
    }
  }
}

export class FakeSockets implements SocketOpener {
  readonly opened: FakeSocket[] = []
  open(path: string, query: Record<string, string>, handlers: SocketHandlers): SocketConnection {
    const socket = new FakeSocket(path, query, handlers)
    this.opened.push(socket)
    return socket.connection()
  }
  last(): FakeSocket {
    const s = this.opened[this.opened.length - 1]
    if (s === undefined) throw new Error('no socket was opened')
    return s
  }
}

export class FakeStore implements SessionStore {
  readonly data = new Map<string, string>()
  get(key: string): string | null {
    return this.data.get(key) ?? null
  }
  set(key: string, value: string): void {
    this.data.set(key, value)
  }
}

// Virtual time: advance(ms) runs every due timer in order; repeating timers re-arm.
export class FakeTimers implements Timers, Clock {
  now = 1_000_000
  private nextId = 1
  private readonly timers = new Map<number, { due: number; every: number | null; run: () => void }>()
  after(ms: number, run: () => void): TimerHandle {
    const id = this.nextId++
    this.timers.set(id, { due: this.now + ms, every: null, run })
    return id
  }
  every(ms: number, run: () => void): TimerHandle {
    const id = this.nextId++
    this.timers.set(id, { due: this.now + ms, every: ms, run })
    return id
  }
  cancel(handle: TimerHandle): void {
    this.timers.delete(handle as number)
  }
  nowWallMs(): number {
    return this.now
  }
  pending(): number {
    return this.timers.size
  }
  pendingDelays(): number[] {
    return [...this.timers.values()].map((t) => t.due - this.now).sort((a, b) => a - b)
  }
  // U-006e: a timer that reconnects now reads the transcript first, so the socket appears a few promise turns after the timer ran.
  async advanceAsync(ms: number): Promise<void> {
    this.advance(ms)
    for (let i = 0; i < 20; i += 1) await Promise.resolve()
  }
  advance(ms: number): void {
    const end = this.now + ms
    for (;;) {
      let nextId: number | null = null
      let nextDue = Infinity
      for (const [id, t] of this.timers) {
        if (t.due <= end && t.due < nextDue) {
          nextDue = t.due
          nextId = id
        }
      }
      if (nextId === null) break
      const t = this.timers.get(nextId)
      if (t === undefined) break
      this.now = t.due
      if (t.every === null) this.timers.delete(nextId)
      else t.due += t.every
      t.run()
    }
    this.now = end
  }
}

export class FakeIds implements IdSource {
  private n = 0
  newClientId(): string {
    this.n += 1
    return `client-${this.n.toString().padStart(4, '0')}`
  }
}

// --- sample data in the contract's shapes ---
export const SESSION_ID = 's20261024T090000-a1b2'

export const sessionStarted = () => ({
  session_id: SESSION_ID,
  lanes: [{ lane_id: 1, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true }],
  active_lane_id: 1,
  partials_enabled: true,
  tier: 'recommended',
  log_path: 'logs/x.jsonl',
  log_text: false,
})

export const sessionState = (active: boolean) => ({ active, current: active ? sessionStarted() : null })

export const displayItem = (over: Record<string, unknown> = {}) => ({
  session_id: SESSION_ID,
  lane_id: 1,
  kind: 'source_final',
  segment_id: 1,
  language: 'vi',
  text: 'xin chào',
  stable_prefix_chars: null,
  stream_ms: 1200,
  ...over,
})

export const sessionNotice = (over: Record<string, unknown> = {}) => ({
  session_id: SESSION_ID,
  level: 'info',
  code: 'session_ready',
  detail: null,
  stream_ms: null,
  ...over,
})

export const streamMessage = (seq: number, over: Record<string, unknown> = {}) => ({
  seq,
  channel: 'subtitle',
  engine_wall_ms: 1_700_000_000_000 + seq,
  subtitle: displayItem(),
  notice: null,
  ...over,
})

// GET /subtitles/transcript: a session with nothing settled yet (or, with messages, its settled sentences)
export const sessionTranscript = (lastSeq = 0, messages: unknown[] = [], over: Record<string, unknown> = {}) => ({
  session_id: messages.length === 0 ? null : SESSION_ID,
  last_seq: lastSeq,
  truncated: false,
  messages,
  ...over,
})

export const errorBody = (code: string) => ({ code, message: 'server text', details: null })

export const ok = (body: unknown): Transport => ({ kind: 'response', label: 200, body })
export const labelled = (label: number, body: unknown): Transport => ({ kind: 'response', label, body })
export const unreachable: Transport = { kind: 'unreachable', reason: 'refused' }
