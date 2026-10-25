import { describe, expect, it } from 'vitest'
import { SCAFFOLD_UI_CONFIGS as CFG } from '../configs'
import { resolveLaunchValues } from '../services'
import type { HostLocation, SessionStore } from '../../../shared/resources'

const TOKEN = 'aB3_-xYz9KqLmN0pQrStUvWxYz123456'
const API = 'http://127.0.0.1:54321'

function setup(initial: Record<string, string> = {}) {
  const log: string[] = []
  const data = new Map(Object.entries(initial))
  const store: SessionStore = {
    get: (k) => data.get(k) ?? null,
    set: (k, v) => {
      log.push(`store.set:${k}`)
      data.set(k, v)
    },
  }
  const host: HostLocation = { clearFragment: () => log.push('clearFragment') }
  return { log, data, store, host }
}

const fragment = (api: string | null, token: string | null) => {
  const p = new URLSearchParams()
  if (api !== null) p.set('api', api)
  if (token !== null) p.set('token', token)
  return `#${p.toString()}`
}

describe('resolveLaunchValues', () => {
  it('reads api and token from the fragment, clears the fragment, keeps both for this tab', () => {
    const t = setup()
    const r = resolveLaunchValues(fragment(API, TOKEN), t.store, t.host, CFG)
    expect(r).toEqual({ kind: 'ok', values: { api: API, token: TOKEN }, view: null, freshClientId: true })
    expect(t.data.get(CFG.storageKeys.token)).toBe(TOKEN)
    expect(t.data.get(CFG.storageKeys.api)).toBe(API)
  })

  it('clears the fragment before it stores or returns anything', () => {
    const t = setup()
    resolveLaunchValues(fragment(API, TOKEN), t.store, t.host, CFG)
    expect(t.log[0]).toBe('clearFragment')
    expect(t.log.filter((e) => e === 'clearFragment')).toHaveLength(1)
  })

  it('accepts the engine\'s own URL encoding of the api value', () => {
    const t = setup()
    const r = resolveLaunchValues(`#api=http%3A%2F%2F127.0.0.1%3A5000&token=${TOKEN}`, t.store, t.host, CFG)
    expect(r.kind).toBe('ok')
  })

  it('accepts localhost', () => {
    const t = setup()
    expect(resolveLaunchValues(fragment('http://localhost:5173', TOKEN), t.store, t.host, CFG).kind).toBe('ok')
  })

  it('after a reload (no fragment) it uses the values kept for the tab and clears nothing', () => {
    const t = setup({ [CFG.storageKeys.api]: API, [CFG.storageKeys.token]: TOKEN })
    expect(resolveLaunchValues('', t.store, t.host, CFG)).toEqual({ kind: 'ok', values: { api: API, token: TOKEN }, view: null, freshClientId: false })
    expect(t.log).not.toContain('clearFragment')
  })

  it('nothing in the fragment and nothing stored: both names are reported', () => {
    const t = setup()
    expect(resolveLaunchValues('', t.store, t.host, CFG)).toEqual({ kind: 'missing', names: ['api', 'token'] })
  })

  it.each([
    ['missing api', fragment(null, TOKEN), ['api']],
    ['missing token', fragment(API, null), ['token']],
    ['api on another host', fragment('http://evil.example:80', TOKEN), ['api']],
    ['api over https', fragment('https://127.0.0.1:5000', TOKEN), ['api']],
    ['api with a path', fragment('http://127.0.0.1:5000/x', TOKEN), ['api']],
    ['api without port', fragment('http://127.0.0.1', TOKEN), ['api']],
    ['api looks like localhost but is not', fragment('http://localhost.evil.example:80', TOKEN), ['api']],
    ['token too short', fragment(API, 'abc'), ['token']],
    ['token with forbidden characters', fragment(API, 'abcdefgh<script>'), ['token']],
    ['unrelated fragment', '#section-2', ['api', 'token']],
  ])('%s -> missing %j, fragment still cleared, nothing stored', (_n, hash, names) => {
    const t = setup()
    expect(resolveLaunchValues(hash, t.store, t.host, CFG)).toEqual({ kind: 'missing', names })
    expect(t.log).toEqual(['clearFragment'])
  })

  it('stored values of the wrong shape are not trusted', () => {
    const t = setup({ [CFG.storageKeys.api]: 'http://evil.example:80', [CFG.storageKeys.token]: TOKEN })
    expect(resolveLaunchValues('', t.store, t.host, CFG)).toEqual({ kind: 'missing', names: ['api'] })
  })
})

describe('resolveLaunchValues: the view key and the fresh client_id (U-002 Q6)', () => {
  const withView = (view: string) => `#api=${encodeURIComponent(API)}&token=${TOKEN}&view=${view}`

  it('a fragment with view=subtitles_only opens the subtitles-only view and asks for a fresh client_id', () => {
    const t = setup({ 'lt.client_id': 'copied-from-the-opener' })
    const r = resolveLaunchValues(withView('subtitles_only'), t.store, t.host, CFG)
    expect(r).toEqual({ kind: 'ok', values: { api: API, token: TOKEN }, view: 'subtitles_only', freshClientId: true })
    expect(t.log[0]).toBe('clearFragment')
  })

  it('the view survives a reload of that tab (no fragment) and the client_id may then be reused', () => {
    const t = setup()
    resolveLaunchValues(withView('subtitles_only'), t.store, t.host, CFG)
    expect(resolveLaunchValues('', t.store, t.host, CFG)).toEqual({
      kind: 'ok',
      values: { api: API, token: TOKEN },
      view: 'subtitles_only',
      freshClientId: false,
    })
  })

  it('an unknown view value is ignored, and a fragment without view clears an earlier one', () => {
    const t = setup()
    expect(resolveLaunchValues(withView('anything-else'), t.store, t.host, CFG)).toMatchObject({ view: null })
    resolveLaunchValues(withView('subtitles_only'), t.store, t.host, CFG)
    expect(resolveLaunchValues(fragment(API, TOKEN), t.store, t.host, CFG)).toMatchObject({ view: null })
    expect(resolveLaunchValues('', t.store, t.host, CFG)).toMatchObject({ view: null })
  })
})
