// Plan U-004 L2, G3: rules about what the interface source must never contain, checked by reading the source.
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative, resolve, sep } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = resolve(import.meta.dirname, '../../..')

function walk(dir: string): string[] {
  const out: string[] = []
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) out.push(...walk(full))
    else if (/\.(ts|tsx)$/.test(name)) out.push(full)
  }
  return out
}

const isTest = (rel: string) => /(^|\/)tests\//.test(rel) || /\.test\.(ts|tsx)$/.test(rel)
const sources = walk(SRC)
  .map((file) => ({ rel: relative(SRC, file).split(sep).join('/'), text: readFileSync(file, 'utf8') }))
  .filter((f) => !isTest(f.rel))
// Only code counts: a comment may explain why the interface does not do something.
const code = (text: string) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '')

describe('the interface never asks the browser for the microphone (the engine records, not the page)', () => {
  it('walks real source files', () => {
    expect(sources.length).toBeGreaterThan(80)
  })

  it('no getUserMedia, mediaDevices, MediaRecorder or AudioContext in the source', () => {
    const hits = sources.filter((f) => /getUserMedia|mediaDevices|MediaRecorder|AudioContext|enumerateDevices/.test(code(f.text))).map((f) => f.rel)
    expect(hits).toEqual([])
  })
})

describe('the engine address is never the target of a link', () => {
  it('only the kit ExternalLink renders an <a>, and only the downloader creates one in code', () => {
    const anchors = sources.filter((f) => /<a[\s>]/.test(code(f.text))).map((f) => f.rel)
    expect(anchors).toEqual(['kit/components/ExternalLink/ExternalLink.tsx'])
    const created = sources.filter((f) => /createElement\(\s*['"]a['"]/.test(code(f.text))).map((f) => f.rel)
    expect(created).toEqual(['logic/workflows/scaffold_ui/adapters.ts'])
  })

  it('the screens never build an address themselves: no href with a template or concatenation outside the link component', () => {
    const hits = sources
      .filter((f) => f.rel.startsWith('screens/'))
      .filter((f) => /href\s*=\s*\{?\s*[`'"]?[^}\s]*\$\{|href\s*=\s*\{[^}]*\+/.test(code(f.text)))
      .map((f) => f.rel)
    expect(hits).toEqual([])
  })
})

describe('the token', () => {
  it('only the platform workflow reads it from the launch values or builds a URL with it', () => {
    const hits = sources.filter((f) => /searchParams\.set\([^)]*token/i.test(code(f.text))).map((f) => f.rel)
    expect(hits).toEqual(['logic/workflows/scaffold_ui/adapters.ts'])
  })
})
