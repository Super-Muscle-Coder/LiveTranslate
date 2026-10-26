// U-003: the platform resources added for the packs screen: multipart upload with progress, "tab visible again", and the
// in-memory signal between workflows.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createSignal, createUploadClient, createVisibilitySource } from '../adapters'
import { SCAFFOLD_UI_CONFIGS as CFG } from '../configs'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const BASE = 'http://127.0.0.1:54321'

afterEach(() => {
  vi.unstubAllGlobals()
})

// A request object the test drives by hand, with the event surface the adapter uses.
class FakeXhr {
  static last: FakeXhr | null = null
  method = ''
  url = ''
  headers: Record<string, string> = {}
  timeout = 0
  status = 0
  responseText = ''
  body: FormData | null = null
  upload: { onprogress: ((e: { lengthComputable: boolean; loaded: number; total: number }) => void) | null; onload: (() => void) | null } = {
    onprogress: null,
    onload: null,
  }
  onload: (() => void) | null = null
  onerror: (() => void) | null = null
  ontimeout: (() => void) | null = null
  onabort: (() => void) | null = null
  constructor() {
    FakeXhr.last = this
  }
  open(method: string, url: string) {
    this.method = method
    this.url = url
  }
  setRequestHeader(name: string, value: string) {
    this.headers[name] = value
  }
  send(body: FormData) {
    this.body = body
  }
}

function start() {
  vi.stubGlobal('XMLHttpRequest', FakeXhr)
  const events: string[] = []
  const pending = createUploadClient(BASE, TOKEN, CFG).send('/packs/upload', {
    fields: { file_name: 'p.zip' },
    file: { part: 'content', content: new Blob(['abc']), fileName: 'p.zip' },
    timeoutMs: 600000,
    onProgress: (a, b) => events.push(`p${a}/${b}`),
    onSent: () => events.push('sent'),
  })
  const xhr = FakeXhr.last as FakeXhr
  return { pending, xhr, events }
}

describe('createUploadClient', () => {
  it('POSTs multipart to the path with the token in the header only, never in the URL; the long timeout is set', () => {
    const { xhr } = start()
    expect(xhr.method).toBe('POST')
    expect(xhr.url).toBe(`${BASE}/packs/upload`)
    expect(xhr.url).not.toContain(TOKEN)
    expect(xhr.headers).toEqual({ 'X-LT-Token': TOKEN })
    expect(xhr.timeout).toBe(600000)
    expect(xhr.body).toBeInstanceOf(FormData)
  })

  it('the form has the text part file_name and the file part content (with the original file name)', () => {
    const { xhr } = start()
    const form = xhr.body as FormData
    expect(form.get('file_name')).toBe('p.zip')
    const file = form.get('content') as File
    expect(file).toBeInstanceOf(Blob)
    expect(file.name).toBe('p.zip')
    expect([...form.keys()].sort()).toEqual(['content', 'file_name'])
  })

  it('reports progress only when the length is known, then "all sent"', () => {
    const { xhr, events } = start()
    xhr.upload.onprogress?.({ lengthComputable: true, loaded: 5, total: 10 })
    xhr.upload.onprogress?.({ lengthComputable: false, loaded: 7, total: 0 })
    xhr.upload.onload?.()
    expect(events).toEqual(['p5/10', 'sent'])
  })

  it('answers with the status and the parsed JSON body', async () => {
    const { pending, xhr } = start()
    xhr.status = 422
    xhr.responseText = '{"code":"ERR_PACK_INVALID","message":"m","details":null}'
    xhr.onload?.()
    expect(await pending).toEqual({ kind: 'response', label: 422, body: { code: 'ERR_PACK_INVALID', message: 'm', details: null } })
  })

  it('an empty or non-JSON body is null; a 200 with a JSON body is kept', async () => {
    const a = start()
    a.xhr.status = 200
    a.xhr.responseText = ''
    a.xhr.onload?.()
    expect(await a.pending).toEqual({ kind: 'response', label: 200, body: null })
    const b = start()
    b.xhr.status = 502
    b.xhr.responseText = '<html>'
    b.xhr.onload?.()
    expect(await b.pending).toEqual({ kind: 'response', label: 502, body: null })
  })

  it.each([
    ['onerror', 'NetworkError'],
    ['ontimeout', 'TimeoutError'],
    ['onabort', 'AbortError'],
  ] as const)('%s -> unreachable with only the kind of failure (no URL, no token)', async (handler, reason) => {
    const { pending, xhr } = start()
    xhr[handler]?.()
    const r = await pending
    expect(r).toEqual({ kind: 'unreachable', reason })
    expect(JSON.stringify(r)).not.toContain(TOKEN)
  })
})

describe('createSignal', () => {
  it('tells every listener, in any order; unsubscribe stops one; a listener may unsubscribe while it is told', () => {
    const signal = createSignal()
    const seen: string[] = []
    const offA = signal.subscribe(() => seen.push('a'))
    const offB = signal.subscribe(() => {
      seen.push('b')
      offB()
    })
    signal.notify()
    signal.notify()
    offA()
    signal.notify()
    expect(seen).toEqual(['a', 'b', 'a'])
  })
})

describe('createVisibilitySource', () => {
  it('tells the listener when the page fires visibilitychange, and stops after unsubscribe', () => {
    let calls = 0
    const off = createVisibilitySource().subscribe(() => {
      calls += 1
    })
    document.dispatchEvent(new Event('visibilitychange', { bubbles: true }))
    expect(calls).toBe(1)
    off()
    document.dispatchEvent(new Event('visibilitychange', { bubbles: true }))
    expect(calls).toBe(1)
  })
})
