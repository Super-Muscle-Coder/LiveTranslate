// U-017: colours live in tokens.css only. No component style (`*.module.css`) and no global style may hold a raw colour: a hex value,
// rgb()/rgba()/hsl()/oklch()-style functions or color-mix(). Components name a role token (var(--color-...), var(--rim-...), var(--shadow-frame)).
// stylelint says the same (npm run lint:style); this test keeps it in the suite, and it proves it can fail (see "bites").
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC } from './css_support'

// [UI-ONLY] named configuration of this test
const TOKENS_FILE = join('kit', 'tokens', 'tokens.css')
const COLOR_FUNCTIONS = /\b(?:rgb|rgba|hsl|hsla|hwb|lab|lch|oklab|oklch|color|color-mix)\(/g
const HEX_COLOR = /#[0-9a-fA-F]{3,8}\b/g

export function rawColors(css: string): string[] {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, '')
  return [...(clean.match(HEX_COLOR) ?? []), ...(clean.match(COLOR_FUNCTIONS) ?? [])]
}

function styleFiles(dir: string): string[] {
  const out: string[] = []
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) out.push(...styleFiles(full))
    else if (name.endsWith('.css')) out.push(full)
  }
  return out
}

describe('no raw colour outside tokens.css', () => {
  const files = styleFiles(SRC).filter((f) => relative(SRC, f) !== TOKENS_FILE)

  it('finds the component and global style files (the test would be empty otherwise)', () => {
    expect(files.length).toBeGreaterThan(40)
    expect(files.some((f) => f.endsWith('global.css'))).toBe(true)
    expect(files.some((f) => f.endsWith('Card.module.css'))).toBe(true)
  })

  it.each(files.map((f) => [relative(SRC, f), f] as const))('%s holds no hex, rgb() or other colour function', (_name, file) => {
    expect(rawColors(readFileSync(file, 'utf8'))).toEqual([])
  })

  it('tokens.css is where the colours are (so the scan above has something to forbid)', () => {
    expect(rawColors(readFileSync(join(SRC, TOKENS_FILE), 'utf8')).length).toBeGreaterThan(50)
  })

  describe('bites', () => {
    it('flags a hex colour', () => {
      expect(rawColors('.a { color: #fff; }')).toEqual(['#fff'])
      expect(rawColors('.a { border-color: #1b273a; }')).toEqual(['#1b273a'])
    })
    it('flags rgb(), rgba() and the other colour functions', () => {
      expect(rawColors('.a { color: rgb(1 2 3); }')).toHaveLength(1)
      expect(rawColors('.a { box-shadow: 0 0 1px rgba(0, 0, 0, 0.5); }')).toHaveLength(1)
      expect(rawColors('.a { color: oklch(0.7 0.1 250); }')).toHaveLength(1)
      expect(rawColors('.a { color: color-mix(in srgb, red, blue); }')).toHaveLength(1)
    })
    it('does not flag role tokens, nor a colour that is only in a comment', () => {
      expect(rawColors('.a { color: var(--color-text); background: var(--rim-strong); } /* was #fff */')).toEqual([])
    })
    it('a style file with one raw colour added would fail the scan', () => {
      const card = readFileSync(join(SRC, 'kit', 'components', 'Card', 'Card.module.css'), 'utf8')
      expect(rawColors(card)).toEqual([])
      expect(rawColors(`${card}\n.x { color: #abc; }\n`)).toEqual(['#abc'])
    })
  })
})
