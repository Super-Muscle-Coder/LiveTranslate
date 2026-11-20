import type {
  Clipboard,
  Clock,
  DownloadTransport,
  FileDownloader,
  HostLocation,
  HttpClient,
  IdSource,
  NativeChannel,
  SessionStore,
  SignalPublisher,
  SignalSource,
  SocketConnection,
  SocketHandlers,
  SocketOpener,
  Timers,
  Transport,
  UploadClient,
  VisibilitySource,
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

// multipart upload with progress: XMLHttpRequest is the only browser API that reports how much of the body was sent.
export function createUploadClient(base: string, token: string, cfg: ScaffoldUiConfigs): UploadClient {
  return {
    send(path, { fields, file, timeoutMs, onProgress, onSent }): Promise<Transport> {
      return new Promise<Transport>((resolve) => {
        const request = new XMLHttpRequest()
        request.open('POST', new URL(path, base).toString())
        request.setRequestHeader(cfg.tokenHeader, token)
        request.timeout = timeoutMs
        request.upload.onprogress = (event: ProgressEvent) => {
          if (event.lengthComputable) onProgress(event.loaded, event.total)
        }
        request.upload.onload = () => onSent()
        request.onload = () => {
          let parsed: unknown = null
          try {
            parsed = request.responseText === '' ? null : (JSON.parse(request.responseText) as unknown)
          } catch {
            parsed = null
          }
          resolve({ kind: 'response', label: request.status, body: parsed })
        }
        // Only the kind of failure: the details of a network error can contain the URL (and so the token).
        request.onerror = () => resolve({ kind: 'unreachable', reason: 'NetworkError' })
        request.ontimeout = () => resolve({ kind: 'unreachable', reason: 'TimeoutError' })
        request.onabort = () => resolve({ kind: 'unreachable', reason: 'AbortError' })
        const form = new FormData()
        for (const [name, value] of Object.entries(fields)) form.append(name, value)
        form.append(file.part, file.content, file.fileName)
        request.send(form)
      })
    },
  }
}

// Download by fetch -> Blob -> a temporary link with the `download` attribute. A plain link to the engine would save the
// engine's JSON error body as a file when the answer is an error; fetch lets us look at the status first.
export function createFileDownloader(base: string, token: string, cfg: ScaffoldUiConfigs): FileDownloader {
  return {
    async fetchAndSave(path, { query, fileName, timeoutMs }): Promise<DownloadTransport> {
      const url = new URL(path, base)
      for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v)
      url.searchParams.set(cfg.tokenQueryKey, token)
      const controller = new AbortController()
      const timer = setTimeout(() => controller.abort(), timeoutMs)
      try {
        const res = await fetch(url, {
          method: 'GET',
          signal: controller.signal,
          cache: 'no-store',
          credentials: 'omit',
          referrerPolicy: 'no-referrer',
        })
        if (res.status !== 200) {
          const text = await res.text()
          let parsed: unknown = null
          try {
            parsed = text === '' ? null : (JSON.parse(text) as unknown)
          } catch {
            parsed = null
          }
          return { kind: 'response', label: res.status, body: parsed }
        }
        const blob = await res.blob()
        const objectUrl = URL.createObjectURL(blob)
        try {
          const link = document.createElement('a')
          link.href = objectUrl
          link.download = fileName
          link.rel = 'noopener'
          document.body.append(link)
          link.click()
          link.remove()
        } finally {
          URL.revokeObjectURL(objectUrl)
        }
        return { kind: 'saved' }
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

// The application window (pywebview) puts its bridge on the page as the global `pywebview`, with the Python functions under
// `.api`, and fires `pywebviewready` on the window once they are callable. Both can come AFTER this script runs, so nothing
// is read once and kept: every use looks again. `window` is forbidden here (eslint), and the bare global name is the same
// object.
declare const pywebview: { api?: Record<string, unknown> } | undefined

const NATIVE_READY_EVENT = 'pywebviewready'

function nativeFunction(address: string): ((...args: string[]) => unknown) | null {
  if (typeof pywebview === 'undefined' || pywebview === null) return null
  const api = pywebview.api
  if (api === undefined || api === null) return null
  const fn = api[address]
  return typeof fn === 'function' ? (fn as (...args: string[]) => unknown).bind(api) : null
}

// Calls the bridge and reports like a network call: a label 200 with whatever it returned, a label 500 when it RETURNED an
// error object (the bridge returns `{code, message, details}` instead of throwing), "unreachable" when there is no bridge or
// it threw. Only the kind of failure is kept: the text of an exception can hold a path.
export function createNativeChannel(cfg: ScaffoldUiConfigs): NativeChannel {
  const probe = cfg.nativeBridgeProbe
  return {
    isAvailable(): boolean {
      return nativeFunction(probe) !== null
    },
    subscribe(listener: () => void): () => void {
      addEventListener(NATIVE_READY_EVENT, listener)
      return () => removeEventListener(NATIVE_READY_EVENT, listener)
    },
    async call(address, argument): Promise<Transport> {
      const fn = nativeFunction(address)
      if (fn === null) return { kind: 'unreachable', reason: 'NoBridge' }
      let reply: unknown
      try {
        reply = await (argument === null ? fn() : fn(argument))
      } catch {
        return { kind: 'unreachable', reason: 'BridgeError' }
      }
      const isError = typeof reply === 'object' && reply !== null && !Array.isArray(reply) && typeof (reply as { code?: unknown }).code === 'string'
      return { kind: 'response', label: isError ? cfg.nativeBridgeErrorLabel : cfg.nativeBridgeOkLabel, body: reply }
    },
  }
}

// visibilitychange is fired at the document and bubbles to the window; the global listener sees it.
export function createVisibilitySource(): VisibilitySource {
  return {
    subscribe(listener: () => void): () => void {
      addEventListener('visibilitychange', listener)
      return () => removeEventListener('visibilitychange', listener)
    },
  }
}

// A tiny in-memory signal: one side calls notify(), the other side listens.
export function createSignal(): SignalPublisher & SignalSource {
  const listeners = new Set<() => void>()
  return {
    notify(): void {
      for (const listener of [...listeners]) listener()
    },
    subscribe(listener: () => void): () => void {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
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

// The system clipboard: navigator.clipboard first (a page on 127.0.0.1 is a secure context, also in WebView2), then the old
// copy command on a temporary text box. Nothing is kept; the text goes nowhere else.
export function createClipboard(): Clipboard {
  function copyByCommand(text: string): boolean {
    const box = document.createElement('textarea')
    box.value = text
    box.setAttribute('readonly', '')
    box.style.position = 'fixed'
    box.style.opacity = '0'
    document.body.appendChild(box)
    try {
      box.select()
      return document.execCommand('copy')
    } catch {
      return false
    } finally {
      box.remove()
    }
  }
  return {
    async writeText(text: string): Promise<boolean> {
      try {
        if (typeof navigator !== 'undefined' && navigator.clipboard !== undefined) {
          await navigator.clipboard.writeText(text)
          return true
        }
      } catch {
        // refused (no permission, no focus): try the old way
      }
      return copyByCommand(text)
    },
  }
}
