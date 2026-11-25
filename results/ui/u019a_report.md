# U-019 phase A report: two-mode tuner (light / dark), 4 brand colours

Date 24/11/2026 · lane U-019, wave 83 · contract 2.8.0 · **Stopped for the owner to tune by eye.** No `ui/src`, engine or contract change; nothing committed.

## Delivered

| File | What |
|---|---|
| `results/ui/u019_tuner/index.html` | The tuner. Static, offline (no CDN, no font loaded, no storage, no network). 4 screen tabs (Session with 3 lanes, Open session, Settings, Language packs), Dark / Light switch, sliders per mode, gold toggle, live contrast table for **both** modes at once, language-colour swatches, **Export** button (text for both modes + raw parameters) and a link with the values (`#v=`). |
| `results/ui/u019_refs.md` | Real light-background references (Microsoft Learn, GitHub, MDN, Stripe docs, react.dev, Tailwind docs). |
| `results/ui/u019_shots/` | 19 screenshots, **local only** (`*.png` is in `.gitignore`): 4 tabs x 2 modes x 2 window sizes (1366x768, 1920x1080), plus session tab with gold on in both modes, plus one full-page tuner view. Re-take with headless Edge: `index.html#shot=1&mode=light&screen=settings[&gold=1]`. |

The subtitle panel mock-ups use long sentences with punctuation that I wrote myself (vi / en / ru, two turns, one 40-word sentence); no test-set text.

## References (summary; details in `u019_refs.md`)

- Light products separate surfaces by **a faintly tinted page against pure white (L .975-.985 against 1.0) plus a 1 px border (L ~.85-.90)**; shadows only on floating things (GitHub hairline `.04`, Learn `.11-.13`).
- Surfaces are practically neutral (C <= .005). Chroma lives in the accent (L .43-.56, C .11-.19; GitHub `#0969da`, Learn `#0f6cbd`, Stripe `#5469d4`, react.dev `#087ea4`) and in a **tinted dark ink** (L .20-.38, C .01-.04, hue 254-272).
- MDN's deep navy-blue block (`#01009b`, L .31) confirms navy as an accent block on a light page works only in small areas.

## Starting points

**Dark** = U-017 final values (smoke `#0d0b09`, ladder `#111b2b / #151f2f / #1d2838 / #253041`, light core `#324869` ( ~ the U-017 `#374f74` after the lost grain; see the "Not checked" list), ivory text `#f4f0e3`, muted `#d2d0c8`), with the accent changed from pale blue to **navy `#153b73`** (on-accent text ivory). Because navy on the `#151f2f` frame is only 1.50:1, a **lapis-light edge ring** (`#769bcd` at alpha .80, 1 px) carries the 3:1 for the button, switch, slider fill and subtitle bar. Lapis-light `#8ebaf4` is the accent for text (links, disclosure titles).

**Light** = ivory page `#f3f0e6` (L .955) lightening to `#fefcf8` at the top-left corner; ladder getting lighter `#faf7ec / #fdfaf3 / #fffefb`; sidebar a little darker `#ece9de`; ink navy `#16273f`; accent lapis **`#3164a3`** (L .50; the brand `#26619C` is L .49, so the tuner starts one notch lighter: set lapis L to .49 and chroma .11 to reproduce it exactly); borders navy at alpha .15; control outline .56; shadows navy-tinted, three layers; subtitle frame near white `#ffffff -> #fcfbf8`, navy ink text, **lapis bar** at the head (U-017's dark subtitle frame is replaced by this one).

## Contrast table at the starting values (WCAG 2.1; the tuner shows all 81 rows per mode live)

Both modes: **0 failing rows**. Measured at the darkest and brightest point of the page and at the top and bottom of the subtitle frame.

| Group | Dark: lowest | Light: lowest | Need |
|---|---|---|---|
| Text on page / sidebar / frame / card | 8.13 (on light core) | 12.38 (on sidebar) | 4.5 |
| Muted text | 6.00 (on light core) | 6.64 (on sidebar) | 4.5 |
| Dim text | 5.92 (card) | 4.80 (sidebar) | 4.5 |
| Lapis text (link, disclosure) | 4.62 (lapis-light on light core) | 4.96 (on sidebar) | 4.5 |
| On-accent text on accent fill | 10.65 | 5.88 | 4.5 |
| Accent as UI (fill or edge ring) vs frame | 5.78 (ring; **fill alone 1.50, info**) | 5.62 | 3 |
| Control outline, switch off, slider rail | 3.33 | 3.44 | 3 |
| Progress track outline vs page | 4.06 | 3.23 | 3 |
| Focus ring vs page | 6.57 | 5.29 | 3 |
| Status label / icon vs card | 13.04 / 7.21 | 14.43 / 6.22 | 4.5 / 3 |
| Subtitle frame: text / speaker label | 17.19 / 10.18 | 17.49 / 7.78 | 4.5 |
| Subtitle accent bar vs frame | 6.22 | 5.83 | 3 |
| Language colours on the subtitle frame (vi, en, ru, de) | 13.33 | 9.11 | 4.5 |
| Language colours on the page (lane chips) | 6.94 | 8.26 | 4.5 |
| Language lightness gap to lapis / to navy (OKLab dL) | 0.130 / 0.550 | 0.114 / 0.114 | 0.10 |
| Surface steps page-sidebar / sidebar-frame / frame-card / card-raised | 1.14 / 1.04 / 1.11 / 1.12 | 1.07 / 1.13 / 1.03 / 1.03 | (U-017 baseline 1.08) |
| Gold detail vs page (info only) | 4.95 - 10.49 | 2.04 - 2.27 | none |

**Gold:** dark gold `#daba6b`, light gold `#cfa441`. On the light page gold is only 2:1, which is fine for a 1-2 px rule or a corner but not for anything readable. That is why it is limited to those two details.

## Language colour proposals

Blue is left to lapis and navy. Hues are orange (vi), green (en), violet-rose (ru), yellow-green (de), shared lightness and chroma per mode. The distinction from lapis and navy is by **lightness** as the plan asks: the languages are the lightest colour on dark and the middle of the ladder on light.

| | vi | en | ru | de (fourth only) |
|---|---|---|---|---|
| Dark (L .91, C .10) | `#ffd8c2` | `#99f7da` | `#fed2f3` | `#e5e899` |
| Light (L .385, C .12) | `#6e2e01` | `#09503e` | `#68255d` | `#474701` |

Honest concerns for the eye test: (1) on dark, L .91 makes the colours pastel and **vi and ru look close** (peach vs pink); lowering lightness to about .85 widens the hue gap but the gap to lapis-light drops to about 0.08 (below the 0.10 line) unless lapis-light goes down to L .72 (check that against "lapis text on light core 4.5"). (2) On light, L .385 sits between navy ink (.27) and lapis (.50), so languages are dark and low-key; they read as brownish, teal, plum, olive rather than as bright colours. A lighter L (.45) is more colourful but loses the lightness gap to lapis. This is a real trade-off, left to the owner.

## What I changed from the plan's wording

- Dark mode **fill vs frame is an info row**, not a pass/fail, because navy fill alone cannot reach 3:1 on a navy frame; the ring carries it. If the owner dislikes the ring, the only options are a lighter navy or a different frame, and the table will show which fails.
- Dark mode has no grain (removed in U-017) and no `mix-blend-mode`; the page light is one radial gradient, as before.
- The tuner is English-labelled like the U-017 tuner.

## Not checked / limits

- **Not seen by the owner yet** (this is the point of the stop). Colour choices are starting points, not decisions.
- The dark light-core value is `#324869` here against `#374f74` in U-017's final state; I parameterised the core by lightness and chroma (L .40, C .062) and did not match the exact hex. The owner can raise L to ~.425 to match it.
- Screenshots were taken with headless Edge, 1366x768 and 1920x1080 only, without browser zoom; nothing at other zoom levels and nothing in the real app (phase B).
- Contrast ratios are computed on opaque equivalents (alpha lines over the surface under them); grain is not modelled; the translucent top-edge highlights are not in the table.
- Shadows and the rim light are approximations of the CSS that phase B would write; in light mode the rim light is a flat navy border, not a gradient.
- References: public web pages only (no desktop app captured); first screen only, so shadows below the fold are not seen; Tailwind's page is plain white and says nothing about steps.
- Not measured: performance of the shadow layers on the real app (phase B must still avoid full-screen overlays with `mix-blend-mode` / `will-change`, U-017 lesson).
- "Follow Windows" is shown in the Settings mock-up as a segment only; it does not react to `prefers-color-scheme` here.
- No test suites were run: nothing under `ui/src`, `engine/` or the contract changed.

## Next (owner)

Open `results/ui/u019_tuner/index.html` in a browser, tune Dark and Light, press **Export**, and give me the text (or the link with `#v=`); decide gold on or off and the language colours. Phase B applies the values.

---

# Round 2 (25/11/2026): owner feedback applied

Owner decisions: all earlier values kept (dark final, light approved); **gold removed entirely** (4 brand colours only: button, CSS, export and table rows are gone); light-mode language colours fixed by hue; optional language bar added. Nothing under `ui/src`, `engine/` or the contract touched; nothing committed.

## Light-mode language colours: before and after

The "separate from lapis/navy by lightness" constraint is dropped in light (those rows are now info only); dark keeps it. Each language has its own lightness and chroma slider; hues avoid the blue range (lapis/navy are at ~255).

| | before (L .385 shared, C .12) | after |
|---|---|---|
| vi | `#6e2e01` brown (h 48) | `#a71533` crimson (h 18, L .47, C .19) |
| en | `#09503e` teal (h 170) | `#01602f` deep green (h 152, L .43, C .13) |
| ru | `#68255d` plum (h 335) | `#6325a5` violet (h 300, L .43, C .19) |
| de | `#474701` olive (h 110) | `#946305` amber (h 75, L .54, C .13) |

AA on the subtitle frame (top / bottom), page chips in brackets: vi 7.50 / 7.25 (6.58), en 7.73 / 7.47 (6.78), ru 8.98 / 8.68 (7.88), de 5.19 / 5.02 (4.55). All >= 4.5. First try for amber (L .58) failed AA (4.38); L .54 passes.

**Pairwise OKLab dE** (new rows in the tuner, per mode, plus "Min language dE" in each table header; target >= 0.10 in light):

| pair | before | after |
|---|---|---|
| vi-en | 0.155 | 0.270 |
| vi-ru | 0.134 | 0.233 |
| vi-de | 0.098 | **0.163 (minimum)** |
| en-ru | 0.190 | 0.291 |
| en-de | **0.079 (minimum)** | 0.178 |
| ru-de | 0.188 | 0.301 |

Minimum in light: 0.079 before (two pairs under the 0.10 target), **0.163 after**; no pair under target. The "before" values were computed from the earlier hexes (the old table had no dE row). Dark mode (unchanged, info only): vi-en 0.134, vi-ru **0.073 (minimum)**, vi-de 0.086, en-ru 0.162, en-de 0.103, ru-de 0.153; dark has no dE target in this round, but vi/ru and vi/de are the close pairs if you want the same fix there.

Light contrast table overall: **all rows pass** (0 failing).

## Language bar

New toggle **"Language bar (mode)"** in the tuner: 3 px left bar on every source and translation line in that line's language colour (source line = speaker's language). Per mode; **default on in light, off in dark**; saved in the export text and in the `#v=` link (`bar`), URL `#bar=0|1` for screenshots. It adds 12 px left padding to the lines in the mock-up, so phase B must account for the indent.

## Screenshots (local only, gitignored)

- Before (light, old colours, no bar): `results/ui/u019_shots/before/light_session_1366x768.png`, `light_session_1920x1080.png`, `light_open_1366x768.png`.
- After (light, bar on): `results/ui/u019_shots/light_*_{1366x768,1920x1080}.png` (4 tabs x 2 sizes); dark re-taken unchanged (no gold); `light_session_nobar_1366x768.png` = new colours without the bar.
- Gold screenshots deleted.

## Not checked (this round)

- Not seen by the owner; the new hues are starting points. Crimson vs the "error" status colour (h 25) in light are neighbours; the status uses an icon and left rule, but the owner should look at the Packs tab.
- Colour-vision deficiency was not simulated: green (en) vs crimson (vi) is the classic confusable pair, which is the reason for the bar as second cue. Only dE (normal vision) was measured.
- Bar tested only in the mock-up at 1366x768 and 1920x1080; wrapping with very long lines at other zoom levels not checked.
- No test suites run (no product code changed).

---

# Round 3 (25/11/2026): bar removed, light language colours pushed apart

Dark mode unchanged (re-checked: all rows pass, same values as before). Nothing under `ui/src`, `engine/` or the contract touched; nothing committed.

## 1. Language bar removed

Button, state, CSS rule, markup variables, export field and `#bar` URL switch are gone from the tuner; the 12 px indent went with it. Nothing remains of the round-2 bar.

## 2. Light-mode language colours

**Method (measured, not by eye).** For each candidate (hue, lightness) I found by bisection the **highest chroma that stays inside sRGB and keeps >= 4.5:1** on every light background that carries a language colour (subtitle frame top `#ffffff` and bottom `#fcfbf8`, page chip backgrounds `#f3f0e6` and `#fefcf8`). Then a random search (100 000 draws) over hues and lightness (L .40-.60) maximised the minimum pairwise OKLab dE. Hues stay out of the blue range (about 215-295 degrees, where navy and lapis live), with one hue per area of the wheel and a lightness spread allowed per language. The search script is not kept in the repo (scratch only); its result is in the tuner defaults.

| | round 2 (before) | round 3 (after) | hue / L / C |
|---|---|---|---|
| vi | `#a71533` crimson | `#c60583` magenta-rose | 349.8 / .546 / .226 |
| en | `#01602f` deep green | `#057c22` green | 145.2 / .511 / .158 |
| ru | `#6325a5` violet | `#8c0afa` vivid violet | 298.6 / .542 / .288 |
| de | `#946305` amber | `#763800` amber-brown | 53.5 / .416 / .105 |

(The tuner's own colour conversion rounds slightly differently from the search, which is why the shipped hexes differ from the search's last digit.)

**AA 4.5:1** (top / bottom of the subtitle frame; lane chips on the darkest page point in brackets): vi 5.60 / 5.41 (4.91), en 5.37 / 5.19 (4.71), ru 5.93 / 5.73 (5.20), de 8.99 / 8.69 (7.88). Whole light table: all rows pass.

**Pairwise OKLab dE (light):**

| pair | round 2 | round 3 |
|---|---|---|
| vi-en | 0.270 | 0.377 |
| vi-ru | 0.233 | 0.229 |
| vi-de | 0.163 (min) | 0.241 |
| en-ru | 0.291 | 0.435 |
| en-de | 0.178 | **0.215 (min)** |
| ru-de | 0.301 | 0.368 |

Minimum **0.163 -> 0.215; the 0.18 target is met**, with every pair above it. vi-ru is a hair lower than before (0.233 -> 0.229) because vi moved next to violet on the wheel; it is still the second-smallest margin.

**vi versus the error status colour.** Error icon / rule in light is `#9a3130` (hue 25, L .47). Round 2's crimson vi was at dE 0.05 from it (nearly the same colour, as the owner suspected). Round 3's vi `#c60583` is at **dE 0.159** (the search required >= 0.15). The hue moved from 18 to about 350, i.e. from red to magenta-rose. The Packs-tab screenshots (`light_packs_*`) show the "Damaged" chip and error banner next to nothing in the language colours, but the tuner's Open-session tab places a red error banner above language chips; look at that one too.

**Which constraint binds.** Maximum dE was not blocked by the gamut for the vivid hues (violet is at the sRGB edge, C .288 at L .54). AA binds the yellow-orange family: at L <= ~.55 an amber cannot reach C .13 without failing 4.5:1 (round 2's first amber at L .58 failed at 4.38), so de is a dark amber-brown (L .416, C .105) rather than a bright amber. That is what limits dE between en and de (0.215) and keeps de the dullest of the four. Lighter, yellower de is possible only by giving up AA. When the search was forced to keep **all four** colours >= 0.15 from the error colour, the best minimum dE fell to 0.180 and the result was three magenta-purples with no green, so I did not use that rule; only vi is kept away from the error colour as asked.

## 3. Screenshots (local, gitignored)

- Before (round 2, bar on, crimson/green/violet/amber): `results/ui/u019_shots/before_round2/light_session_1366x768.png`, `..._1920x1080.png`, `light_packs_1366x768.png`.
- Earlier brown/teal/plum/olive: `results/ui/u019_shots/before/`.
- After: `results/ui/u019_shots/light_*_{1366x768,1920x1080}.png` (4 tabs x 2 sizes, no bar); dark re-taken, unchanged.

## 4. Not checked (this round)

- Not seen by the owner. `#8c0afa` is a very saturated violet at the gamut edge; on a wide-gamut or poorly calibrated screen it may look electric. Lowering ru's chroma raises nothing in dE terms but would calm it.
- Colour-vision deficiency not simulated. Green (en) vs magenta (vi) vs the brown (de) are separated in lightness only a little (L .51 / .55 / .42); protan/deutan separation was not measured.
- Distance between vi and the other status colours (warning amber, info lapis) was not measured; only the error colour was.
- dE is measured on flat swatches; thin text strokes (anti-aliased) look closer than the swatches suggest.
- Dark-mode language dE (minimum 0.073, vi-ru) untouched on instruction.
- No test suites run (no product code changed).
