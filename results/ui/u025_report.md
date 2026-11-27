# U-025 report (ui, wave 96): N7 and the doc debt D1-D5

Contract 2.8.0 untouched. Nothing committed or pushed. No git worktree. Written only in `ui/**` and `results/ui/u025_*`.
(One slip: `git mv` staged a rename; I unstaged it with `git restore --staged`. The tree is unstaged.)

## D1 (N7): classification and result

| File | Verdict | Where |
|---|---|---|
| `screens/pages/session/mic_access.ts` (128 lines) | logic | types in `choose_session/entities.ts` (`MicFacts`, `MicEvent`, `MicIssue`, ...); functions in `choose_session/services.ts`; Routers methods `initialMicFacts`, `micFactsReducer`, `micIssueOf`, `probeNoticeOf`, `startNoticeOf` |
| `screens/pages/session/session_clock.ts` (27) | logic | same Services; Routers `sessionStartMs`, `formatElapsed`. Test moved to `choose_session/tests/session_clock.test.ts` (only the import path changed) |
| `screens/pages/session/record_state.ts` (22) | **kept in screens** | it maps `SessionView` + `SubtitleBoardView` to the kit type `RecordState`; logic may not import kit (R1), and splitting off the non-kit part would leave an empty shell. Reason also written in the `navigation.ts` checkpoint |

Screens now call `useLogic().chooseSession.*` (`use_session_setup.ts`, `SessionClockChip.tsx`); `SessionPage.tsx` imports `MicIssue` as a type from the Routers. `lint:deps` ok. Main wiring unchanged (the new methods are on the existing Routers).
Test support: fakes of `chooseSession` in `screens/pages/session/tests/support.tsx` and `u006d.test.tsx` take the real rules from `src/tests/mic_rules_support.ts` (outside screens, so R8 holds). No expectation changed; only import paths. Files touched outside the three: 6 (well under 15).
Added `choose_session/tests/mic_rules_routers.test.ts` (2 tests).

**Tests:** before 1721 (baseline, my first run after the edit also 1721), after 1723 (+2). None deleted.

## D2: checkpoints
`kit/index.ts`: entries `kit-index-EXP-U019`..`U023` (lapis, gold and left bar removed, 4 language colours, chosen-cell colours, fold flash, N8 button, key-hint colour, each with the test that keeps it). `main.tsx`: `main-EXP-U019-U023` (applyTheme, autoVerify) and `main-EXP-U025`. `screens/navigation.ts`: note that mic_access/session_clock moved.

## D3
`connect_engine/services.ts:49` "pinned at 2.3.0" -> 2.8.0. Grep for other `pinned at` found none. Remaining "2.3.0" / "2.6.0" in `choose_session` and `manage_packs_ui` checkpoints are dated history ("U-013 ... data_schema 2.3.0", U-018) and are left.

## D5: 9 workflows against 2.8.0
- Wrong sentence fixed: `manage_settings_ui` EXP "user_settings has twelve fields" -> had twelve, thirteen since U-019B (`ui_theme`).
- **Not fixed, only reported:** `manage_packs_ui/services.ts` has no checkpoint entry for U-020 (auto-verify state kept in logic; only a code comment); `manage_settings_ui` has no checkpoint entry for U-019B (theme, 13 keys); `punct_pack` appears only in U-018 notes. I did a targeted read (grep of versions and field counts) rather than a full read of every block: **the full read of all 9 blocks was not done**.

## D4
`ui/README_dev.md` (new, about 45 lines).

## Final checks
Logs `results/ui/u025_final_*` (first cycle), `u025_last_*` (cycle after the last edit), `u025_retry_test_*`, `u025_flake_main_u007b.log`.
- lint, lint:style, lint:deps, build: exit 0 in all 6 cycles.
- `npm test -- --run`: **not 3/3 green in any cycle.** Results: final 1,fail,1 -> run 2 failed (`main_u007b`, a 5 s timeout); last: runs 1,2 pass, run 3 failed (`subtitle_board.test.tsx`, "500 draws" perf test); retry: run 1 failed (same `subtitle_board` test), runs 2,3 pass. Every failure is a 5 s timeout in a timing-heavy test; each other run is 1723/1723. `main_u007b.test.tsx` alone: 10/10 green. Cause not proven: three other lanes (B-024, P-013, S-031) ran at the same time on this machine. I did not change any timeout or test.
- Count of green full runs: 6 of 9 (final 2, last 2, retry 2).

**`ui/dist` hash** (sha256 of the sorted `sha256sum` of every file, same value after every build): `8e5c0954bd3fe02d365e2fa4be94f333f897250fa087b0a70eddc927d41f1160`. mtime of `u025_last_build_3.log` 16:14:51, later than the last source edit.

## K1-K12 (for what was touched)
K5/K8: no configs or routes touched. No other finding; K7/K8 stop conditions not met.

## Not checked
- Three consecutive green full runs (see above); re-run the suite on a quiet machine.
- Full read of all 9 workflow checkpoints.
- Behaviour in a real browser/app (not opened, per the plan).

## Checkpoint block
```
// ===WCA-CHECKPOINT===
// layer: ui, session: U-025, date 2026-11-27
// EXP: pure page rules (mic facts, session clock) live in choose_session Services and reach screens through Routers; record_state stays in screens (kit type).
// EXP: tests of screens that need these rules in fakes import them from src/tests/mic_rules_support.ts.
// EVIDENCE: 1723 tests; lint x3, lint:style x3, lint:deps x3, build x3 exit 0; test runs show intermittent 5 s timeouts (see report).
// ===
```
