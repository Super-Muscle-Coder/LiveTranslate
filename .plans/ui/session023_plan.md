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
