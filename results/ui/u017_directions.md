# U-017 Phase A — Three directions

Date 19/11/2026. Mockups are in `results/ui/u017_mock_<n>/` (`open.html`, `session.html`, PNG at 1366×768 next to them). `u017_mock_0` is the **baseline** drawn the same way, so the four can be compared side by side.

**How the mockups were made (differs from the plan's wording).** The plan said "copy the built page and swap tokens". The built page needs a running engine and I could not get a session with subtitles without a microphone and installed packs, so the mockups are static HTML that load the **real `tokens.css`** and add `theme.css` (role-token override) and `mock.css` (hand-written markup styles that copy the colour, border and radius rules of the real components). They show colour, line and ornament faithfully; they do **not** prove pixel layout of the product. Phase B will check the real app.

**Fixed in all three:** the subtitle panel body is white (`data-theme="light"` scope, as in the product) and its text and language colours are unchanged (language colours on white: 8.04, 7.87, 6.80:1). Layout, animation, spacing and sizes are untouched; ornament uses only `box-shadow`, gradients, outlines and absolutely positioned pseudo-elements. Borders stay 1px. The language-colour set for a dark panel keeps ≥ 6.3:1 in every direction.

**What to expect.** On the Session screen the white panel covers about two thirds of the area, so the surrounding chrome (nav, controls bar, panel frame and header) has to carry the character. That is why the ornament is concentrated on the frame and the header.

---

## Direction 1 — Midnight Study (indigo ink + gold hairline)
**Mood:** an old reading room at night: deep indigo, gold rules, a library lamp. Formal, calm.
**Lines and corners:** panel and cards get a **double line** (outer line, 3px gap, inner line) drawn with `inset box-shadow`; the panel header has a gold rule underneath; card titles have a gold-to-transparent underline; the active nav item has a 3px gold bar on the left; a 2px gold hairline fades across the top of the window; turn cards have a muted-indigo bar on the left. Radius unchanged (10/12px).
**Accent use:** gold for Start, header rule, active marker, focus. Blue is no longer the accent (language colour for the first language stays blue).

| Role | Token | Value |
|---|---|---|
| surface (page) | `--color-surface` | `#0d0f20` |
| nav | `--color-surface-nav` | `#11142b` |
| card | `--color-surface-card` | `#171a36` |
| raised (panel header, turn cards in dark scope) | `--color-surface-raised` | `#1a1e3d` |
| input | `--color-surface-input` | `#0a0c1a` |
| control | `--color-surface-control` | `#20244a` |
| selected | `--color-surface-selected` | `#262b57` |
| decor line | `--color-border` | `#2f3566` |
| control line (new role in Phase B) | `--color-border-strong` | `#6a72b8` |
| text | `--color-text` | `#eef0fb` |
| muted | `--color-text-muted` | `#bcc1e6` |
| dim | `--color-text-dim` | `#a0a6d6` |
| accent | `--color-accent` | `#f0c05a` |
| accent text | `--color-accent-text` | `#f4cf7a` |
| on accent | `--color-on-accent` | `#1a1405` |
| focus | `--color-focus` | `#ffd98a` |
| segment selected | `--color-segment-selected` | `#3a3f86` |

Contrast (all WCAG 2.1 AA pairs):

| Pair | fg | bg | ratio | need | result |
|---|---|---|---|---|---|
| text on surface | `#eef0fb` | `#0d0f20` | 16.72 | 4.5 | PASS |
| text on card | `#eef0fb` | `#171a36` | 14.94 | 4.5 | PASS |
| text-strong on raised | `#ffffff` | `#1a1e3d` | 16.19 | 4.5 | PASS |
| text-muted on surface | `#bcc1e6` | `#0d0f20` | 10.76 | 4.5 | PASS |
| text-muted on card | `#bcc1e6` | `#171a36` | 9.62 | 4.5 | PASS |
| text-dim on card | `#a0a6d6` | `#171a36` | 7.21 | 4.5 | PASS |
| text-dim on nav | `#a0a6d6` | `#11142b` | 7.70 | 4.5 | PASS |
| accent-text on card | `#f4cf7a` | `#171a36` | 11.36 | 4.5 | PASS |
| accent-text on nav | `#f4cf7a` | `#11142b` | 12.13 | 4.5 | PASS |
| on-accent on accent (primary button) | `#1a1405` | `#f0c05a` | 10.81 | 4.5 | PASS |
| warning text on warning bg | `#ffae7a` | `#2b1c1a` | 9.03 | 4.5 | PASS |
| danger text on danger bg | `#ffa3b0` | `#3a1424` | 8.52 | 4.5 | PASS |
| ok text on ok bg | `#6fdca6` | `#10302a` | 8.43 | 4.5 | PASS |
| dim on disabled (disabled button) | `#a0a6d6` | `#2a2e57` | 5.48 | 3.0 | PASS |
| border-strong on input (field outline) | `#6a72b8` | `#0a0c1a` | 4.36 | 3.0 | PASS |
| border-strong on surface | `#6a72b8` | `#0d0f20` | 4.26 | 3.0 | PASS |
| focus ring on surface | `#ffd98a` | `#0d0f20` | 14.05 | 3.0 | PASS |
| focus ring on card | `#ffd98a` | `#171a36` | 12.56 | 3.0 | PASS |
| accent on surface (UI component) | `#f0c05a` | `#0d0f20` | 11.20 | 3.0 | PASS |
| border (decorative) on surface | `#2f3566` | `#0d0f20` | 1.65 | - | decor |

Mockups: [session](u017_mock_1/session.html) · [open](u017_mock_1/open.html)

---

## Direction 2 — Warm Codex (espresso + brass + parchment text)
**Mood:** a game codex or a leather journal: warm dark brown, brass corners, parchment text. Most "decorated" of the three.
**Lines and corners:** **bracket corner marks** (12px, 2px brass) at top-left and bottom-right of cards, the panel and the turn cards (pseudo-elements, out of flow); the panel header has a **double rule** below; card titles have a dotted rule; faint horizontal paper grain on the page and nav (CSS gradient, 2% alpha); a small diamond under the app title; fields and the segmented control are **inset** (inner shadow) like a recess; primary button has a bevel highlight.
**Accent use:** brass/copper for Start, corners, diamond, focus.
**Risk:** corner marks on the panel sit near the title "Subtitles" (the mockup shows the top-left mark just above it). Needs a check at 125 % and 150 % zoom in Phase B; may need to move the mark outside the padding.

| Role | Token | Value |
|---|---|---|
| surface (page) | `--color-surface` | `#16110d` |
| nav | `--color-surface-nav` | `#1c1611` |
| card | `--color-surface-card` | `#241c15` |
| raised (panel header, turn cards in dark scope) | `--color-surface-raised` | `#2a2118` |
| input | `--color-surface-input` | `#110d09` |
| control | `--color-surface-control` | `#30251b` |
| selected | `--color-surface-selected` | `#3a2c1f` |
| decor line | `--color-border` | `#44372b` |
| control line (new role in Phase B) | `--color-border-strong` | `#8a7154` |
| text | `--color-text` | `#f3e9d8` |
| muted | `--color-text-muted` | `#d0c0a8` |
| dim | `--color-text-dim` | `#ae9c82` |
| accent | `--color-accent` | `#d9a05b` |
| accent text | `--color-accent-text` | `#ecbb7c` |
| on accent | `--color-on-accent` | `#1c1208` |
| focus | `--color-focus` | `#f2c88f` |
| segment selected | `--color-segment-selected` | `#5a3f24` |

Contrast:

| Pair | fg | bg | ratio | need | result |
|---|---|---|---|---|---|
| text on surface | `#f3e9d8` | `#16110d` | 15.59 | 4.5 | PASS |
| text on card | `#f3e9d8` | `#241c15` | 13.94 | 4.5 | PASS |
| text-strong on raised | `#fff8ea` | `#2a2118` | 14.95 | 4.5 | PASS |
| text-muted on surface | `#d0c0a8` | `#16110d` | 10.52 | 4.5 | PASS |
| text-muted on card | `#d0c0a8` | `#241c15` | 9.42 | 4.5 | PASS |
| text-dim on card | `#ae9c82` | `#241c15` | 6.29 | 4.5 | PASS |
| text-dim on nav | `#ae9c82` | `#1c1611` | 6.72 | 4.5 | PASS |
| accent-text on card | `#ecbb7c` | `#241c15` | 9.56 | 4.5 | PASS |
| accent-text on nav | `#ecbb7c` | `#1c1611` | 10.21 | 4.5 | PASS |
| on-accent on accent (primary button) | `#1c1208` | `#d9a05b` | 8.01 | 4.5 | PASS |
| warning text on warning bg | `#ffb074` | `#2f1d12` | 8.97 | 4.5 | PASS |
| danger text on danger bg | `#ffa79c` | `#3d1713` | 8.46 | 4.5 | PASS |
| ok text on ok bg | `#93d89c` | `#16301a` | 8.52 | 4.5 | PASS |
| dim on disabled (disabled button) | `#ae9c82` | `#3a3026` | 4.83 | 3.0 | PASS |
| border-strong on input (field outline) | `#8a7154` | `#110d09` | 4.21 | 3.0 | PASS |
| border-strong on surface | `#8a7154` | `#16110d` | 4.08 | 3.0 | PASS |
| focus ring on surface | `#f2c88f` | `#16110d` | 11.99 | 3.0 | PASS |
| focus ring on card | `#f2c88f` | `#241c15` | 10.73 | 3.0 | PASS |
| accent on surface (UI component) | `#d9a05b` | `#16110d` | 8.15 | 3.0 | PASS |
| border (decorative) on surface | `#44372b` | `#16110d` | 1.63 | - | decor |

Mockups: [session](u017_mock_2/session.html) · [open](u017_mock_2/open.html)

---

## Direction 3 — Deep Teal Ledger (blue-green slate + mint)
**Mood:** a precise ledger or instrument panel; cool, modern, the most restrained ornament. Closest to a "tool" while still clearly not the default dark.
**Lines and corners:** 2px mint top edge plus a soft inner glow on cards and the panel (`inset box-shadow`); dotted ledger rules under titles and the panel header; the active nav item has a 1px mint outline with a faint outer glow; turn cards have a deep-teal left bar; fields get a faint mint inner line.
**Accent use:** mint for Start, top edges, active nav, focus.
**Risk:** the glow is an effect; keep it very low (it is a shadow, not an animation) so it does not look like neon and does not change the U-015 choreography.

| Role | Token | Value |
|---|---|---|
| surface (page) | `--color-surface` | `#0a1618` |
| nav | `--color-surface-nav` | `#0e1d20` |
| card | `--color-surface-card` | `#12262a` |
| raised (panel header, turn cards in dark scope) | `--color-surface-raised` | `#153035` |
| input | `--color-surface-input` | `#081214` |
| control | `--color-surface-control` | `#1a3a40` |
| selected | `--color-surface-selected` | `#1f4249` |
| decor line | `--color-border` | `#24474d` |
| control line (new role in Phase B) | `--color-border-strong` | `#4a8791` |
| text | `--color-text` | `#e9f5f4` |
| muted | `--color-text-muted` | `#b3d2d0` |
| dim | `--color-text-dim` | `#93b6b4` |
| accent | `--color-accent` | `#3fd0bd` |
| accent text | `--color-accent-text` | `#7de6d6` |
| on accent | `--color-on-accent` | `#04201d` |
| focus | `--color-focus` | `#9ff0e3` |
| segment selected | `--color-segment-selected` | `#1f5a5c` |

Contrast:

| Pair | fg | bg | ratio | need | result |
|---|---|---|---|---|---|
| text on surface | `#e9f5f4` | `#0a1618` | 16.51 | 4.5 | PASS |
| text on card | `#e9f5f4` | `#12262a` | 14.09 | 4.5 | PASS |
| text-strong on raised | `#ffffff` | `#153035` | 13.94 | 4.5 | PASS |
| text-muted on surface | `#b3d2d0` | `#0a1618` | 11.44 | 4.5 | PASS |
| text-muted on card | `#b3d2d0` | `#12262a` | 9.76 | 4.5 | PASS |
| text-dim on card | `#93b6b4` | `#12262a` | 7.18 | 4.5 | PASS |
| text-dim on nav | `#93b6b4` | `#0e1d20` | 7.89 | 4.5 | PASS |
| accent-text on card | `#7de6d6` | `#12262a` | 10.60 | 4.5 | PASS |
| accent-text on nav | `#7de6d6` | `#0e1d20` | 11.65 | 4.5 | PASS |
| on-accent on accent (primary button) | `#04201d` | `#3fd0bd` | 8.92 | 4.5 | PASS |
| warning text on warning bg | `#ffb074` | `#2a2014` | 8.91 | 4.5 | PASS |
| danger text on danger bg | `#ffa3a3` | `#3d1a1c` | 8.09 | 4.5 | PASS |
| ok text on ok bg | `#6fe0a8` | `#0f3024` | 8.79 | 4.5 | PASS |
| dim on disabled (disabled button) | `#93b6b4` | `#1f3a3f` | 5.53 | 3.0 | PASS |
| border-strong on input (field outline) | `#4a8791` | `#081214` | 4.67 | 3.0 | PASS |
| border-strong on surface | `#4a8791` | `#0a1618` | 4.53 | 3.0 | PASS |
| focus ring on surface | `#9ff0e3` | `#0a1618` | 14.07 | 3.0 | PASS |
| focus ring on card | `#9ff0e3` | `#12262a` | 12.01 | 3.0 | PASS |
| accent on surface (UI component) | `#3fd0bd` | `#0a1618` | 9.61 | 3.0 | PASS |
| border (decorative) on surface | `#24474d` | `#0a1618` | 1.83 | - | decor |

Mockups: [session](u017_mock_3/session.html) · [open](u017_mock_3/open.html)

---

## Baseline (for comparison)

| Pair | fg | bg | ratio | need | result |
|---|---|---|---|---|---|
| text on surface | `#f4f5f7` | `#0f1115` | 17.32 | 4.5 | PASS |
| text on card | `#f4f5f7` | `#171a20` | 15.98 | 4.5 | PASS |
| text-strong on raised | `#ffffff` | `#171a20` | 17.43 | 4.5 | PASS |
| text-muted on surface | `#a9b0bc` | `#0f1115` | 8.66 | 4.5 | PASS |
| text-muted on card | `#a9b0bc` | `#171a20` | 7.99 | 4.5 | PASS |
| text-dim on card | `#8a92a0` | `#171a20` | 5.56 | 4.5 | PASS |
| text-dim on nav | `#8a92a0` | `#14171c` | 5.73 | 4.5 | PASS |
| accent-text on card | `#8db8ff` | `#171a20` | 8.66 | 4.5 | PASS |
| accent-text on nav | `#8db8ff` | `#14171c` | 8.92 | 4.5 | PASS |
| on-accent on accent (primary button) | `#0b1324` | `#5b9bff` | 6.69 | 4.5 | PASS |
| warning text on warning bg | `#ffb074` | `#2a1f15` | 8.97 | 4.5 | PASS |
| danger text on danger bg | `#ffa3a3` | `#3d1414` | 8.42 | 4.5 | PASS |
| ok text on ok bg | `#5fd39a` | `#12301a` | 7.70 | 4.5 | PASS |
| dim on disabled (disabled button) | `#8a92a0` | `#2a303b` | 4.23 | 3.0 | PASS |
| border-strong on input (field outline) | `#343a45` | `#0f1115` | 1.65 | 3.0 | **FAIL** |
| border-strong on surface | `#343a45` | `#0f1115` | 1.65 | 3.0 | **FAIL** |
| focus ring on surface | `#8db8ff` | `#0f1115` | 9.39 | 3.0 | PASS |
| focus ring on card | `#8db8ff` | `#171a20` | 8.66 | 3.0 | PASS |
| accent on surface (UI component) | `#5b9bff` | `#0f1115` | 6.82 | 3.0 | PASS |
| border (decorative) on surface | `#262b34` | `#0f1115` | 1.33 | - | decor |

Two baseline pairs fail the 3:1 rule for UI components (field outline and ghost-button outline, 1.65:1). This is an existing defect (audit A4), fixed in every direction by a new `control line` role at ≥ 3:1. Surface step (page → card): baseline 1.08:1; D1 1.12; D2 1.12; D3 1.17.

---

## Comparison

| | Baseline | 1 Midnight Study | 2 Warm Codex | 3 Deep Teal Ledger |
|---|---|---|---|---|
| Ornament level | none | medium | high | low–medium |
| Hue identity | neutral | indigo + gold | brown + brass | teal + mint |
| New moving parts | – | gradients, double line | 4 pseudo-elements per frame | glow shadows |
| Layout risk | – | none | small (corner marks near title) | none |
| Works with white panel | yes | yes, gold/indigo frame sets it off | yes, warm frame vs white is the strongest contrast of tone | yes, cool and clean |
| AA fails | 2 (field outline) | 0 | 0 | 0 |

## Recommendation
**Direction 1 — Midnight Study**, with the double-line frame and gold header rule, and the bracket corner marks of Direction 2 available as an option for the cards only. Reasons: the owner's complaint is "plain navy"; keeping a blue-violet family changes the character without a jarring shift, the double line and gold rule are the cheapest ornament with no layout risk, and gold keeps the accent distinct from the three language colours (blue, green, orange are all taken by the languages; mint in D3 sits close to the green language colour, and brass in D2 close to the orange one). If the owner wants the most obvious change, pick Direction 2.

## Questions for the owner (Phase A stops here)
1. Pick a direction (or a mix, for example D1 palette + D2 corner marks).
2. Should the subtitle panel default to the Light theme so it is always white (audit A11)? Today it is white only when the OS is light or the setting is Light.
3. OK to add new role tokens for control line / frame line / rule (names by role) in Phase B?
