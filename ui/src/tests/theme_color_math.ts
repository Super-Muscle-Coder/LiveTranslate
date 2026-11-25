// Colour arithmetic for the theme tests (U-019 B): sRGB hex and rgb(r g b / a%) values, WCAG contrast, OKLab distance.
export type Rgb = { r: number; g: number; b: number; a: number }

export function parseColor(value: string): Rgb {
  const v = value.trim().toLowerCase()
  const hex = /^#([0-9a-f]{6}|[0-9a-f]{3})$/.exec(v)
  if (hex !== null) {
    const short = hex[1] ?? ''
    const h = short.length === 3 ? short.split('').map((c) => c + c).join('') : short
    return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16), b: parseInt(h.slice(4, 6), 16), a: 1 }
  }
  const fn = /^rgb\(\s*(\d+)\s+(\d+)\s+(\d+)\s*(?:\/\s*([\d.]+)(%?))?\s*\)$/.exec(v)
  if (fn !== null) {
    const alpha = fn[4] === undefined ? 1 : fn[5] === '%' ? Number(fn[4]) / 100 : Number(fn[4])
    return { r: Number(fn[1]), g: Number(fn[2]), b: Number(fn[3]), a: alpha }
  }
  throw new Error(`cannot read the colour "${value}"`)
}

// `top` painted over the opaque `under`.
export function over(top: string, under: string): Rgb {
  const t = parseColor(top)
  const u = parseColor(under)
  return { r: t.r * t.a + u.r * (1 - t.a), g: t.g * t.a + u.g * (1 - t.a), b: t.b * t.a + u.b * (1 - t.a), a: 1 }
}

const channel = (c: number) => {
  const s = c / 255
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
}
const luminanceOf = (c: Rgb) => 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b)

export function wcag(a: Rgb | string, b: Rgb | string): number {
  const [hi, lo] = [luminanceOf(typeof a === 'string' ? parseColor(a) : a), luminanceOf(typeof b === 'string' ? parseColor(b) : b)].sort((x, y) => y - x)
  return ((hi ?? 0) + 0.05) / ((lo ?? 0) + 0.05)
}

export function oklab(c: Rgb | string): [number, number, number] {
  const k = typeof c === 'string' ? parseColor(c) : c
  const [r, g, b] = [channel(k.r), channel(k.g), channel(k.b)] as const
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s]
}

export function deltaE(a: string, b: string): number {
  const [l1, a1, b1] = oklab(a)
  const [l2, a2, b2] = oklab(b)
  return Math.hypot(l1 - l2, a1 - a2, b1 - b2)
}
