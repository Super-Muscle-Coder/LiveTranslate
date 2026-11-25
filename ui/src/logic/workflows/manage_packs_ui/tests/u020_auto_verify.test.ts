// U-020: the packs are checked once in the background after the connection; the result lives in the logic for the whole page; a pack
// operation (import, remove) never checks again by itself.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MESSAGES, ok, unreachable } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import type { HttpCall } from '../../../shared/tests/fakes'
import type { PackListView } from '../entities'
import { MANAGE_PACKS_UI_CONFIGS as CFG } from '../configs'
import { MT, VAD, build, file, checkReport, importResult, installedPack } from './support'

beforeEach(() => {
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

const text = (key: keyof typeof CFG.integrityTexts) => MESSAGES.text((CFG.integrityTexts[key]?.text ?? 'result.unreachable') as never)
const ASR = installedPack({ integrity: 'not_verified' })
const verifyCalls = (calls: HttpCall[]) => calls.filter((c) => c.path === '/packs/verify').length
const allReports = () => ok([checkReport({ pack_id: 'asr-vi' }), checkReport({ pack_id: 'vad-silero' }), checkReport({ pack_id: 'mt-envit5' })])

type Answer = ReturnType<typeof ok> | typeof unreachable
const IMPORTED = installedPack({ pack_id: 'punct-en', integrity: 'ok' })

// `imported`: the engine already holds the pack the test uploads
function handler(verify: () => Answer | Promise<Answer> = allReports, imported = false) {
  let packs = imported ? [ASR, VAD, MT, IMPORTED] : [ASR, VAD, MT]
  return (call: HttpCall) => {
    // FakeHttp awaits what the handler returns, so a promise is fine at run time
    if (call.path === '/packs/verify') return verify() as Transport
    if (call.path === '/packs/remove') {
      packs = packs.filter((p) => p.pack_id !== 'vad-silero')
      return ok({ removed: true })
    }
    return ok(packs)
  }
}
const statusOf = (v: PackListView, id: string) => v.rows.find((r) => r.packId === id)?.integrityText
const rowsOf = async (t: ReturnType<typeof build>): Promise<PackListView> => {
  const r = await t.routers.list()
  if (r.kind !== 'ok') throw new Error('list failed')
  return r.view
}

describe('the check after connecting', () => {
  it('runs once; a second call (reconnection) does not check again', async () => {
    const t = build(handler())
    await t.routers.autoVerify()
    await t.routers.autoVerify()
    expect(verifyCalls(t.http.calls)).toBe(1)
  })

  it('shows "checking" while it runs, then the result of each pack', async () => {
    const t = build(handler())
    await t.routers.list()
    const seen: PackListView[] = []
    t.routers.subscribeChecks((v) => seen.push(v))
    await t.routers.autoVerify()
    expect(seen[0]?.rows.map((r) => r.integrityText)).toEqual([text('checking'), text('checking'), text('checking')])
    expect(seen[seen.length - 1]?.rows.map((r) => r.integrityText)).toEqual([text('ok'), text('ok'), text('ok')])
  })

  it('does not wait for anything: the list can be read while it runs, and the result is kept after it ended', async () => {
    let release: () => void = () => undefined
    const t = build(handler(() => new Promise<Answer>((resolve) => (release = () => resolve(allReports())))))
    const running = t.routers.autoVerify()
    const during = await rowsOf(t)
    expect(during.rows.every((r) => r.integrityText === text('checking'))).toBe(true)
    release()
    await running
    const after = await rowsOf(t)
    expect(after.rows.every((r) => r.integrityText === text('ok'))).toBe(true)
    expect(verifyCalls(t.http.calls)).toBe(1)
  })

  it('a failure says "could not check" (not "not checked") and offers to check again', async () => {
    const t = build(handler(() => unreachable))
    await t.routers.autoVerify()
    const view = await rowsOf(t)
    expect(view.rows.every((x) => x.integrityText === text('check_failed'))).toBe(true)
    expect(view.checkFailed).toBe(true)
  })

  it('the button after a failed background check recovers it', async () => {
    let failing = true
    const t = build(handler(() => (failing ? unreachable : allReports())))
    await t.routers.autoVerify()
    failing = false
    await t.routers.verify()
    const view = await rowsOf(t)
    expect(view.checkFailed).toBe(false)
    expect(statusOf(view, 'asr-vi')).toBe(text('ok'))
  })
})

describe('after a pack operation nothing is checked by itself', () => {
  it('an imported pack is "not checked", the others keep their result, and verify is not called again', async () => {
    const t = build(handler(allReports, true))
    await t.routers.autoVerify()
    const pending = t.routers.upload(file('p.zip'))
    t.upload.finish(ok(importResult({ pack_id: 'punct-en' })))
    await pending
    const view = await rowsOf(t)
    expect(statusOf(view, 'punct-en')).toBe(text('not_verified'))
    expect(statusOf(view, 'asr-vi')).toBe(text('ok'))
    expect(verifyCalls(t.http.calls)).toBe(1)
  })

  it('a removed pack leaves the table, the others keep their result, and verify is not called again', async () => {
    const t = build(handler())
    await t.routers.list()
    await t.routers.autoVerify()
    const seen: PackListView[] = []
    t.routers.subscribeChecks((v) => seen.push(v))
    await t.routers.remove({ packId: 'vad-silero' })
    expect(seen[seen.length - 1]?.rows.map((r) => r.packId)).not.toContain('vad-silero')
    const view = await rowsOf(t)
    expect(view.rows.map((x) => x.packId)).toEqual(['asr-vi', 'mt-envit5'])
    expect(view.rows.every((x) => x.integrityText === text('ok'))).toBe(true)
    expect(verifyCalls(t.http.calls)).toBe(1)
  })

  it('a pack imported after a failed check is "not checked", not "could not check"', async () => {
    const t = build(handler(() => unreachable, true))
    await t.routers.autoVerify()
    const pending = t.routers.upload(file('p.zip'))
    t.upload.finish(ok(importResult({ pack_id: 'punct-en' })))
    await pending
    const view = await rowsOf(t)
    expect(statusOf(view, 'punct-en')).toBe(text('not_verified'))
    expect(statusOf(view, 'asr-vi')).toBe(text('check_failed'))
  })
})
