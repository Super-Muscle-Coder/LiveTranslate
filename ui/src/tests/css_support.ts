// Small readers of the style files, for tests that check what the CSS says (not what jsdom can paint).
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

export const SRC = join(process.cwd(), 'src')

export type Block = { head: string; body: string }

// The blocks at one nesting level: `head { body }`. A body may hold more blocks (@media, @keyframes).
export function blocks(css: string): Block[] {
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

export const norm = (s: string) => s.replace(/\s+/g, ' ').trim()

export function declared(body: string): { name: string; value: string }[] {
  return body
    .split(';')
    .map((d) => d.split(':'))
    .filter((p) => p.length >= 2)
    .map(([name, ...value]) => ({ name: norm(name ?? ''), value: norm(value.join(':')) }))
}

export const readSrc = (relative: string): string => readFileSync(join(SRC, relative), 'utf8')

// The value of `property` in the rule `selector` of a style file (undefined when the rule or the property is not there).
export function ruleValue(css: string, selector: string, property: string): string | undefined {
  for (const b of blocks(css)) {
    if (norm(b.head) !== selector) continue
    const found = declared(b.body).find((d) => d.name === property)
    if (found !== undefined) return found.value
  }
  return undefined
}

// ---- design tokens: the role tokens as they resolve inside a theme scope ----

type Scope = 'root' | 'light' | 'dark' | 'system-light'

function tokenBlocks(): Record<Scope, Map<string, string>> {
  const top = blocks(readSrc('kit/tokens/tokens.css'))
  const toMap = (body: string) => new Map(declared(body).filter((d) => d.name.startsWith('--')).map((d) => [d.name, d.value] as const))
  const find = (head: string) => top.find((b) => norm(b.head) === head)
  const media = top.find((b) => b.head.startsWith('@media') && b.head.includes('prefers-color-scheme: light'))
  const systemInner = media === undefined ? undefined : blocks(media.body).find((b) => norm(b.head) === "[data-theme='system']")
  return {
    root: toMap(find(':root')?.body ?? ''),
    light: toMap(find("[data-theme='light']")?.body ?? ''),
    dark: toMap(find("[data-theme='dark']")?.body ?? ''),
    'system-light': toMap(systemInner?.body ?? ''),
  }
}

// The value of a custom property inside a theme scope: the scope's own declarations win over :root, var() chains are followed.
export function tokenValue(name: string, scope: Scope): string {
  const all = tokenBlocks()
  const lookup = (n: string): string => {
    const v = all[scope].get(n) ?? all.root.get(n)
    if (v === undefined) throw new Error(`token ${n} is not declared`)
    const m = /^var\((--[a-z0-9-]+)\)$/.exec(v)
    return m === null ? v : lookup(m[1] ?? '')
  }
  return lookup(name)
}

// `var(--x)` of a css value, resolved in a scope; a plain value is returned as it is.
export function resolveValue(value: string, scope: Scope): string {
  const m = /^var\((--[a-z0-9-]+)\)$/.exec(value)
  return m === null ? value : tokenValue(m[1] ?? '', scope)
}

export function luminance(hex: string): number {
  const h = hex.replace('#', '')
  const full = h.length === 3 ? h.split('').map((c) => c + c).join('') : h
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * (r ?? 0) + 0.7152 * (g ?? 0) + 0.0722 * (b ?? 0)
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return ((hi ?? 0) + 0.05) / ((lo ?? 0) + 0.05)
}
