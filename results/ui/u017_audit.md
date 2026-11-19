# U-017 Phase A — Aesthetic audit of `ui/` (before)

Date 19/11/2026. Source read: `ui/src/kit/tokens/tokens.css`, 50 `*.module.css`, `global.css`. Colour ratios computed with the WCAG 2.1 relative-luminance formula (script `gen_u017.py`; table in `u017_directions.md`, "Baseline").

**Evidence limits.** Real "before" screenshot: `results/ui/u017_before/open_session_1366x768.png` (real engine, web mode, scratch data root, headless Edge). The engine had **no packs installed** in that scratch root (they are zips), so that shot shows the "no speech pack" warning state, not the language form; no session could start (no microphone path). The session and open-session "before" looks in the mockups are a **reconstruction** (`u017_mock_0/`: real `tokens.css` plus hand-written markup that copies the colour/border/radius rules of the real components), not the product. The full before-matrix (both sizes, zoom levels, all screens and states) is **not yet captured**; it needs packs imported into a data root and is planned for Phase B evidence. A fake engine from U-006e exists in `results/ui/` but is stale against contract 2.3.0 (it fails the contract check), so I did not use it.

## Findings

| # | Problem | Where | Detail |
|---|---|---|---|
| A1 | **Surfaces are nearly the same value (flat).** | `tokens.css:9-13, 180-191` | surface `#0f1115`, card `#171a20`, raised = card, input = surface. Step surface → card is **1.08:1**; `--color-surface-raised`, `-card`, `-list` are the identical colour (`--base-ink-875`). Nothing reads as "above" anything else. |
| A2 | **Nav, panel and card differ by one or two RGB steps.** | `tokens.css:181-183` | nav `#14171c`, panel `#12151a`, card `#171a20`. The eye does not see these as separate layers; the page is one dark slab. |
| A3 | **Borders are one weight and one colour almost everywhere.** | `Card.module.css:8`, `Panel.module.css:7,20,51`, `TurnCard.module.css:6`, `SubtitleStage.module.css:15`, `SideNav.module.css:8`, `SegmentedControl.module.css:15`; `--color-border` is used 21 times | Always 1px `#262b34`, 1.23:1 against the card. No double lines, no heavier frame for the main panel, no header rule that differs from the outer line. Only 8 uses of `--color-border-strong`. |
| A4 | **Control borders fail non-text contrast.** | `tokens.css:193` (`--color-border-strong` `#343a45`), used by `Select.module.css:30` (field outline), `Button.module.css:25` (ghost button) | `#343a45` on input `#0f1115` is **1.65:1**, need 3:1 (WCAG 1.4.11). Fields are identifiable mostly by the dark fill, not by a compliant outline. The theme as it ships does not meet its own constraint. |
| A5 | **No ornament at all.** | whole `ui/src` | No `box-shadow` except dialog/list/pill; no gradient; no pseudo-element. (`grep box-shadow\|gradient` finds only the three shadow tokens in dialog, list and scroll pill.) Frames are plain rounded rectangles. |
| A6 | **Accent is used as a tint, not as a signal.** | `tokens.css:194-199`; 15 uses of `--color-accent` | Blue `#5b9bff` shows as the Start button, a nav icon and focus. There is no accent line on the active nav item, header rule or panel frame, so the app has one coloured thing on screen at a time. |
| A7 | **Grey-on-navy text is acceptable, but the gap between levels is small.** | `tokens.css:176-179` | text 15.98:1, muted 7.99:1, dim 5.56:1 on card. All pass AA. Weak point: `dim` on the disabled button `#2a303b` is 4.23:1 (needs 3:1 only, passes). The problem is not contrast; it is that three greys + one blue are the whole palette. |
| A8 | **Hue is neutral blue-grey; the dark has no identity.** | `--base-ink-*` | Chroma is near zero (R,G,B within ~10 of each other). It reads as "default dark mode". |
| A9 | **Selected state is a barely-lighter fill.** | `SideNav.module.css:61-64`, `tokens.css:188` | `selected` `#1f2530` vs nav `#14171c`; no marker, no border, so the active page is found by the white label and blue icon only. |
| A10 | **Radius is mostly consistent (not a problem).** | 28× `--radius-md` (10px), 6× `--radius-sm`, 4× `--radius-card` (12px), 5× pill | Radius scale is coherent: cards, panel, turn cards 12px; fields, buttons 10px. Phase B keeps radii. |
| A11 | **Subtitle panel is white only in a light scope.** | `ThemeScope.module.css`, `SubtitleBoard.tsx:11-18,117`, `tokens.css` `subtitle_theme: 'system'` default | The white panel comes from `data-theme='light'`; with the default `system` it is white only when the OS is in light mode. On an OS in dark mode the panel body is dark (`#12151a`), as in the real screenshot. The owner's "stays white" decision (18/11) holds when the setting is Light or the OS is light. **Question for the owner:** should the default become Light so the panel is always white? That is a behaviour change, so I leave it as is. |
| A12 | **Light scope has no frame tokens.** | `tokens.css:363-387` | The white panel overrides only a few role tokens; the new frame/ornament tokens must also be defined in the light scope or the header (outside the scope) and body (inside) will mismatch. |

## Not found (checked)
- No raw hex/rgb in component CSS (R7 holds). Only tokens.css contains colours.
- No `localStorage` use added by this session.
- Focus ring: 2px `--color-focus` `#8db8ff`, 9.39:1 on surface, fine; offset 2px.

## Constraints these findings impose on Phase B
1. New role tokens needed (names by role): `--color-line-control` (≥ 3:1, for fields and ghost buttons), `--color-line-frame` (panel frame), `--color-line-rule` (header and section rules), `--color-accent-line`, `--color-surface-inset`, plus `--ornament-*` for gradients/shadows.
2. Every border change must keep width at 1px or use `box-shadow: inset` / `outline`.
3. Light-scope overrides for the new tokens.
