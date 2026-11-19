# U-017 — Visual theme refresh (tone, colour, line, border), no layout change

Layer: ui · Wave 57 (local, one lane) · Contract 2.3.0 unchanged · Written 19/11/2026 by the Orchestrator.

## Why

Owner feedback after 4.0.0:
- The dark navy/black theme feels too plain ("phèn").
- Principle: an app whose content is mostly text earns the right to invest more in the surroundings (tone, line, border, ornament). Media-rich apps stay minimal so content wins. Games and books do the same: reading screens get decorated frames.
- Live Translate's content is text only, so the frame may carry more character.

## Scope

**In scope:**
- Colour palette.
- Surface layering (background / panel / raised).
- Tone and accent colours.
- Borders, dividers, rules.
- Corner treatment and frame ornaments drawn with CSS only (corner marks, double or inset lines, subtle gradients or noise on surfaces).
- Typography colour and weight.
- Focus rings.

**Out of scope:**
- Layout. No change to element order, sizes, grid, breakpoints, `--size-panel-min`, or the U-015 compact row.
- Animation, transition, effects. The U-015 FLIP choreography stays untouched.
- New features and contract changes.

**Fixed decisions:**
- **Subtitle panel background stays white** (owner decision 18/11, intentional since v1). The frame around it may change.
- Readability of subtitles is the priority. The theme serves the text.

## Hard constraints

1. **Offline.** No CDN, no web fonts fetched at runtime.
   - A new font is allowed only if it is bundled in `ui/` with an OFL/Apache licence, and its licence is added to the licence page data.
   - Otherwise use the existing font stack.
2. **Contrast WCAG 2.1 AA.**
   - Body text ≥ 4.5:1; large text and UI components (borders that carry meaning, focus rings) ≥ 3:1.
   - Report the measured ratios for every text/background pair.
3. **Colours live in tokens.**
   - Today all 54 hex values are in `ui/src/kit/tokens/tokens.css` and no component CSS has hex. Keep it that way.
   - Components refer to tokens only. New tokens are named by role (e.g. `--color-surface-raised`, `--color-line-strong`), not by hue.
4. **Every screen**, both UI languages (vi/en), and states: Open session, Session one-way and conversation (2 and 3 lanes), Settings, Language packs, Licences, mic blocked, disconnected, error.
5. **No localStorage** (convention 12).
6. **Visual evidence** uses real window sizes and zoom levels:
   - 1366×768 and 1920×1080, each at 100 % and 125 %;
   - 1280×720 at 150 %;
   - before and after for every screen;
   - no horizontal overflow and no page scrollbar (check `scrollWidth`/`scrollHeight`, not `clientWidth`).

## Steps

**Phase A — research and proposal (no product code).**

1. **Research.** Look at text-heavy dark interfaces and design guidance on the Internet, e.g.:
   - reading/notes apps, terminal and editor themes, documentation sites;
   - game codex/journal screens;
   - Material/Fluent dark-theme surface guidance, Refactoring-UI-style advice on borders and shadows.

   Write `results/ui/u017_research.md` with 10–15 concrete techniques, each with source link and how it applies here. Paraphrase, no copied text or images.
2. **Aesthetic audit of `ui/`.** Read the tokens and component CSS and take "before" screenshots. Write `results/ui/u017_audit.md`, listing problems with file and line:
   - flat surfaces;
   - borders missing or all the same weight;
   - accent unused or overused;
   - grey-on-navy contrast;
   - inconsistent radius.
3. **Two or three directions.** Write `results/ui/u017_directions.md`. Each direction gets:
   - a name and mood;
   - a palette table (token → value → contrast);
   - line/border/corner rules;
   - one static HTML mockup per direction of the Session screen (conversation, 3 lanes) and the Open session screen. Build them by copying the built page and swapping the tokens; keep them in `results/ui/u017_mock_<n>/`.

   Recommend one direction.
4. **STOP.** Report and wait for the owner to pick or mix directions. Do not touch `ui/src` before that.

**Phase B — implement the chosen direction (after the owner's choice).**

5. Change `tokens.css` and component `*.module.css` (colour, border, background, box-shadow used as line only, outline, ornament pseudo-elements).
   - No change to `display`, `grid-*`, `flex-*`, width/height/margin/padding/gap, or any `transition`/`animation`.
   - If a border would shift layout by its width, compensate with `box-shadow: inset` or `outline`, never by changing sizes.
6. Tests:
   - ui full suite ×3, must stay 1573 passed (or more, if contrast/token tests are added);
   - `npm run build` green;
   - a small test that fails if any `.module.css` contains a raw hex/rgb colour (bite: inject one and show it fails).
7. Evidence:
   - after-screenshots at the sizes above;
   - a contrast table;
   - `scrollWidth`/`scrollHeight` checks;
   - `git diff --stat`, plus a grep showing no layout or animation property changed.
8. Report `results/ui/u017_report.md`, then checkpoint.

## Stop and report

- A change would need a layout change or a new component.
- The chosen direction cannot meet AA somewhere.
- A font licence is unclear.
- The subtitle panel would need a non-white background.

## Allowed paths

`ui/src/**`, `ui/public/**` (only for a bundled font), `results/ui/u017_*`.

## Addendum 19/11 — Phase A2: depth system, owner-tuned (replaces the choice step after step 4)

The owner rejected all three directions (1–3) after viewing them. The problem is not hue but **flat surfaces with no depth**: page→card contrast is 1.08:1, and card, raised and list use the same colour. Phase B waits for A2.

**The owner's aesthetic** (the starting point, not a final answer):
- **Smoke black** for the deepest background (page, the gaps between regions). It is not pure #000; it is a dark neutral with a hint of warmth or blue.
- **Navy** for the shallower layers. The ramp goes from deep to shallow: smoke black → dark navy → navy lighter step by step (sidebar < content frame < card/input). Shallower layers are lighter.
- **Ivory** for decorative lines and element edges: the top-edge highlight, rules, the frame line. Use a low-opacity ivory, not pure white.
- **No neon or garish colours.** Saturation stays low everywhere except the three language colours, which are unchanged. Gold, mint and brass from directions 1–3 are dropped unless the owner asks for them back.

**A2 steps:**

9. **Real-product references.** Capture 4–6 dark interfaces that run on this machine or are public (e.g. GitHub "Dark dimmed", VS Code default dark, Obsidian, Discord, Windows 11 dark Settings, a documentation site in dark mode). Capture at the same window size.
   - For each, extract its depth system: the surface steps with their hex and lightness L in OKLCH, how borders and highlights are drawn, and how saturated it is.
   - Save `results/ui/u017_refs.md` and the screenshots in `results/ui/u017_refs/`.
   - Measure only; do not copy branding.
10. **Tuning page** `results/ui/u017_tuner/index.html`. It is static, offline, and uses the real Session screen (conversation, 3 lanes) and the Open session screen with the real `tokens.css`. Controls:
    - base smoke-black colour (hue/lightness);
    - navy hue and chroma;
    - number of surface steps (3–4) and lightness gap per step;
    - ivory line opacity: top-edge highlight, borders, rules;
    - background gradient/vignette strength;
    - grain strength (CSS/SVG noise, no image file from the web);
    - multi-layer shadow strength.

    Also:
    - presets: "owner's taste" (smoke black → navy → ivory), plus one preset per reference from step 9;
    - a live AA contrast table that turns red on any failure;
    - an "Export" button that shows the token values as text (no localStorage).
11. **Four or more static mockups** from the presets, PNG at 1366×768 and 1920×1080. Then **STOP**. The owner tunes by eye in the tuner and sends back the exported values. Phase B uses exactly those values.

**Rules unchanged:**
- no layout, animation or transition change;
- the subtitle panel stays white;
- AA contrast;
- offline;
- colours only in tokens.
