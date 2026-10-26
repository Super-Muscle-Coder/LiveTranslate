// Plan U-003, Dieu cam 3: values the engine decides (font-size range 0.5..3.0, upload size limit, number of glossary rows)
// are not in the contract, so the interface source must not hold a copy of them. The engine answers 400 and the
// interface shows a sentence. This test walks the source of the logic and screens zones.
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
const sources = ['logic', 'screens']
  .flatMap((zone) => walk(join(SRC, zone)))
  .map((file) => ({ rel: relative(SRC, file).split(sep).join('/'), text: readFileSync(file, 'utf8') }))
  .filter((f) => !isTest(f.rel))

// Only code counts: a comment may quote the engine's range to explain why the interface does not.
const code = (text: string) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '')

describe('the interface holds no copy of an engine-decided range', () => {
  it('walks real source files', () => {
    expect(sources.length).toBeGreaterThan(30)
  })

  it('no font-size bound 0.5 or 3.0 in the logic or screens code', () => {
    const hits = sources.filter((f) => /(^|[^.\w])(0\.5|3\.0)(?![\w.])/.test(code(f.text))).map((f) => f.rel)
    expect(hits).toEqual([])
  })

  it('no min / max / clamp of the font scale', () => {
    const hits = sources
      .filter((f) => /(fontScale|font_scale|FontScale)[\s\S]{0,60}\b(min|max)\b|Math\.(min|max)\([^)]*(fontScale|font_scale)/.test(code(f.text)))
      .map((f) => f.rel)
    expect(hits).toEqual([])
  })

  it('no upload size limit or glossary row limit in the code', () => {
    const hits = sources
      .filter((f) => /(max|limit)[A-Za-z]*(Mb|MB|Bytes|Rows|Entries|Terms)\b|upload_max|MAX_(ROWS|ENTRIES|UPLOAD)/.test(code(f.text)))
      .map((f) => f.rel)
    expect(hits).toEqual([])
  })
})
