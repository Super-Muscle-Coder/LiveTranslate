// Test doubles and contract-shaped sample data shared by the tests of the interface workflows.
import { createTranslator } from '../i18n/translator'
import type { ResultMessages } from '../results'
import type { DownloadTransport, FileDownloader, HttpClient, NativeChannel, NativeDialogsPort, NativePick, Transport } from '../resources'

export type HttpCall = { method: string; path: string; query: Record<string, string> | null; body: unknown; timeoutMs: number }

export class FakeHttp implements HttpClient {
  readonly calls: HttpCall[] = []
  constructor(public handler: (call: HttpCall) => Transport | Promise<Transport>) {}
  async send(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    path: string,
    options: { query: Record<string, string> | null; body: unknown | null; timeoutMs: number },
  ): Promise<Transport> {
    const call: HttpCall = { method, path, query: options.query, body: options.body, timeoutMs: options.timeoutMs }
    this.calls.push(call)
    return this.handler(call)
  }
}

export type DownloadCall = { path: string; query: Record<string, string>; fileName: string; timeoutMs: number }

// A downloader that records what it was asked and "saves" a file only when the handler says 'saved'.
export class FakeDownloader implements FileDownloader {
  readonly calls: DownloadCall[] = []
  readonly saved: string[] = []
  constructor(public handler: (call: DownloadCall) => DownloadTransport | Promise<DownloadTransport> = () => ({ kind: 'saved' })) {}
  async fetchAndSave(path: string, options: { query: Record<string, string>; fileName: string; timeoutMs: number }): Promise<DownloadTransport> {
    const call: DownloadCall = { path, ...options }
    this.calls.push(call)
    const result = await this.handler(call)
    if (result.kind === 'saved') this.saved.push(options.fileName)
    return result
  }
}

// The dialogs of Windows as another workflow sees them. Default: no bridge (a browser).
export class FakeNativePort implements NativeDialogsPort {
  readonly picks: string[] = []
  constructor(
    public available = false,
    public archive: NativePick = { kind: 'cancelled' },
    public savePath: NativePick = { kind: 'cancelled' },
  ) {}
  isAvailable(): boolean {
    return this.available
  }
  async pickPackArchive(): Promise<NativePick> {
    this.picks.push('archive')
    return this.archive
  }
  async pickSavePath(suggestedName: string): Promise<NativePick> {
    this.picks.push(`save:${suggestedName}`)
    return this.savePath
  }
}

// The channel to the bridge: records every call; the handler answers like the bridge would.
export class FakeNativeChannel implements NativeChannel {
  readonly calls: { address: string; argument: string | null }[] = []
  private readonly listeners = new Set<() => void>()
  constructor(
    public available = true,
    public handler: (address: string, argument: string | null) => Transport | Promise<Transport> = () => ({ kind: 'response', label: 200, body: { path: null } }),
  ) {}
  isAvailable(): boolean {
    return this.available
  }
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }
  appear(): void {
    this.available = true
    for (const listener of [...this.listeners]) listener()
  }
  async call(address: string, argument: string | null): Promise<Transport> {
    this.calls.push({ address, argument })
    return this.handler(address, argument)
  }
}

export const ok = (body: unknown): Transport => ({ kind: 'response', label: 200, body })
export const labelled = (label: number, body: unknown): Transport => ({ kind: 'response', label, body })
export const unreachable: Transport = { kind: 'unreachable', reason: 'refused' }
export const errorBody = (code: string) => ({ code, message: 'server text', details: null })

// The tests of the workflows read Vietnamese sentences (the interface language of the test environment): text() is the real vi dictionary.
export const TEST_TRANSLATOR = createTranslator('vi')

export const MESSAGES: ResultMessages = {
  text: (key, params) => TEST_TRANSLATOR.t(key, params),
  languageName: (code) => TEST_TRANSLATOR.languageName(code),
  language: () => TEST_TRANSLATOR.language(),
  unreachable: 'MSG_UNREACHABLE',
  timedOut: 'MSG_TIMEOUT',
  guides: {
    micPermission: { title: 'GUIDE_TITLE', steps: ['GUIDE_STEP_1', 'GUIDE_STEP_2'], linkLabel: 'GUIDE_LINK', linkHref: 'ms-settings:privacy-microphone' },
  },
  errors: {
    ERR_VALIDATION: 'COMMON_ERR_VALIDATION',
    ERR_UNAUTHORIZED: 'COMMON_ERR_UNAUTHORIZED',
    ERR_NOT_FOUND: 'COMMON_ERR_NOT_FOUND',
    ERR_CONFLICT: 'COMMON_ERR_CONFLICT',
    ERR_NOT_READY: 'COMMON_ERR_NOT_READY',
    ERR_PACK_MISSING: 'COMMON_ERR_PACK_MISSING',
    ERR_PACK_INVALID: 'COMMON_ERR_PACK_INVALID',
    ERR_DEVICE_UNAVAILABLE: 'COMMON_ERR_DEVICE_UNAVAILABLE',
    ERR_DATASET_INVALID: 'COMMON_ERR_DATASET_INVALID',
    ERR_ENGINE_FAILED: 'COMMON_ERR_ENGINE_FAILED',
    ERR_INTERNAL: 'COMMON_ERR_INTERNAL',
  },
  contractViolation: 'MSG_VIOLATION',
  inputSummary: 'MSG_INPUT',
  input: {
    required: 'IN_required',
    not_integer: 'IN_not_integer',
    not_number: 'IN_not_number',
    not_date: 'IN_not_date',
    not_timestamp: 'IN_not_timestamp',
    not_in_list: 'IN_not_in_list',
    violates_type_constraint: 'IN_violates',
  },
}

// The sentence of a Configs key that the table may not have (noUncheckedIndexedAccess); a missing key shows as MISSING and fails the test.
export const sentenceOf = (key: string | undefined): string => (key === undefined ? 'MISSING' : MESSAGES.text(key as Parameters<typeof MESSAGES.text>[0]))
export const SESSION_ID = 's20261025T090000-a1b2'

export const userSettings = (over: Record<string, unknown> = {}) => ({
  ui_language: 'vi',
  direction: { source_lang: 'vi', target_lang: 'en' },
  session_mode: 'one_way',
  conversation_languages: [],
  read_language: null,
  input_device_name: null,
  input_host_api: null,
  subtitle_font_scale: 1.5,
  subtitle_theme: 'system',
  ui_theme: 'system',
  show_source_line: true,
  measurement_mode: false,
  glossary_enabled: true,
  ...over,
})

export const sessionStarted = (over: Record<string, unknown> = {}) => ({
  session_id: SESSION_ID,
  lanes: [{ lane_id: 1, source_lang: 'vi', target_langs: ['en'], pivot_used: false, ready: true }],
  active_lane_id: 1,
  partials_enabled: true,
  tier: 'minimum',
  log_path: 'logs/x.jsonl',
  log_text: false,
  ...over,
})

// A signal the test can fire by hand: `source` is what a workflow listens to, `fire()` plays the other workflow.
export function fakeSignal() {
  const listeners = new Set<() => void>()
  return {
    source: {
      subscribe: (listener: () => void) => {
        listeners.add(listener)
        return () => {
          listeners.delete(listener)
        }
      },
    },
    publisher: { notify: () => listeners.forEach((l) => l()) },
    fire: () => listeners.forEach((l) => l()),
    count: () => listeners.size,
  }
}

// The "tab is visible again" resource, fired by hand.
export const fakeVisibility = () => {
  const signal = fakeSignal()
  return { visibility: signal.source, show: signal.fire }
}

export type UploadCall = {
  path: string
  fields: Record<string, string>
  file: { part: string; content: Blob; fileName: string }
  timeoutMs: number
}

// An upload client the test drives: `progress` / `sent` call the hooks of the pending call, `finish` answers it.
export class FakeUpload {
  readonly calls: UploadCall[] = []
  private hooks: { onProgress: (a: number, b: number) => void; onSent: () => void } | null = null
  private resolver: ((t: Transport) => void) | null = null
  send(
    path: string,
    options: {
      fields: Record<string, string>
      file: { part: string; content: Blob; fileName: string }
      timeoutMs: number
      onProgress: (a: number, b: number) => void
      onSent: () => void
    },
  ): Promise<Transport> {
    this.calls.push({ path, fields: options.fields, file: options.file, timeoutMs: options.timeoutMs })
    this.hooks = { onProgress: options.onProgress, onSent: options.onSent }
    return new Promise<Transport>((resolve) => {
      this.resolver = resolve
    })
  }
  progress(sent: number, total: number): void {
    this.hooks?.onProgress(sent, total)
  }
  sent(): void {
    this.hooks?.onSent()
  }
  finish(t: Transport): void {
    this.resolver?.(t)
  }
}
