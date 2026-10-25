// ===WCA-CHECKPOINT-START===
// workflow: scaffold_ui
// clause: external
// component: adapters
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T12:00:00+07:00
//
// EXPERIENCES:
//   - id: scaffold_ui-EXP-001
//     content: >
//       This file is the only place in the layer that touches fetch, WebSocket, sessionStorage, location and history
//       (R4/R5 exemption in eslint.config.js). It classifies nothing against the contract; it only sends, receives and
//       reports "unreachable". Browsers hide the status of a failed WebSocket handshake, so a socket that never opened
//       is reported with wasOpen=false and the caller must probe over HTTP to learn why.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: scaffold_ui-EV-001
//     content: >
//       2026-10-25 (U-002): localStorage and indexedDB are forbidden in this file by eslint (finding F1 of U-001): a
//       temporary localStorage.setItem here failed `eslint` with no-restricted-globals; restored. createWindowOpener has
//       tests (URL with the launch values and view only in the fragment, opener cut, blocked pop-up -> false). Per-call
//       timeouts replace the single 5 s (plan Q5).
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import type {
  Clock,
  HostLocation,
  HttpClient,
  IdSource,
  SessionStore,
  SocketConnection,
  SocketHandlers,
  SocketOpener,
  Timers,
  Transport,
  WindowOpener,
} from '../../shared/resources'
import type { ScaffoldUiConfigs } from './configs'

export function createHttpClient(base: string, token: string, cfg: ScaffoldUiConfigs): HttpClient {
  return {
    async send(method, path, { query, body, timeoutMs }): Promise<Transport> {
      const url = new URL(path, base)
      if (query !== null) for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v)
      const headers: Record<string, string> = { [cfg.tokenHeader]: token }
      if (body !== null) headers['Content-Type'] = 'application/json'
      const controller = new AbortController()
      const timer = setTimeout(() => controller.abort(), timeoutMs)
      try {
        const res = await fetch(url, {
          method,
          headers,
          body: body === null ? null : JSON.stringify(body),
          signal: controller.signal,
          cache: 'no-store',
          credentials: 'omit',
          referrerPolicy: 'no-referrer',
        })
        const text = await res.text()
        let parsed: unknown = null
        try {
          parsed = text === '' ? null : (JSON.parse(text) as unknown)
        } catch {
          parsed = null
        }
        return { kind: 'response', label: res.status, body: parsed }
      } catch (e) {
        // Only the error's class name: messages of network errors can contain the URL (and so the token).
        const name = typeof e === 'object' && e !== null && 'name' in e ? (e as { name: unknown }).name : null
        return { kind: 'unreachable', reason: typeof name === 'string' ? name : 'request failed' }
      } finally {
        clearTimeout(timer)
      }
    },
  }
}

export function createSocketOpener(base: string, token: string, cfg: ScaffoldUiConfigs): SocketOpener {
  return {
    open(path, query, handlers: SocketHandlers): SocketConnection {
      const url = new URL(path, base)
      url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
      for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v)
      url.searchParams.set(cfg.tokenQueryKey, token)
      const socket = new WebSocket(url)
      let opened = false
      socket.onopen = () => {
        opened = true
        handlers.onOpen()
      }
      socket.onmessage = (event: MessageEvent<unknown>) => {
        if (typeof event.data === 'string') handlers.onText(event.data)
        else handlers.onNonText()
      }
      socket.onclose = (event: CloseEvent) => handlers.onClose({ code: event.code, wasOpen: opened })
      return {
        sendText(text: string): boolean {
          if (socket.readyState !== WebSocket.OPEN) return false
          socket.send(text)
          return true
        },
        close(code: number, reason: string): void {
          socket.close(code, reason)
        },
      }
    },
  }
}

// sessionStorage can throw (blocked site data, private windows); fall back to memory so the page still works.
export function createSessionStore(): SessionStore {
  const memory = new Map<string, string>()
  return {
    get(key: string): string | null {
      try {
        return sessionStorage.getItem(key)
      } catch {
        return memory.get(key) ?? null
      }
    },
    set(key: string, value: string): void {
      try {
        sessionStorage.setItem(key, value)
      } catch {
        memory.set(key, value)
      }
    },
  }
}

export function createHostLocation(): HostLocation {
  return {
    clearFragment(): void {
      history.replaceState(history.state, '', location.pathname + location.search)
    },
  }
}

export function createTimers(): Timers {
  return {
    after: (ms, run) => setTimeout(run, ms),
    every: (ms, run) => setInterval(run, ms),
    cancel: (handle) => {
      clearTimeout(handle as ReturnType<typeof setTimeout>)
      clearInterval(handle as ReturnType<typeof setInterval>)
    },
  }
}

export function createClock(): Clock {
  return { nowWallMs: () => Date.now() }
}

// 16 random bytes -> 32 lowercase hex chars; fits the contract's 1..64 chars of a-z0-9-.
export function createIdSource(cfg: ScaffoldUiConfigs): IdSource {
  return {
    newClientId(): string {
      const bytes = new Uint8Array(cfg.clientIdByteLength)
      crypto.getRandomValues(bytes)
      return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
    },
  }
}

// Opens the subtitles-only window: a new tab on this same page whose fragment carries the launch values plus
// `view=subtitles_only`. The fragment is read and removed by that tab's Main, like the first one's. The opener link is
// cut afterwards (window.open with 'noopener' would return null even on success, so a blocked pop-up could not be told
// from an opened one).
export function createWindowOpener(api: string, token: string, cfg: ScaffoldUiConfigs): WindowOpener {
  return {
    openSubtitlesOnly(): boolean {
      const fragment = new URLSearchParams({
        [cfg.fragmentKeys.api]: api,
        [cfg.fragmentKeys.token]: token,
        [cfg.fragmentKeys.view]: cfg.subtitlesOnlyView,
      })
      const opened = open(`${location.origin}${location.pathname}#${fragment.toString()}`, '_blank')
      if (opened === null) return false
      opened.opener = null
      return true
    },
  }
}
