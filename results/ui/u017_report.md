# U-017 — Phase B report (visual theme: smoke black, navy steps, ivory lines, one light)

Date 19/11/2026. Layer ui. Contract 2.3.0 unchanged. Nothing was committed (`git add/commit/push` not used), no `git worktree`, only ui tests were run.

## 1. What was applied (the owner's final export, used as given)

| Item | Where |
|---|---|
| Smoke black `#020202` page; navy steps `#081325` (sidebar), `#0f1b2d` (frames), `#1b273a` (inputs), `#273347` (controls); ivory `#f4efe1` text | `ui/src/kit/tokens/tokens.css` (base tier + role tier) |
| One light: `radial-gradient(ellipse 70% 81% at 25% 5%, #324769 → #1a2536 at 46 % → smoke black)`, `background-attachment: fixed` | token `--page-light`, used by `body` in `ui/src/kit/styles/global.css` |
| Grain 0.6, overlay blend, inline SVG noise in a token (no image file, no network) | `body::before` in `global.css`, token `--page-grain`, `--opacity-grain` |
| Rim light, three strengths 0.6 / 0.36 / 0.18, fading to 0.32x at 45 % and 0.05x at the bottom; drawn as a gradient `border-box` background behind the existing 1 px transparent border (no size change) | tokens `--rim-strong`, `--rim-mid`, `--rim-soft`; Card, Panel, DataTable, Disclosure, Notice, Alert, FatalMessage |
| Cast shadow, one fixed direction (down, slightly right), three black layers, large blocks only | token `--shadow-frame` |
| Lines: frame 0.15, rule 0 (no rules), control 0.40, progress track 0.56, top-edge highlight 0.30, faint highlight 0.18 on inputs and buttons | tokens `--color-line-*`, `--color-edge-highlight*` |
| Status style (b): card fill, 3 px left rule (inset shadow), icon in the status colour, ivory text; muted status colours (info `#98bffe`, ok `#88d1a2`, warning `#e4b572`, danger `#f8a49d`) | Notice, Alert, StatusBadge, FatalMessage, Stop button (Button), progress fill |
| Language colours | untouched (`--base-lang-*`, `--color-lang-*`) |
| Subtitle panel | white inside the light scope, default `system` kept (`SubtitleBoard`, `ThemeScope` untouched) |

Rim levels (pure CSS, no JS, no ResizeObserver) are a `rim?: 'strong' | 'mid' | 'soft'` prop on `Card` and `DataTable`, default mid; fixed defaults elsewhere:
strong = subtitle panel, banners (Notice, Alert, FatalMessage), first Settings card (language), pack table on the Packs page; mid = other Settings cards (subtitles, support); soft = preview card, the pack table when embedded in Settings > Advanced, every Disclosure (Advanced, licence rows).

## 2. Deviations from the instruction — read these

1. **Progress-track outline alpha is 0.56, not 0.50.** With 0.50 the pair "track outline vs page at the light core" is 2.71:1 (needs 3:1; the tuner marks it FAIL). 0.54 gives 3.00, 0.56 gives 3.16:1 (and 7.0:1 at the darkest point). The instruction made AA mandatory, so I took the smallest round value that passes. Please confirm or choose another.
2. **A status banner is no longer a plain block.** `Notice` now holds an icon next to the sentence, so it became `display: flex` with a gap (the only layout properties added; see the grep in section 5). This is the "icon in the status colour" of style (b); it is a change inside the banner, not of the page layout. The StatusBadge already had a shape glyph, so it only got its colour.
3. **Two icons are new** in the kit (`info`, `success`, `error` glyphs in `Icon.tsx`) for the banners.
4. **Not in the owner's export** (the only values I had to add): `--color-accent-hover` `#b4d0fe`, `--color-accent-busy` (= control navy `#273347`). Tokens that existed before (`--color-border-warning`, `--color-on-warning`, `--color-meter-fill`, ...) were re-pointed to the new palette.
5. **The page has no visible page title** in the real app (the page `Heading` is visually hidden). "The title sits inside the light" was checked on the first lit row instead: the top margin of the main area at 25 % of the width is `#304465`/`#304464` in all four 100 % screenshots (core), versus `#000000`/`#010101` at the bottom right corner. The sidebar title "Live Translate" sits on the opaque sidebar surface, not on the light.
6. **Slider rail is native** (`accent-color`); it cannot take `--color-line-control`. The control outline tokens apply to the select, segmented control, switch, ghost button and progress track.

## 3. Contrast (WCAG 2.1 AA)

a) **Token table, 0 FAIL** after the corrections (alpha 0.40 for `--color-line-control` and `--color-border-strong`; progress outline 0.56). It is the tuner table (46 rows, `results/ui/u017_final_tokens.txt`), with one row recomputed outside the tuner: the progress outline at 0.56 (3.16:1 at the core, 7.0:1 at the darkest). Everything else in the tuner table passed at the owner's values except that row, so nothing else changed. The tuner itself was not re-run with 0.56 (it ties that outline to the control alpha + 0.10).

b) **Measured on the real app** (`u017_shots/after_analysis.md`): page background sampled from the real screenshots (9x9 mean, grain included) at the light core and the darkest point, against the token text colours:

| Point (1366x768 and 1920x1080, vi and en) | background | text `#f4efe1` | muted `#bcbbb6` | focus ring `#dcd6ca` |
|---|---|---|---|---|
| light core (25 %, top margin) | `#304465` / `#304464` | 8.54 / 8.56 | 5.10 / 5.11 | 6.78 / 6.79 |
| darkest (bottom right) | `#000000`–`#010101` | 18.2–18.3 | 10.9 | 14.4–14.5 |

All pass (text and muted need 4.5:1, ring 3:1). `dim` (3.51:1 at the core) is not used on the bare page, only on frames and the sidebar, where the token table gives 5.3–6.7:1. Only the page text pairs and the page background were measured on pixels; the component pairs (status icons and rules on cards, switch, progress, outlines) are token-computed, not pixel-measured.

## 4. Tests and build

- ui full suite, 3 runs: **1628 passed (98 files)** each time (1573 before + 55 new). `npm run build` green; `lint`, `lint:style`, `lint:deps` green.
- New test `ui/src/tests/u017_no_raw_colors.test.ts`: scans every `*.css` except `tokens.css` for hex and colour functions; it has "bites" inside it (injected `#fff`, `rgb()`, `rgba()`, `oklch()`, `color-mix()` are flagged; role tokens and comments are not) and I also ran it against a real file: appended `.bite { color: #abcdef; }` to `Card.module.css` → the Card test failed (`expected ['#abcdef'] to deeply equal []`), then restored the file (`grep bite` = 0).

## 5. Evidence

- `results/ui/u017_diff_evidence.txt`: `git diff --stat` (23 files, 324 insertions, 136 deletions, plus the new test) and the grep. **No `transition` or `animation` line was added or removed.** The only layout-property lines in the diff are: `Notice.module.css` (`display: flex; align-items: flex-start; gap` on the banner and `display: flex; align-items: center; min-block-size: 1lh` on its icon box) and `global.css` (`position: fixed; z-index: -1; inset: 0` on the grain pseudo-element, out of flow, no layout effect). Border widths are unchanged (still 1 px, now transparent over the rim gradient); the rule is an inset shadow. `tokens.css`: one new length (`--base-border-3: 3px` for the rule), no other length or duration changed.
- **Real screenshots** (`results/ui/u017_shots/before` and `after`, 70 each): real engine in web mode, a scratch data root with the 7 packs of `packs_release_v4` imported with `import-pack`, headless Edge via DevTools. States: Open session, Settings, Language packs (Settings > Advanced opened), Licences (the same page scrolled to the end), mic blocked, disconnected, Session (conversation, 3 lanes); 1366x768 and 1920x1080 at 100 % and 125 %, 1280x720 at 150 %; Vietnamese and English. "Before" is the build of commit `ff19812`; "after" is the working tree. Both phases emulate a light OS colour scheme (as the owner's Windows), so the subtitle panel is white in both.
- **Overflow:** `scrollWidth`/`scrollHeight` of the document were recorded for every shot (`_checks.jsonl`): **0 of 70 before, 0 of 70 after** have horizontal overflow or a page scrollbar.
- Simulated pieces, so you know what is not live: *mic blocked* = the real "Test microphone" button with the engine's `/audio/probe` answer replaced by `digital_silence` (a real response shape); *disconnected* = the browser put offline after load (the engine keeps running); *Session* = a real conversation session of 3 lanes started on the real engine (real header, clock, lane buttons, Stop), but the **subtitle text is scripted**: the transcript history request is answered with 9 scripted frames and the live socket is a stand-in that sends nothing, so no sound from the room reaches the screenshots. (A first attempt without that showed real speech picked up by the microphone; those images were overwritten and the session was stopped.)

## 6. Open points and risks

- **Transient reconnect dialog.** In 3 of the 60 "after" shots (not disconnected ones) the application's "trying to reconnect" dialog was on screen (mic-blocked 1280x720 at 150 %, Settings 1280x720 at 150 %, Packs 1920x1080 at 125 %); 0 of 60 before. I re-shot those three with a retry on the dialog and they are clean; the cause is not found. One guess to check on the owner's machine: the fixed, full-window grain layer with `mix-blend-mode: overlay` costs paint time. Not measured.
- The `disconnected` shots show the page in the state the app reaches within 9 s offline; most show the red banners, 2 of 10 (before) and 1 of 10 (after) also show the dialog.
- Not restyled or individually checked: `EditableTable`, `DropdownChecklist` list, `ConfirmDialog`, `AlertDialog` (they pick up the new tokens but have no rim or shadow of their own), the light and system subtitle scopes (unchanged), and the Connection status and Diagnostics pages (not on the menu).
- Rim and shadow are fixed per component, as asked; the Settings language card is "first block" (strong) even when the recording-measurement alert is shown above it.
- A temporary copy of the baseline sources is in `%TEMP%\u017_before_build` (it holds a directory junction to `ui\node_modules`; remove it with `rmdir`, never recursively). `ui/dist` holds the "after" build.

## 7. Files

`ui/src`: `kit/tokens/tokens.css`, `kit/styles/global.css`, 15 component stylesheets, `Card.tsx`, `DataTable.tsx`, `Notice.tsx`, `Icon.tsx`, `SettingsPage.tsx`, `PacksPage.tsx`, `tests/u017_no_raw_colors.test.ts`. `results/ui`: `u017_report.md`, `u017_final_tokens.txt` (+ Phase B addendum), `u017_diff_evidence.txt`, `u017_shots/{before,after}`, `u017_shots/*_analysis.md`, plus the Phase A and A2 files.

---

# Addendum 19/11 — grain fix (STOPPED: the pass condition was not met)

## What was changed
`ui/src/kit/styles/global.css` `body::before`: `mix-blend-mode: overlay` removed, plain `opacity`. `tokens.css`: `--base-opacity-grain` 0.6 → **0.05**, and the noise image is now white speckle (alpha = 8·noise − 4, so about half of the pixels are clear) instead of mid-grey for the blend (`--base-grain-image`). Still an inline SVG in a token, no image file, no network. The ui suite (3 runs, 1628 passed), `lint:style` and `npm run build` are green with this change.

**"Looks the same by eye" — measured, not yet compared by the owner.** Real Open session page, 1366x768, luminance of the free strip above the content (mean / standard deviation of the pixels): old overlay at the light core 70.5 / 5.96; new 0.04 → 63.6 / 5.36, 0.06 → 64.8 / 6.26 (0.05 chosen: sd about 5.8); no grain at all 61.5 / 4.59. So the grain amplitude matches (sd 5.8 vs 6.0), **but the old overlay also lifted the lit area by about +9 levels (+15 %) and the new layer lifts it only about +3** (at the right of the strip +2 vs +1). The light is therefore slightly darker than the owner saw. Images: `results/ui/u017_grain/tune/` (`old_overlay.png`, `K8_op0.04.png`, `K8_op0.06.png`, `none.png`). I did not compensate with the light tokens because they are the owner's exact values.

## Measurement (step 2): 60 s, real 3-lane conversation session
Real engine, real subtitle socket (about 4 stream frames per second from a speech file played at 1x: `cal_vi_x6.wav`, 78 s, made by repeating the calibration file; log_text false), real UI at 1366x768, headless Edge, screencast on and a `requestAnimationFrame` clock in the page (the U-015 method), `SystemInfo.getProcessInfo` for CPU (cpu time of the renderer processes over the window, in % of one core; no process killed by name, the browser was closed through its own handle). The variants are CSS injected over the built page (CSP bypassed for the test): **(a)** the previous CSS (overlay, 0.6, the old image), **(b)** the fix as built, **(c)** the grain layer removed. Script: `u017_grain` files `bench_<variant>_<run>.json`.

| run | renderer CPU % | GPU % | frames > 32 ms | longest gap ms | reconnect dialogs |
|---|---|---|---|---|---|
| a run1 (blend) | 32.0 | 40.1 | 2 | 33.4 | 0 |
| a run2 (blend) | 53.8 | 52.3 | 44 | 50.0 | 0 |
| **b run1 (fix)** | 67.5 | 23.4 | 0 | 16.8 | 0 |
| **b run2 (fix)** | 70.2 | 32.6 | **1** | **11 832.8** | 0 |
| **b run3 (fix)** | 32.5 | 20.4 | 0 | 16.8 | 0 |
| **b run4 (fix)** | 43.8 | 32.2 | 0 | 16.8 | 0 |
| c run1 (no grain) | 30.5 | 18.3 | 0 | 16.8 | 0 |
| c run2 (no grain) | 29.9 | 18.6 | 0 | 16.8 | 0 |
| d run1 (fix + `will-change: transform`, extra, not built) | 32.5 | 22.5 | 0 | 16.8 | 0 |
| d run2 (same) | 33.7 | 22.6 | 0 | 16.8 | 0 |

(Browser process about 30–38 % in every run. Each run had 3 lanes loaded and the Stop button on screen at the start and at the end of the window.)

## Result against the pass condition
- **Reconnect dialogs: (b) 0 in 4 runs. Met.** (a) and (c) also 0.
- **Frames > 32 ms: (b) must not exceed (c).** (c) has 0 in both runs; (b) has 0, 1, 0, 0. **Not met by the letter:** run 2 of (b) has one frame of 11.8 s (a stall of the page; same run: renderer CPU 70 %). I do not know whether it is the grain layer or the machine (the engine was decoding three lanes at the same time); it happened once in 10 runs, and in none of the 6 runs of (a), (c) and (d).
- **Not in the condition, but you should know:** (b) renderer CPU is bimodal, 32–44 % in two runs and 68–70 % in the other two, against 30 % for (c), so plain opacity is **not** free; (a) cost mostly GPU (40–52 % against 18 %) and, in one run, 44 slow frames (> 32 ms). Without blend the GPU cost is much lower (20–33 %) and slow frames are gone except the one stall.
- **A cheap candidate, measured only as variant (d):** `will-change: transform` on `body::before` (the layer is rasterised once and kept) gave renderer 32.5 and 33.7 % (as (c)), GPU 22.5 %, 0 slow frames, 0 reconnects, in 2 runs. It is **not applied**: you asked me to stop if (b) fails.

## Where it stands
Stopped as instructed. **Not done:** step 3 (10 re-shot screenshots with the fix) and the closing checkpoint. The source currently contains fix (b) (tests ×3 and build green); `ui/dist` is that build. Decisions for the owner: (1) accept (b) as it is (reconnects 0; one unexplained 11.8 s stall in 4 runs), (2) add `will-change: transform` (variant d) and re-measure, or (3) drop the grain layer (variant c), the safest for the frame budget but the light then shows more banding.

---

# Addendum 2, 19/11 — option (2) tried: STOPPED again (the pass condition is not met, and the project's motion budget forbids `will-change`)

## What was done
1. **`will-change: transform` on `body::before`** — built and measured. It is **not in the source now**: the existing test `ui/src/tests/motion_budget.test.ts` ("will-change is not used", rule of U-006c: nothing is promoted to a layer by hand, allow-list `WILL_CHANGE_ALLOWED_IN` empty) fails with it (1627 passed, 1 failed, 3 of 3 runs). Changing that test or its allow-list is the owner's decision (forbidden for me: do not edit a test to make it pass), so I removed the line again; ui ×3 = **1628 passed**, `lint:style` and `npm run build` green.
2. **Brightness compensation** (only `--base-light-core`): `#324769` → **`#374f74`** (about +10 % on each channel). Same page (Open session, 1366x768, light scheme), same strip above the content (x 280–560, y 6–38), mean luminance and standard deviation: approved build (overlay, 0.6) **70.54 / 5.96**; fix without compensation 64.04 / 5.64; **fix with compensation 69.83 / 6.44** (difference 0.7 level, within the 2 allowed). No other token changed. Images: `u017_grain/tune/old_overlay.png`, `fix0_core324769.png`, `fix1_core374f74.png`.

## Measurement (step 3): 9 interleaved runs, d c d d c d d c d, 60 s each
Same setup as the first round (real engine, real 3-lane conversation session, real subtitle socket at about 4 frames/s from `cal_vi_x6.wav`, screencast on, rAF clock, `SystemInfo.getProcessInfo`; nothing killed by name). **(d)** = the build with the grain (no blend, opacity 0.05) **and `will-change: transform` in the source**, **(c)** = the grain layer removed by injected CSS.

| run | renderer CPU % | GPU % | browser % | frames > 32 ms | frames > 50 ms | longest ms | reconnects |
|---|---|---|---|---|---|---|---|
| d 1 | 48.5 | 62.9 | 49.4 | 429 | 4 | 50.1 | 0 |
| c 1 | 45.8 | 38.6 | 53.0 | 24 | 0 | 33.4 | 0 |
| d 2 | 42.9 | 44.8 | 49.2 | 186 | 4 | 50.1 | 0 |
| d 3 | 44.6 | 47.7 | 49.8 | 167 | 2 | 50.1 | 0 |
| c 2 | 60.6 | 53.1 | 54.8 | 6 | 1 | 83.3 | 0 |
| d 4 | 45.6 | 43.0 | 51.8 | 199 | 2 | 50.1 | 0 |
| d 5 | 42.0 | 44.4 | 50.8 | 220 | 3 | 50.1 | 0 |
| c 3 | 48.7 | 42.6 | 57.5 | 4 | 0 | 33.3 | 0 |
| d 6 | 39.2 | 47.7 | 49.8 | 113 | 0 | 50.0 | 0 |

Medians: **(d)** renderer 43.8 %, GPU 46.3 %, frames > 32 ms **192.5** (range 113–429), longest frame 50.1 ms; **(c)** renderer 48.7 %, GPU 42.6 %, frames > 32 ms **6** (4–24), longest 83.3 ms. (Files `u017_grain/bench_e_final*.json` = d, `bench_c_final*.json` = c.)

## Result against the pass condition
- **(d) 0 reconnects: met** (0 in 6 runs; 0 in all 9).
- **(d) no frame longer than 1 s: met** (longest 50.1 ms). **No multi-second frame appeared in (d) or in (c)** — the 11.8 s stall of the first round did not come back, so it is not shown to be a separate problem.
- **Median of frames > 32 ms in (d) no higher than in (c): NOT met** (192.5 against 6). In (d) the frames come at a steady 33 ms (p99 33–50 ms) instead of 16.8 ms, i.e. the compositor works at half rate on this machine while the layer is there; GPU use is 4–24 points higher in (d).
- **Caveat on the machine state:** this round the machine was busier than in the first one (browser process about 50 % in every run, against about 30 %; even (c) shows 4–24 slow frames and one 83 ms frame, where it had 0 before), so the absolute numbers are not comparable with the first round. In the first round the same `will-change` rule, injected over the page on a quieter machine, gave 0 slow frames in 2 runs. The interleaving did its job: (d) is worse than (c) in every pair, so I take the difference as real on this machine.

## Contrast finding you must see (found while matching the brightness)
Sampling the **brightest 9x9 patch** of the strip (not the point I used in Phase B, `y = 14`) against the token colours: 

| build | brightest patch | muted text `#bcbbb6` (need 4.5) | progress outline `#959697` (need 3) | focus ring (need 3) |
|---|---|---|---|---|
| approved overlay build | `#395177` | **4.17** | **2.71** | 5.55 |
| fix, core `#324769` | `#35496a` | 4.72 | 3.06 | 6.28 |
| fix, core `#374f74` (compensated, as built now) | `#395175` | **4.19** | **2.72** | 5.57 |

So the look the owner approved already fell under AA at the very peak of the light for muted text and for the progress outline on the bare page; matching its brightness gives back the same two shortfalls (token core `#374f74`: muted 4.31, outline 2.80). My Phase B statement "0 measured failures" was sampled 22 px away from the peak and missed it. Nothing is drawn exactly on that strip (the content starts at 44 px), but muted text and the progress track on the bare page can sit near it on a short window. Options: keep the compensation and raise the muted colour and the progress outline a little, or take the uncompensated core `#324769` (4.72 / 3.06, passes, 6 levels darker than the approved look).

## State and decisions
- Source now: fix (b) (no blend, opacity 0.05, no layer promotion), light core `#374f74`. ui ×3 = 1628 passed, `npm run build` green. `ui/dist` = this build.
- **Not done (stopped, condition not met):** step 5 (10 re-shot screenshots) and the closing checkpoint.
- Decisions for the owner: (1) allow `will-change` for the grain layer (edit the allow-list of the U-006c test) and re-measure on a quiet machine; (2) drop the grain layer (c: no slow frames, the safest; the light shows more banding); (3) keep (b) without any promotion (first round: reconnects 0, one 11.8 s stall in 4 runs) and accept the cost; and, separately, (4) the brightness/AA trade-off above.

---

# Addendum 3, 19/11 — grain variant (e) measured, failed, grain REMOVED; brightness and contrast settled

## 1. Variant (e): the noise inside the `body` background stack
Built exactly as decided: `body::before` removed; `body { background-image: var(--page-grain), var(--page-light); background-attachment: fixed; }` (one declaration, both layers fixed, no blend, no `will-change`; the opacity is in the noise image: alpha 0.4·noise − 0.2). `motion_budget.test.ts` untouched. Measured 60 s per run, interleaved e c e e c e, same setup (real engine, real 3-lane conversation session at about 4 stream frames/s, real UI at 1366x768, screencast on, rAF clock, `SystemInfo.getProcessInfo`; nothing killed by name). The page reported 2 fixed background layers for (e) and 1 for (c).

| run | renderer CPU % | GPU % | frames > 32 ms | frames > 50 ms | longest ms | reconnects |
|---|---|---|---|---|---|---|
| e 1 | 54.2 | 52.3 | 33 | 0 | 33.4 | 0 |
| c 1 | 41.3 | 37.5 | 13 | 0 | 50.0 | 0 |
| e 2 | 39.1 | 35.6 | 22 | 0 | 33.4 | 0 |
| e 3 | 45.7 | 61.5 | 24 | 1 | 66.7 | 0 |
| c 2 | 28.6 | 81.7 | 4 | 0 | 33.4 | 0 |
| e 4 | 38.9 | 33.4 | 7 | 1 | 66.6 | 0 |

Medians: (e) renderer 42.4 %, GPU 44.0 %, frames > 32 ms **23** (33, 22, 24, 7); (c) renderer 35.0 %, GPU 59.6 %, frames > 32 ms **8.5** (13, 4). Files `u017_grain/bench_e_r2_*.json`, `bench_c_r2_*.json`. (A first attempt of this round produced no data: the fresh engine had no machine profile yet, `503 ERR_NOT_READY`; I opened the UI once to let it assess, then re-ran all six.)

- 0 reconnects: **met** (0 in all 6).
- No frame longer than 1 s: **met** (longest 66.7 ms; no multi-second frame in this round).
- Median frames > 32 ms of (e) ≤ 1.5 × that of (c): **NOT met** — 23 against 12.75 (1.5 × 8.5). Only two (c) runs, and the machine state still varies from run to run, but the decision rule was fixed in advance.

**Per your rule: the grain is removed entirely (variant c) and I tried no further variant.** In the source: `body::before`, `--page-grain`, `--base-grain-image` and the grain opacity token are gone; `body { background-image: var(--page-light) }`. The light may show faint banding.

## 2. Brightness and contrast
- `--base-light-core` kept at **`#374f74`**. With the grain gone the core strip reads 67.4 (approved build 70.54, same page, same strip; 3.1 levels lower than the target of 2: the grain itself had been adding about 2.5 levels). I did not touch other tokens to make up for it.
- `--color-text-muted` (through `--base-ivory-300`): `#bcbbb6` → **`#cccbc6`**. Progress-track outline on the page (`--base-line-progress`): alpha 0.56 → **0.66**. Nothing else changed (the dark subtitle scope picks up the new muted colour through the same base token).
- **Measured on the real app** (Open session, 1366x768, light scheme, after the changes, `u017_grain/tune/final_nograin.png`, 9x9 mean patches):

| point | page colour | text `#f4efe1` (4.5) | muted `#cccbc6` (4.5) | focus ring `#dcd6ca` (3) | progress outline (ivory 0.66 over `#1b273a`) (3) |
|---|---|---|---|---|---|
| brightest patch of the top band (x300–420, y8–40), at (336,36) | `#374e73` | 7.31 | **5.17** | 5.81 | **3.61** |
| y = 44, left margin x = 240 (bare page where the content starts) | `#304566` | 8.43 | 5.96 | 6.69 | 4.16 |
| y = 44, x = 336 | `#35455e` | 8.45 | 5.97 | 6.71 | 4.17 |

**All pass AA** at both points (the approved overlay build failed two of these at its brightest patch: muted 4.17, outline 2.71; see Addendum 2). Contrast of the muted colour on the frames and the sidebar rises with the lighter colour; the other token-level pairs of the earlier tables did not get worse.

## 3. Screenshots with the final build (10, step 3)
`results/ui/u017_shots/after_final/`: Open session ×5 and Session (conversation, 3 lanes) ×5, English, 1366x768 and 1920x1080 at 100 % and 125 %, 1280x720 at 150 %; same method as before (real engine, scripted transcript, light scheme). **Reconnect dialogs: 0 of 10** (checked in the page text at capture time and on every load; no retry was needed); **scrollWidth/scrollHeight: 0 of 10** with horizontal overflow or a page scrollbar. Not re-shot: the other screens and Vietnamese (their set in `u017_shots/after` was made with the earlier grain; the grain is a background-only layer, so only the light areas differ).

## 4. State
ui ×3 = **1628 passed**; `npm run build`, `lint`, `lint:style`, `lint:deps` green; `ui/dist` is the final build. Checkpoint: the `kit` block at the top of `ui/src/kit/index.ts` got the entry `kit-index-EXP-U017` (tokens, rim levels, status style, the three lessons: measure at the brightest patch, the grain cost, the CSP vs injected styles in tests). Nothing committed. Left over outside the repo: `%TEMP%\u017_before_build` (a copy of the baseline with a junction to `ui\node_modules`: remove it with `rmdir`, not recursively).
