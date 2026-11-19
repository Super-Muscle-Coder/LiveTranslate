# U-017 A2 step 9 — Real-product references (measured)

Date 19/11/2026. Method: headless Edge, window 1366×768, `prefers-color-scheme: dark` emulated over the DevTools protocol; script reads the **computed** background, border and box-shadow of every visible element (≥ 40×20 px) in the first screen, weighted by on-screen area. Screenshots: `results/ui/u017_refs/<name>.png`; raw data: `<name>.json`. Colours are converted to OKLCH (L = lightness 0–1, C = chroma, h = hue °). Measured only; no branding copied.

**Limits.** (1) Only public web pages could be captured here: GitHub, MDN, Microsoft Learn, Linear, Obsidian Help and VS Code docs. The Windows 11 Settings, Discord and VS Code desktop apps were **not** captured (no desktop screen capture in this session; the Discord home page is a marketing page, rejected). (2) These are websites, not apps: surface steps are those of the first screen. (3) Translucent colours are shown with their alpha; their effective colour depends on what is behind. (4) Page area counts every nested element, so large figures mean 'covers a lot', not exclusive pixels. (5) Linear is a landing page (dark by design) and VS Code docs / Learn contain a banner or hero image whose colours are skipped in the tables when not a UI surface.

## GitHub repository page (default dark)

URL: https://github.com/microsoft/vscode · screenshot `u017_refs/github.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(0, 0, 0)` | `#000000` | 1.00 | 0.000 | 0.000 | 0 | 2081549 |
| `rgb(13, 17, 23)` | `#0d1117` | 1.00 | 0.176 | 0.014 | 258 | 1148664 |
| `rgb(1, 4, 9)` | `#010409` | 1.00 | 0.104 | 0.019 | 248 | 136600 |
| `rgb(21, 27, 35)` | `#151b23` | 1.00 | 0.220 | 0.018 | 256 | 48816 |
| `rgb(33, 40, 48)` | `#212830` | 1.00 | 0.274 | 0.018 | 252 | 12310 |
| `rgba(56, 139, 253, 0.1)` | `#388bfd` | 0.10 | 0.646 | 0.188 | 257 | 10549 |
| `rgb(35, 134, 54)` | `#238636` | 1.00 | 0.546 | 0.147 | 146 | 3422 |

Opaque surface ladder (dark→light, top 10 by area): #000000 → #010409 → #0d1117 → #151b23 → #212830 → #238636. L steps between neighbours: [0.104, 0.072, 0.044, 0.054, 0.273].

Borders (computed, count): `rgb(61, 68, 77)` ×55; `rgba(0, 0, 0, 0)` ×40; `rgb(25, 31, 27)` ×13; `rgba(61, 68, 77, 0.7)` ×5; `rgb(53, 61, 55)` ×4; `rgba(255, 255, 255, 0.15)` ×4

Box-shadows (count): `rgba(0, 0, 0, 0) 0px 0px 0px 0px` ×4; `rgb(61, 68, 77) 0px -1px 0px 0px inset` ×1; `rgba(61, 68, 77, 0.7) 0px -1px 0px 0px inset` ×1


## MDN Web Docs (dark)

URL: https://developer.mozilla.org/en-US/docs/Web/CSS/color · screenshot `u017_refs/mdn.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(33, 36, 38)` | `#212426` | 1.00 | 0.258 | 0.006 | 237 | 240478 |
| `rgb(24, 25, 27)` | `#18191b` | 1.00 | 0.213 | 0.004 | 264 | 89166 |
| `oklch(0.25 0.065 155)` | `#002a13` | 1.00 | 0.251 | 0.063 | 154 | 53760 |
| `rgb(45, 48, 52)` | `#2d3034` | 1.00 | 0.308 | 0.008 | 256 | 15360 |
| `rgb(7, 36, 70)` | `#072446` | 1.00 | 0.261 | 0.072 | 255 | 8300 |
| `rgb(15, 122, 52)` | `#0f7a34` | 1.00 | 0.508 | 0.139 | 149 | 3114 |

Opaque surface ladder (dark→light, top 10 by area): #18191b → #002a13 → #212426 → #072446 → #2d3034 → #0f7a34. L steps between neighbours: [0.038, 0.007, 0.003, 0.047, 0.2].

Borders (computed, count): `rgba(0, 0, 0, 0)` ×24; `oklch(0.364 0.1 155)` ×4; `rgb(81, 86, 93)` ×3; `rgb(10, 93, 189)` ×1

Box-shadows (count): `rgb(81, 86, 93) -2px 0px 0px 0px` ×8; `rgb(10, 93, 189) -2px 0px 0px 0px` ×1


## Microsoft Learn (dark)

URL: https://learn.microsoft.com/en-us/windows/apps/design/style/color · screenshot `u017_refs/learn.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(31, 31, 31)` | `#1f1f1f` | 1.00 | 0.239 | 0.000 | 90 | 1145107 |
| `rgb(41, 41, 41)` | `#292929` | 1.00 | 0.281 | 0.000 | 90 | 670176 |
| `rgb(1, 1, 28)` | `#01011c` | 1.00 | 0.111 | 0.065 | 269 | 202168 |
| `rgb(36, 36, 36)` | `#242424` | 1.00 | 0.260 | 0.000 | 90 | 109280 |
| `rgb(5, 75, 22)` | `#054b16` | 1.00 | 0.361 | 0.106 | 146 | 92192 |
| `rgb(23, 23, 23)` | `#171717` | 1.00 | 0.205 | 0.000 | 90 | 16200 |
| `rgb(51, 51, 51)` | `#333333` | 1.00 | 0.321 | 0.000 | 90 | 6825 |
| `rgb(117, 182, 231)` | `#75b6e7` | 1.00 | 0.751 | 0.097 | 242 | 2897 |

Opaque surface ladder (dark→light, top 10 by area): #01011c → #171717 → #1f1f1f → #242424 → #292929 → #333333 → #054b16 → #75b6e7. L steps between neighbours: [0.094, 0.035, 0.021, 0.021, 0.04, 0.04, 0.391].

Borders (computed, count): `rgba(0, 0, 0, 0)` ×50; `rgb(199, 199, 199)` ×12; `rgb(64, 64, 64)` ×9; `rgb(117, 182, 231)` ×8; `rgb(210, 210, 210)` ×7; `rgb(209, 209, 209)` ×4

Box-shadows (count): `rgba(0, 0, 0, 0.13) 0px 6.4px 14.4px 0px, rgba(0, 0, 0, 0.11) 0px 1.2px 3.6px 0px` ×1


## Linear home page (dark by default)

URL: https://linear.app/ · screenshot `u017_refs/linear.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(8, 9, 10)` | `#08090a` | 1.00 | 0.139 | 0.003 | 246 | 2098176 |
| `rgb(9, 10, 11)` | `#090a0b` | 1.00 | 0.144 | 0.003 | 247 | 950400 |
| `rgb(16, 17, 18)` | `#101112` | 1.00 | 0.177 | 0.003 | 248 | 950400 |
| `rgba(255, 255, 255, 0.01)` | `#ffffff` | 0.01 | 1.000 | 0.000 | 90 | 754688 |
| `rgb(94, 106, 210)` | `#5e6ad2` | 1.00 | 0.567 | 0.159 | 275 | 43712 |
| `rgba(255, 255, 255, 0.05)` | `#ffffff` | 0.05 | 1.000 | 0.000 | 90 | 2526 |
| `rgb(229, 229, 230)` | `#e5e5e6` | 1.00 | 0.922 | 0.001 | 286 | 2334 |
| `rgba(255, 255, 255, 0.02)` | `#ffffff` | 0.02 | 1.000 | 0.000 | 90 | 1708 |

Opaque surface ladder (dark→light, top 10 by area): #08090a → #090a0b → #101112 → #5e6ad2 → #e5e5e6. L steps between neighbours: [0.005, 0.033, 0.39, 0.355].

Borders (computed, count): `rgba(255, 255, 255, 0.08)` ×25; `rgba(255, 255, 255, 0.05)` ×5; `rgb(229, 229, 230)` ×4

Box-shadows (count): `rgba(0, 0, 0, 0) 0px 8px 2px 0px, rgba(0, 0, 0, 0.01) 0px 5px 2px 0px, rgba(0, 0, 0, 0.04) 0px 3px 2px 0px, rg` ×1; `rgba(0, 0, 0, 0.2) 0px 0px 0px 2px` ×1; `rgba(255, 255, 255, 0.05) 0px 0px 0px 1px inset` ×1


## Obsidian Help (dark)

URL: https://help.obsidian.md/ · screenshot `u017_refs/obsidian.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(16, 16, 16)` | `#101010` | 1.00 | 0.173 | 0.000 | 90 | 1331952 |
| `rgb(51, 51, 51)` | `#333333` | 1.00 | 0.321 | 0.000 | 90 | 8972 |
| `rgb(46, 46, 46)` | `#2e2e2e` | 1.00 | 0.301 | 0.000 | 90 | 7872 |

Opaque surface ladder (dark→light, top 10 by area): #101010 → #2e2e2e → #333333. L steps between neighbours: [0.128, 0.02].

Borders (computed, count): `rgb(51, 51, 51)` ×9; `oklch(0.999994 0.0000497986 none / 0.12)` ×1

Box-shadows (count): `rgb(51, 51, 51) 0px 0px 0px 1px inset` ×1; `rgba(255, 255, 255, 0.09) 0px 0.5px 0.5px 0.5px inset, rgba(0, 0, 0, 0.15) 0px 2px 4px 0px, rgba(0, 0, 0, 0.1)` ×1


## VS Code docs (dark)

URL: https://code.visualstudio.com/docs · screenshot `u017_refs/vscodedocs.png`

| Surface (computed bg) | hex | alpha | OKLCH L | C | h° | area px (weighted) |
|---|---|---|---|---|---|---|
| `rgb(13, 16, 20)` | `#0d1014` | 1.00 | 0.172 | 0.010 | 256 | 1263477 |
| `rgba(255, 255, 255, 0.04)` | `#ffffff` | 0.04 | 1.000 | 0.000 | 90 | 572694 |
| `color(srgb 0.0509804 0.0627451 0.0784314 /` | `#0d1014` | 0.88 | 0.172 | 0.010 | 256 | 137966 |
| `rgb(235, 235, 235)` | `#ebebeb` | 1.00 | 0.940 | 0.000 | 90 | 16200 |
| `rgb(0, 120, 212)` | `#0078d4` | 1.00 | 0.568 | 0.167 | 251 | 10064 |
| `rgba(255, 255, 255, 0.1)` | `#ffffff` | 0.10 | 1.000 | 0.000 | 90 | 9792 |

Opaque surface ladder (dark→light, top 10 by area): #0d1014 → #0078d4 → #ebebeb. L steps between neighbours: [0.396, 0.372].

Borders (computed, count): `rgba(255, 255, 255, 0.12)` ×55; `rgba(0, 0, 0, 0)` ×8; `rgba(255, 255, 255, 0.15)` ×8

Box-shadows (count): `rgba(31, 47, 70, 0.14) 0px 16px 42px 0px` ×3; `rgba(0, 0, 0, 0.2) 0px 10px 30px 0px` ×1; `rgba(0, 0, 0, 0.075) 0px 1px 1px 0px inset` ×1


## Automatic summary (unreliable: the "shallowest" column picks up accent buttons; use the curated section below)

| Product | deepest opaque surface | L | shallowest of the ladder | L | max chroma in the ladder | hue of the ladder |
|---|---|---|---|---|---|---|
| GitHub repository page | `#000000` | 0.000 | `#238636` | 0.546 | 0.019 | [248, 258] |
| MDN Web Docs | `#18191b` | 0.213 | `#0f7a34` | 0.508 | 0.072 | [154] |
| Microsoft Learn | `#01011c` | 0.111 | `#75b6e7` | 0.751 | 0.065 | [269] |
| Linear home page | `#08090a` | 0.139 | `#e5e5e6` | 0.922 | 0.159 | [] |
| Obsidian Help | `#101010` | 0.173 | `#333333` | 0.321 | 0.000 | [] |
| VS Code docs | `#0d1014` | 0.172 | `#ebebeb` | 0.940 | 0.167 | [251] |

## Curated depth systems (by hand from the tables above; accents, hero images and banners removed)

| Product | Surface ladder, deepest → shallowest (OKLCH) |
|---|---|
| GitHub | `#010409` L 0.104 C 0.019 → `#0d1117` L 0.176 C 0.014 → `#151b23` L 0.220 C 0.018 → `#212830` L 0.274 C 0.018 |
| MDN | `#18191b` L 0.213 C 0.004 → `#212426` L 0.258 C 0.006 → `#2d3034` L 0.308 C 0.008 |
| Microsoft Learn | `#171717` L 0.205 C 0.000 → `#1f1f1f` L 0.239 C 0.000 → `#242424` L 0.260 C 0.000 → `#292929` L 0.281 C 0.000 → `#333333` L 0.321 C 0.000 |
| Linear | `#08090a` L 0.139 C 0.003 → `#101112` L 0.177 C 0.003 |
| Obsidian | `#101010` L 0.173 C 0.000 → `#2e2e2e` L 0.301 C 0.000 |
| VS Code docs | `#0d1014` L 0.172 C 0.010 |
| **Live Translate now** | `#0f1115` L 0.177 C 0.009 → `#12151a` L 0.195 C 0.011 → `#14171c` L 0.204 C 0.011 → `#171a20` L 0.217 C 0.013 → `#1c2028` L 0.243 C 0.016 |

| Product | How edges and lines are drawn (measured) |
|---|---|
| GitHub | solid border `#3d444d` (0.384 L), also at 70 % alpha; one `inset 0 -1px 0` line under tabs; translucent white 15 % on a few controls. No drop shadows on the first screen. |
| MDN | 2px left bar via `box-shadow -2px 0 0` in `#51565d` (a tab/active marker); no other shadows. |
| Microsoft Learn | solid `#404040` borders; a **two-layer shadow** on the one floating card: `0 6.4px 14.4px rgba(0,0,0,.13)` + `0 1.2px 3.6px rgba(0,0,0,.11)`. |
| Linear | **white at 8 % and 5 % alpha** for 30 borders; `inset 0 0 0 1px rgba(255,255,255,.05)` ring; layered shadow with 4 stacked steps (opacity 0, .01, .04, ...) i.e. a smooth multi-layer shadow. |
| Obsidian | solid `#333` ring (`inset 0 0 0 1px`); a button/card shadow with three parts: top-edge highlight `inset 0 .5px .5px .5px rgba(255,255,255,.09)` + `0 2px 4px rgba(0,0,0,.15)` + a third softer one. |
| VS Code docs | white at 12 % and 15 % alpha for 63 borders; card fill `rgba(255,255,255,.04)` (a translucent white overlay raises the surface, ~ +0.04 L); shadows `0 10px 30px rgba(0,0,0,.2)` and a tinted `0 16px 42px rgba(31,47,70,.14)`. |

## What they have in common (the numbers to use)

1. **Page background is L 0.10–0.21 and almost neutral:** chroma ≤ 0.019 in every ladder (GitHub 0.014–0.019, MDN 0.004–0.008, Linear 0.003, VS Code 0.010, Learn and Obsidian 0.000). Hue, when present, is 247–258° (blue-slate). Nothing is pure black except GitHub's top strip.
2. **Steps between layers are L 0.02–0.07**, i.e. each layer is 0.02–0.05 lighter than the one below, with 3–5 layers. Ours: page 0.178 → card 0.205 (step ≈ 0.03 but, because the `card` and `raised` are the same colour, only two distinct layers exist).
3. **Lines are either a solid mid-grey ≈ L 0.37–0.42 (GitHub `#3d444d`, MDN `#51565d`, Learn `#404040`, Obsidian `#333`) or white at 5–15 % alpha (Linear 5/8 %, VS Code 12/15 %, Obsidian highlight 9 %).** Alpha-white lines are the nearest match to the owner's 'low-opacity ivory'.
4. **Raised surface via translucent white overlay** (VS Code 4 %, Linear 1–5 %) or by stepping the base lighter (GitHub, Learn, MDN).
5. **Shadows are multi-layer and low-opacity** (Learn 13 % + 11 %, Obsidian 15 % + 10 %, Linear 4 stacked steps); none uses a coloured glow. Highlights are 1px or 0.5px `inset` lines at 5–9 % white.
6. **Saturation only on accents**, not on surfaces: accent chroma 0.14–0.19 (green/blue buttons) against surface chroma ≤ 0.02.
