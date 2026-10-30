// createFileDownloader: fetch -> Blob -> a temporary link. Plan U-004 G3.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createFileDownloader } from '../adapters'
import { SCAFFOLD_UI_CONFIGS as CFG } from '../configs'

const API = 'http://127.0.0.1:50123'
const TOKEN = 'tok_abcdefgh'

let fetchMock: ReturnType<typeof vi.fn>
let clicks: Array<{ href: string; download: string }>
let created: string[]
let revoked: string[]

beforeEach(() => {
  clicks = []
  created = []
  revoked = []
  fetchMock = vi.fn()
  vi.stubGlobal('fetch', fetchMock)
  URL.createObjectURL = (blob: Blob | MediaSource) => {
    const url = `blob:fake/${created.length}-${blob instanceof Blob ? blob.size : 0}`
    created.push(url)
    return url
  }
  URL.revokeObjectURL = (url: string) => {
    revoked.push(url)
  }
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    clicks.push({ href: this.href, download: this.download })
  })
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const response = (status: number, body: BodyInit | null) => new Response(body, { status })
const options = { query: { file_name: 'd.zip' }, fileName: 'd.zip', timeoutMs: 5000 }

describe('createFileDownloader', () => {
  it('asks for the path with the query and the token in the query string; no cookies, no referrer', async () => {
    fetchMock.mockResolvedValue(response(200, 'PK'))
    await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    const [url, init] = fetchMock.mock.calls[0] as [URL, RequestInit]
    expect(url.pathname).toBe('/diagnostics/download')
    expect(url.searchParams.get('file_name')).toBe('d.zip')
    expect(url.searchParams.get('token')).toBe(TOKEN)
    expect(init).toMatchObject({ method: 'GET', credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store' })
  })

  it('label 200 saves the bytes through one temporary link named after the file, then removes the link and the object URL', async () => {
    fetchMock.mockResolvedValue(response(200, 'PKzipbytes'))
    const result = await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    expect(result).toEqual({ kind: 'saved' })
    expect(clicks).toHaveLength(1)
    expect(clicks[0]?.download).toBe('d.zip')
    expect(clicks[0]?.href).toBe(created[0])
    expect(revoked).toEqual(created)
    expect(document.querySelector('a[download]')).toBeNull()
  })

  it('the link points at a blob, never at the engine address (so the token is not in the page)', async () => {
    fetchMock.mockResolvedValue(response(200, 'PK'))
    await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    expect(clicks[0]?.href.startsWith('blob:')).toBe(true)
    expect(clicks[0]?.href).not.toContain(TOKEN)
    expect(clicks[0]?.href).not.toContain('127.0.0.1')
  })

  it('an error label saves NO file and hands the parsed JSON error body back', async () => {
    const body = { code: 'ERR_NOT_FOUND', message: 'gone', details: null }
    fetchMock.mockResolvedValue(response(404, JSON.stringify(body)))
    const result = await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    expect(result).toEqual({ kind: 'response', label: 404, body })
    expect(created).toEqual([])
    expect(clicks).toEqual([])
  })

  it('an error answer that is not JSON still saves nothing', async () => {
    fetchMock.mockResolvedValue(response(500, '<html>oops</html>'))
    const result = await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    expect(result).toEqual({ kind: 'response', label: 500, body: null })
    expect(clicks).toEqual([])
  })

  it('a network failure reports only the error class name, never its message (which can hold the URL and the token)', async () => {
    const error = new TypeError(`Failed to fetch ${API}/diagnostics/download?token=${TOKEN}`)
    fetchMock.mockRejectedValue(error)
    const result = await createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', options)
    expect(result).toEqual({ kind: 'unreachable', reason: 'TypeError' })
    expect(JSON.stringify(result)).not.toContain(TOKEN)
    expect(clicks).toEqual([])
  })

  it('gives up after the timeout', async () => {
    vi.useFakeTimers()
    try {
      fetchMock.mockImplementation(
        (_url: URL, init: RequestInit) =>
          new Promise((_resolve, reject) => {
            init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))
          }),
      )
      const pending = createFileDownloader(API, TOKEN, CFG).fetchAndSave('/diagnostics/download', { ...options, timeoutMs: 1000 })
      await vi.advanceTimersByTimeAsync(1001)
      expect(await pending).toEqual({ kind: 'unreachable', reason: 'AbortError' })
    } finally {
      vi.useRealTimers()
    }
  })

  it('writes nothing to the console', async () => {
    const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((m) => vi.spyOn(console, m).mockImplementation(() => undefined))
    fetchMock.mockRejectedValueOnce(new TypeError('x'))
    fetchMock.mockResolvedValueOnce(response(200, 'PK'))
    const d = createFileDownloader(API, TOKEN, CFG)
    await d.fetchAndSave('/diagnostics/download', options)
    await d.fetchAndSave('/diagnostics/download', options)
    for (const spy of spies) expect(spy).not.toHaveBeenCalled()
  })
})
