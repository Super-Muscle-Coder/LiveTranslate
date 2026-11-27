// U-024: the browser tab icon. index.html declares it, the file is in public/ (vite copies it to dist/ as is), nothing comes from a CDN.
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const ROOT = process.cwd()
const html = readFileSync(join(ROOT, 'index.html'), 'utf8')

describe('U-024 tab icon of the web build', () => {
  const link = /<link[^>]*rel="icon"[^>]*>/.exec(html)?.[0] ?? ''

  it('index.html declares an icon link', () => {
    expect(link).not.toBe('')
  })

  it('the icon is a local file that exists in public/', () => {
    const href = /href="([^"]+)"/.exec(link)?.[1] ?? ''
    expect(href).not.toMatch(/^[a-z]+:\/\//i)
    expect(href.startsWith('//')).toBe(false)
    const name = href.replace(/^\.?\//, '')
    expect(existsSync(join(ROOT, 'public', name)), name).toBe(true)
  })

  it('the .ico file has the ICO header and several sizes', () => {
    const bytes = readFileSync(join(ROOT, 'public', 'favicon.ico'))
    expect([bytes[0], bytes[1], bytes[2], bytes[3]]).toEqual([0, 0, 1, 0])
    expect(bytes.readUInt16LE(4)).toBeGreaterThanOrEqual(3)
  })
})
