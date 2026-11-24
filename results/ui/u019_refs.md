# U-019 A — Light-background references (measured)

Date 24/11/2026. Method as U-017 (`u017_refs.md`), but in the built-in browser pane: viewport 1366x768, `prefers-color-scheme: light` emulated, a script reads the **computed** background, border, box-shadow and text colour of every visible element (>= 40x20 px) in the first screen, weighted by on-screen area. Colours converted to OKLCH (L lightness, C chroma, h hue). Measured only; no brand identity copied. The U-017 script was not kept in the repo, so this one was rewritten (same fields).

**Limits.** (1) Public web pages only (docs and reading sites), not desktop apps. (2) First screen only, so surface steps are those above the fold; shadows below the fold (cards) are not seen. (3) Page area counts nested elements, so large numbers mean "covers a lot". (4) Tailwind's docs first screen is a plain white page (neutral, no blue surfaces) and is kept only as the "no steps at all" extreme. (5) Dark hero blocks (GitHub footer-like block, MDN banner, Tailwind code block) are skipped in the conclusions.

## Surface ladders (opaque, light to dark by area share)

| Product | Surfaces by area (hex, OKLCH L/C/h) | Text | Accent |
|---|---|---|---|
| Microsoft Learn | `#fafafa` .985/0/- (page) · `#f2f2f2` .961 (sidebar/blocks) · `#ffffff` 1.0 (cards) · `#ebebeb` .940 | `#161616` L .20 · `#505050` L .43 | `#0f6cbd` L .526 C .149 h 252 (link, outline) |
| GitHub (light) | `#f6f8fa` .978/.003/248 (page, bluish) · `#ffffff` 1.0 (blocks) · `#ddf4ff` .954/.028/228 (info) | `#1f2328` L .254 C .011 h 254 | `#0969da` L .540 C .191 h 257 |
| MDN | `#f7f7f8` .976/.001/286 (page) · `#ffffff` 1.0 · `#edeef0` .949 (code, sidebar) · `#ecf4fe` .964/.016/254 | `#000000` · link `#044c9f` L .43 C .149 h 257 | `#01009b` L .312 C .216 h 264 (deep navy-blue block, area 54k) |
| Stripe docs | `#ffffff` 1.0 (page, 1782k) · `#f7fafc` .983/.004/236 · `#f4f7fa` .975/.005/248 | `#3c4257` L .382 C .037 h 272 (blue-grey ink) · `#50617a` L .488 | `#5469d4` L .56 C .165 h 272 |
| react.dev | `#f6f7f9` .976/.003/265 (page) · `#ffffff` 1.0 (cards) · `#e6f7ff` .966/.021/228 | `#23272f` L .272 C .016 h 264 · `#404756` L .398 | `#087ea4` L .555 C .107 h 228 |
| Tailwind docs | `#ffffff` 1.0 only | `#1b010c` (near-black) | — |

## Borders and shadows

- **Borders** are always neutral blue-grey and about L .85-.90: GitHub `#d1d9e0`, Stripe `#e3e8ee` / `#d4dee9`, Learn `#d1d1d1` / `#e6e6e6`, MDN `#c3c7cb`. None uses an alpha border; none is darker than L .78.
- **Shadows**: first screens carry almost none. GitHub `rgba(31,35,40,.04) 0 1px 0` (a hairline), Learn uses `rgba(0,0,0,.13) 0 6.4px 14.4px, rgba(0,0,0,.11) 0 1.2px 3.6px` on floating cards (from the dark capture in `u017_refs.md`, same product). Stripe and react.dev draw edges as `0 0 0 1px` rings or `inset 0 -1px 0`. So light products separate surfaces by **page tint vs white + a 1px border**, with shadows only for floating things.
- **Saturation**: surfaces C .000-.005 (practically neutral); only accents/links carry chroma (C .11-.19, L .43-.56). The ink is a **tinted dark** (C .011-.037, L .20-.38, hue 254-272), never pure black except MDN.

## What this means for the tuner starting point (light mode)

1. Steps go **page (slightly tinted) -> white**: page L .975-.985, cards 1.0. Our ivory page should be about L .955-.97 so the white stays visible as a step; the whole ladder spans only ~.03-.05 L, with a border carrying the rest.
2. Ink = navy at L ~.25-.30, C .03-.06 (Stripe .038, GitHub .011). Muted ink L ~.40-.49.
3. Accent (lapis) L .50-.56 is the norm for light products; C .11-.19. Our brand lapis `#26619C` (L ~.50) sits in that band.
4. Border = ink at alpha ~.12-.18 (effective L ~.85-.90), no stronger; control outlines (3:1) must be stronger than the references' frame borders.
5. Shadows: soft, navy-tinted, 2-3 layers, low alpha (.04-.13). Large blocks only.
6. Dark-side reference (U-017): unchanged, see `u017_refs.md`.
