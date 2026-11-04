// Programming interfaces (types only) of the resources the platform workflow `scaffold_ui` prepares.
// Interface workflows receive these from Main; they never import the platform workflow (R2).

export type Transport =
  | { kind: 'response'; label: number; body: unknown } // body: parsed JSON, or null when empty / not JSON
  | { kind: 'unreachable'; reason: string }

export interface HttpClient {
  send(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    path: string,
    options: { query: Record<string, string> | null; body: unknown | null; timeoutMs: number },
  ): Promise<Transport>
}

// `wasOpen` tells a failed handshake (never opened) from a connection that dropped later.
export type SocketClosure = { code: number; wasOpen: boolean }

export interface SocketHandlers {
  onOpen(): void
  onText(text: string): void
  onNonText(): void
  onClose(closure: SocketClosure): void
}

export interface SocketConnection {
  // false when the socket is not open (nothing was sent)
  sendText(text: string): boolean
  close(code: number, reason: string): void
}

export interface SocketOpener {
  open(path: string, query: Record<string, string>, handlers: SocketHandlers): SocketConnection
}

// Per-tab key-value storage (sessionStorage in the browser). Never localStorage (CLAUDE.md quy ước 12).
export interface SessionStore {
  get(key: string): string | null
  set(key: string, value: string): void
}

// Puts text on the system clipboard. true = it was copied.
export interface Clipboard {
  writeText(text: string): Promise<boolean>
}

export interface HostLocation {
  // Removes the URL fragment from the address bar without reloading.
  clearFragment(): void
}

// Sends one file to the engine as multipart/form-data (api_contract endpoint form `http_upload`). `fetch` cannot report
// how much of the body went out, so the platform adapter uses a request object that can.
export interface UploadClient {
  send(
    path: string,
    options: {
      // text parts of the form, by part name
      fields: Record<string, string>
      // the file part: its part name, the bytes and the original file name
      file: { part: string; content: Blob; fileName: string }
      timeoutMs: number
      // bytes handed to the network so far, of the total
      onProgress(sentBytes: number, totalBytes: number): void
      // the whole body has been sent; the engine now checks and installs
      onSent(): void
    },
  ): Promise<Transport>
}

// Fetches one file from the engine (api_contract endpoint form `http_download`) and hands it to the user as a saved file. The
// token travels in the query string as the form requires; it is added here and goes nowhere else. On an error label the
// body is the engine's JSON error_body, and nothing is saved.
export type DownloadTransport =
  | { kind: 'saved' }
  | { kind: 'response'; label: number; body: unknown }
  | { kind: 'unreachable'; reason: string }

export interface FileDownloader {
  fetchAndSave(
    path: string,
    options: { query: Record<string, string>; fileName: string; timeoutMs: number },
  ): Promise<DownloadTransport>
}

// The user came back to this tab (it became visible again). Tells every listener; returns the unsubscribe function.
export interface VisibilitySource {
  subscribe(listener: () => void): () => void
}

// A one-way signal between two interface workflows that must not import each other (R2): Main wires the publisher
// side into one workflow and the source side into the other.
export interface SignalPublisher {
  notify(): void
}
export interface SignalSource {
  subscribe(listener: () => void): () => void
}

export type TimerHandle = unknown

export interface Timers {
  after(ms: number, run: () => void): TimerHandle
  every(ms: number, run: () => void): TimerHandle
  cancel(handle: TimerHandle): void
}

export interface Clock {
  nowWallMs(): number
}

export interface IdSource {
  newClientId(): string
}

// --- Ports: how one interface workflow reaches another one without importing it (R2). Main fills them in. ---

// A screen reports that it painted frame `seq`. true = the report was written to an open connection.
export interface RenderAcknowledger {
  acknowledge(seq: number, sessionId: string): boolean
}

// The part of user_settings that a session start needs to read and to remember.
export type SelectionSettings = {
  // the one-way choice (user_settings.direction)
  sourceLang: string
  targetLang: string
  // the last mode of the open-session page and the languages of the conversation (user_settings, v2.0.0)
  sessionMode: 'one_way' | 'conversation'
  conversationLanguages: string[]
  deviceName: string | null
  hostApi: string | null
  measurementMode: boolean
}

export interface SettingsPort {
  // null = the settings could not be read
  load(): Promise<SelectionSettings | null>
  // true = saved
  saveSelection(selection: Omit<SelectionSettings, 'measurementMode'>): Promise<boolean>
}

// The interface language (U-007a Q2): Main holds it in the translator; manage_settings_ui sets it from the saved settings or the choice.
export interface LanguagePort {
  set(language: string): void
}

export interface MachinePort {
  // true = the machine profile is in place and the engine applied it
  ensureProfile(): Promise<boolean>
}

// --- Native dialogs (api_contract cross_cutting.native_dialogs, form `js_bridge`). Present only when the page runs inside
// the application window (desktop mode); in a browser there is no bridge and nothing here is used. ---

// The channel to the bridge the application window opens (window.pywebview.api). `call` answers like a network call, so
// the same four-step classification applies: a label 200 with the result, a label 500 with the bridge's error body, or
// "unreachable" when there is no bridge or it threw. The bridge may appear after the page loaded; `subscribe` tells when.
export interface NativeChannel {
  // true while the bridge's functions are callable now
  isAvailable(): boolean
  // listener is called once each time the bridge becomes available; returns the unsubscribe function
  subscribe(listener: () => void): () => void
  call(address: string, argument: string | null): Promise<Transport>
}

// What a dialog gave back, as the other interface workflows see it (R2: they never import native_dialogs_ui).
// `message` is the sentence to show when the dialog could not be opened; cancelling is not a failure.
export type NativePick = { kind: 'path'; path: string } | { kind: 'cancelled' } | { kind: 'failed'; message: string }

export interface NativeDialogsPort {
  // true when the application window's bridge is there (read at the moment of the call, never remembered)
  isAvailable(): boolean
  pickPackArchive(): Promise<NativePick>
  pickSavePath(suggestedName: string): Promise<NativePick>
}
