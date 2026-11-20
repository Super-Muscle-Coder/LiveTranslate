# C-003 report — `packaging/` cleanup, Phase 2 (20/11/2026)

Approved by the Orchestrator: D-1, D-2, D-4, D-5; level-2 text fixes; two UNSOLVED_PROBLEMS entries. D-3 deferred to v5; D-6 to D-8 kept; K-1, K-2 left as an accepted exception; no contract change for `launcher_desktop` importing `main`.

## Changes (all in git-tracked files; no file deleted, no file added except this report)

| Item | File | Change |
|---|---|---|
| D-1 | `installer/LiveTranslate.iss` | removed unused `LockedApp=` custom message |
| D-2 | `build_installer.py` | removed unused `import os` |
| D-4 | `tests/test_build_guard.py:285` | `recs, bad =` → `recs, _ =` |
| D-5 | `smoke_portable.py:25` | usage text: `[--skip-engine-run]` → `[--results FILE]` (the real option) |
| K-3 | `installer_logic.py` checkpoint | wording now vi/en/ru, route through English, seven packs |
| K-4 | `smoke_installer.py` checkpoint | "bốn gói" → seven (`EXPECTED_PACKS`) |
| K-5 | `engine.spec` checkpoint | removed the "no hidden-import" contradiction |
| K-6 | `LiveTranslate.iss` checkpoint | added P-004…P-007 facts (English-only, `[InstallDelete]`, seven packs) |
| K-7 | `build_installer.py`, `build_portable.py` checkpoints | `--reuse-ui-dist`, `DEFAULT_PACKS`, link to PROB-001 |
| K-9 | `build_installer.py` checkpoint | `UNSOLVED_PROBLEMS`: `packaging-PROB-001` (ui/dist reuse by mtime), `packaging-PROB-002` (first run of a fresh exe fails, 4 of 4). Each has one attempt that only records the finding; `next_suggested` filled. PROB-002's suggestion about antivirus is a guess, marked as unproven. |

`last_updated_by/at` set to `coding-agent@2026-11-20#C003` on the six checkpoint blocks touched. Only checkpoint comments and the items above changed; no behaviour change.

Not done by decision: D-3 (v5), D-6, D-7, D-8 (kept), K-1, K-2 (accepted exception), A-5 (no contract change).

## Tests

* Before: 135 OK. Deleted tests: 0. Expected after: 135 − 0 = 135.
* After: `py -3.11 -m unittest discover packaging\tests` → `Ran 135 tests in 57.248s — OK`. 0 new failures.
* All 16 checkpoint blocks re-parsed with PyYAML after the edits: all valid, all five header fields and four sections present.
* Not run: the real build, the installer smoke, `smoke_portable` (need ISCC, packs and a full build; not part of this wave).

## Checkpoint

Checkpoint blocks are the edited ones above; no new block was created. Nothing was committed or staged (`git diff --stat` shows 8 files, 49 insertions, 23 deletions). Git warns that LF may become CRLF for `engine.spec` and `test_build_guard.py` on next touch; I did not change line-ending settings.
