// U-006c Việc 6.2: the budget of motion, read from the CSS itself.
//  - a @keyframes may change only the properties in ANIMATED_PROPERTIES (they stay on the compositor: no layout, no paint);
//  - every rule that starts an animation has a twin in the prefers-reduced-motion block of the same file that turns it off;
//  - will-change is not used (nothing is promoted to a layer by hand);
//  - no canvas and no WebGL in the sources.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'

// [UI-ONLY] named configuration of this test: the properties a keyframe may change, and the ones that may use will-change.
const ANIMATED_PROPERTIES: readonly string[] = ['transform', 'opacity']
const WILL_CHANGE_ALLOWED_IN: readonly string[] = []

const SRC = join(process.cwd(), 'src')

function filesUnder(dir: string, keep: (name: string) => boolean): string[] {
  const out: string[] = []
  for (const name of readdirSync(dir)) {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) out.push(...filesUnder(path, keep))
    else if (keep(name)) out.push(path)
  }
  return out
}

const cssFiles = filesUnder(SRC, (n) => n.endsWith('.css')).filter((f) => !f.endsWith('tokens.css'))
const sourceFiles = filesUnder(SRC, (n) => /\.(ts|tsx)$/.test(n)).filter((f) => !/[\\/]tests?[\\/]/.test(f) && !/\.test\./.test(f))

type Block = { head: string; body: string }

// The blocks at one nesting level: `head { body }`. A body may hold more blocks (@media, @keyframes).
function blocks(css: string): Block[] {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, '')
  const out: Block[] = []
  let depth = 0
  let head = ''
  let start = -1
  for (let i = 0; i < clean.length; i++) {
    const ch = clean[i]
    if (ch === '{') {
      if (depth === 0) {
        start = i + 1
        head = head.trim()
      }
      depth += 1
    } else if (ch === '}') {
      depth -= 1
      if (depth === 0) {
        out.push({ head, body: clean.slice(start, i) })
        head = ''
      }
    } else if (depth === 0) {
      head += ch
    }
  }
  return out
}

const norm = (s: string) => s.replace(/\s+/g, ' ').trim()
const declared = (body: string) =>
  body
    .split(';')
    .map((d) => d.split(':'))
    .filter((p) => p.length >= 2)
    .map(([name, ...value]) => ({ name: norm(name ?? ''), value: norm(value.join(':')) }))
const startsAnimation = (body: string) => declared(body).some((d) => (d.name === 'animation' || d.name === 'animation-name') && d.value !== 'none' && !d.value.startsWith('none '))
const REDUCE = /prefers-reduced-motion:\s*reduce/

describe('the budget of motion', () => {
  it('there are style files to read (the test is not empty)', () => {
    expect(cssFiles.length).toBeGreaterThan(20)
  })

  it('every @keyframes changes only transform and opacity', () => {
    const offenders: string[] = []
    let seen = 0
    for (const file of cssFiles) {
      for (const b of blocks(readFileSync(file, 'utf8'))) {
        if (!b.head.startsWith('@keyframes')) continue
        seen += 1
        for (const step of blocks(b.body)) {
          for (const d of declared(step.body)) {
            if (!ANIMATED_PROPERTIES.includes(d.name)) offenders.push(`${relative(SRC, file)} ${b.head} ${step.head}: ${d.name}`)
          }
        }
      }
    }
    expect(seen).toBeGreaterThanOrEqual(7) // spin, dance, wave, breath, shake, word-in, ...
    expect(offenders).toEqual([])
  })

  it('every rule that starts an animation is turned off in the prefers-reduced-motion block of its own file', () => {
    const offenders: string[] = []
    let animated = 0
    for (const file of cssFiles) {
      const top = blocks(readFileSync(file, 'utf8'))
      const reduced = top.filter((b) => b.head.startsWith('@media') && REDUCE.test(b.head)).flatMap((b) => blocks(b.body))
      for (const b of top) {
        if (b.head.startsWith('@')) continue
        if (!startsAnimation(b.body)) continue
        animated += 1
        const twin = reduced.find((r) => norm(r.head) === norm(b.head))
        const off = twin !== undefined && declared(twin.body).some((d) => d.name === 'animation' && d.value === 'none')
        if (!off) offenders.push(`${relative(SRC, file)}: ${norm(b.head)}`)
      }
    }
    expect(animated).toBeGreaterThanOrEqual(7)
    expect(offenders).toEqual([])
  })

  it('will-change is not used', () => {
    const offenders = cssFiles.filter((f) => /will-change/.test(readFileSync(f, 'utf8')) && !WILL_CHANGE_ALLOWED_IN.some((a) => f.endsWith(a)))
    expect(offenders.map((f) => relative(SRC, f))).toEqual([])
  })

  it('there is no canvas and no WebGL in the sources', () => {
    const offenders = sourceFiles.filter((f) => /<canvas|createElement\(\s*['"]canvas|getContext\(|WebGL|requestAnimationFrame\(\s*function\s+loop/i.test(readFileSync(f, 'utf8')))
    expect(offenders.map((f) => relative(SRC, f))).toEqual([])
  })

  it('the parser itself: a keyframe with box-shadow is found, a missing reduced-motion twin is found', () => {
    const css = '@keyframes bad { from { box-shadow: none; } to { box-shadow: 0 0 1px red; } } .x { animation: bad 1s; } @media (prefers-reduced-motion: reduce) { .y { animation: none; } }'
    const top = blocks(css)
    const frames = top.find((b) => b.head.startsWith('@keyframes'))
    expect(frames && blocks(frames.body).flatMap((s) => declared(s.body).map((d) => d.name))).toContain('box-shadow')
    const x = top.find((b) => b.head === '.x')
    expect(x && startsAnimation(x.body)).toBe(true)
    const reduced = top.filter((b) => REDUCE.test(b.head)).flatMap((b) => blocks(b.body))
    expect(reduced.find((r) => norm(r.head) === '.x')).toBeUndefined()
  })
})
