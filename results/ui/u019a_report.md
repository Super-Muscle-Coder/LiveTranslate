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
