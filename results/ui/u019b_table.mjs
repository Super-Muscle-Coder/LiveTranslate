// U-019 B: prints the contrast and OKLab tables of the report from ui/src/kit/tokens/tokens.css (hex tokens of each mode).
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
const css = readFileSync(resolve(import.meta.dirname, '../../ui/src/kit/tokens/tokens.css'), 'utf8')
const part = (from, to) => css.slice(css.indexOf(from), css.indexOf(to))
const decls = (text) => Object.fromEntries([...text.matchAll(/(--[a-z0-9-]+):\s*([^;]+);/g)].map((x) => [x[1], x[2].trim()]))
const dark = decls(part('/* ---- colours, dark set', '/* ---- colours, light set'))
const light = { ...dark, ...decls(part('/* ---- colours, light set', '/* ---- derived')) }
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
const ch = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const lum = (h) => { const [r, g, b] = rgb(h).map(ch); return 0.2126 * r + 0.7152 * g + 0.0722 * b }
const cr = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05) }
const lab = (h) => { const [r, g, b] = rgb(h).map(ch); const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b); return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s] }
const dE = (a, b) => Math.hypot(...lab(a).map((v, i) => v - lab(b)[i]))
const full = (h) => (h.length === 4 ? '#' + [...h.slice(1)].map((c) => c + c).join('') : h)
for (const [name, t] of [['light', light], ['dark', dark]]) {
  console.log(`\n## ${name}`)
  const pairs = [
    ['text / surface', 'text', 'surface'], ['text / card', 'text', 'surface-card'], ['text-muted / card', 'text-muted', 'surface-card'], ['text-dim / card', 'text-dim', 'surface-card'],
    ['accent-text / card', 'accent-text', 'surface-card'], ['on-accent / accent', 'on-accent', 'accent'], ['on-accent / accent-hover', 'on-accent', 'accent-hover'],
    ['info / card', 'text-info', 'surface-card'], ['ok / card', 'text-ok', 'surface-card'], ['warning / card', 'text-warning', 'surface-card'], ['danger / card', 'text-danger', 'surface-card'],
    ['subtitle-text / top', 'subtitle-text', 'subtitle-top'], ['subtitle-text / bottom', 'subtitle-text', 'subtitle-bottom'], ['subtitle-muted / bottom', 'subtitle-muted', 'subtitle-bottom'],
    ['lang-0 / frame bottom', 'lang-0', 'subtitle-bottom'], ['lang-1 / frame bottom', 'lang-1', 'subtitle-bottom'], ['lang-2 / frame bottom', 'lang-2', 'subtitle-bottom'], ['lang-3 / frame bottom', 'lang-3', 'subtitle-bottom'],
    ['lang-0 / card', 'lang-0', 'surface-card'], ['lang-1 / card', 'lang-1', 'surface-card'], ['lang-2 / card', 'lang-2', 'surface-card'], ['lang-3 / card', 'lang-3', 'surface-card'],
  ]
  for (const [label, a, b] of pairs) console.log(`| ${label} | ${full(t['--color-' + a])} on ${full(t['--color-' + b])} | ${cr(full(t['--color-' + a]), full(t['--color-' + b])).toFixed(2)} |`)
  const langs = [0, 1, 2, 3].map((i) => full(t[`--color-lang-${i}`]))
  const ds = []
  for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) ds.push([`${i}-${j}`, dE(langs[i], langs[j])])
  console.log('ΔE OKLab:', ds.map(([p, d]) => `${p}=${d.toFixed(3)}`).join(' '), '| min', Math.min(...ds.map((d) => d[1])).toFixed(3))
}
