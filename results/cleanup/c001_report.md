# C-001 — Engine cleanup, Phase 2 report

Wave 59, lane C-001, layer `engine/`. 20/11/2026. Approvals came from the Orchestrator reply after `c001_findings.md`.

## Done

| Item | Change | Files |
|---|---|---|
| D-3 (approved) | Removed `Guard.own_origins` (3-line property, 0 references). | `engine/cross_cutting/web_server/guard.py` |
| D-1, D-2 | **Kept**, as ruled. Nothing touched. | — |
| Merge `desktop_shell` | 3 per-file blocks → 1 block, in `services.py`. `adapters.py`, `config.py` now start at their first import. All 3 original notes copied verbatim, plus 1 new note recording the merge. `component: cross_cutting`. | `desktop_shell/services.py`, `adapters.py`, `config.py` |
| Merge `native_dialogs` | 4 per-file blocks → 1 block, in `routers.py`. All 4 original notes verbatim, plus the merge note. `component: cross_cutting`. | `native_dialogs/routers.py`, `adapters.py`, `config.py`, `services.py` |
| Reshape `UNSOLVED_PROBLEMS` (4 entries) | Each now has `id`, `description` (original text, unchanged), `status: resolved`, `attempts[]`, `next_suggested`. Attempt 1 records what the original agent did; attempt 2 (agent `coding-agent@2026-11-20#C001`) records the Orchestrator ruling and the test pointers. None deleted. | see below |
| `assess_machine` header | `last_updated_by` / `last_updated_at` updated; one NOTE added saying the body already covered D-1 and D-3 and only the header was stale. | `workflows/assess_machine/services.py` |
| `shared_values.toml` | Line-1 comment "(2.0.0)" → "(2.3.0)". No value changed. | `engine/configs/shared_values.toml` |

The four resolved entries:

| New id | Component | Test pointers in the block |
|---|---|---|
| `cross_cutting.desktop_shell-PROB-001` | desktop_shell | `tests/desktop/test_desktop_shell.py`, `test_main_desktop.py` |
| `cross_cutting.native_dialogs-PROB-001` | native_dialogs (origin check) | `tests/native_dialogs/test_native_dialogs.py::test_all_three_entries_refuse_a_window_outside_our_origin_and_touch_nothing` and the related origin tests |
| `cross_cutting.native_dialogs-PROB-002` | native_dialogs (real dialogs) | `tests/native_dialogs/test_native_dialogs.py`; opt-in `tests/e2e/test_e2e_desktop.py` (needs `LT_DESKTOP_E2E=1`, not run) |
| `cross_cutting-PROB-001` | process_qos | `tests/process_qos/test_process_qos.py`, `test_main_process_qos.py` |

Honest limit, stated inside each block: these entries are closed **by the Orchestrator's ruling**, not by new evidence. A real window navigating to a foreign page, real file dialogs, and the real-machine power-throttling comparison were not verified by me.

`process_qos.py` header (author/date) was also bumped because its block changed. `EVIDENCE.result` there ("xem báo cáo phiên 014") was left as is; it was not in the approved list.

## Decisions I made, for the Orchestrator to confirm

1. `workflow:` values were **not renamed** (`cross_cutting.desktop_shell`, `cross_cutting.native_dialogs`, `cross_cutting`, `cross_cutting.web_server`). Renaming was not approved. Because the id prefix must equal `workflow`, the new ids carry the dotted prefix.
2. Where each merged block lives: `desktop_shell/services.py` (lifecycle) and `native_dialogs/routers.py` (the bridge, which already carried a block).
3. The 4 entries stay in `UNSOLVED_PROBLEMS` with `status: resolved` (as ruled), where protocol 07 would move them to `EXPERIENCES` and delete them. A later pass can convert them.

## Not done, by instruction

- Main/CLI wording (finding 1.6): Orchestrator matter.
- EXPERIENCES id renames (2.7, 2.8): not renamed, audits reference them. No new EXPERIENCES ids were created.
- Findings 2.3 (`component: process_qos` / `safe_io` / `app`, `workflow:` names), 2.6, 2.10, 1.7, 1.8, 3.9: unchanged, still open as listed in `c001_findings.md`.
- `web_server/app.py` checkpoint does not mention the `own_origins` removal; its header was not approved for change.

## Tests

Command (same as baseline, no e2e, no `LT_*` variables):

```
engine\.venv\Scripts\python -m pytest engine\tests -q --ignore=engine\tests\e2e -p no:cacheprovider
```

| Run | Passed | Skipped | Failed |
|---|---|---|---|
| Baseline (before any change) | 2556 | 16 | 0 |
| After Phase 2 | 2556 | 16 | 0 |

Arithmetic: no test file was deleted, so expected = 2556 − 0 = 2556; actual 2556; 0 new failures (152.25 s).

Checkpoint check after the edits: 24 blocks before, 19 after (2 + 3 per-file blocks merged away); all 19 parse as YAML after removing the `# ` prefix, 0 parse failures. `desktop_shell` 1 block (1 PROB, 4 notes), `native_dialogs` 1 block (2 PROB, 5 notes), `process_qos` 1 PROB, `assess_machine` 4 notes; no file has two blocks; every entry has the five header fields and the four sections.

## Diff scope

`git diff --stat -- engine`: 11 files, 112 insertions, 116 deletions; all comment/TOML-comment text except the 4-line `Guard.own_origins` removal. Other lanes' changes in `bench/`, `packaging/`, `scripts/`, `ui/` are not mine.

## Checkpoint

The checkpoint blocks above are the checkpoint for this lane: each changed block carries `last_updated_by: coding-agent@2026-11-20#C001` and a NOTE (`written_at: 2026-11-20`) describing the change. No new UNSOLVED_PROBLEMS. No git add/commit/push was run.
