# Codebase cleanup after v4 — wave 59 (five lanes, one per layer)

Written 20/11/2026 by the Orchestrator at the owner's request. Contract 2.3.0 unchanged. Delivered build: 4.0.1 (`9f9f53e`).

| Lane | Layer | Prompt |
|---|---|---|
| C-001 | `engine/` | `.reviews/prompts/cleanup_v4/c001_engine.md` |
| C-002 | `ui/` | `.reviews/prompts/cleanup_v4/c002_ui.md` |
| C-003 | `packaging/` | `.reviews/prompts/cleanup_v4/c003_packaging.md` |
| C-004 | `bench/` | `.reviews/prompts/cleanup_v4/c004_bench.md` |
| C-005 | `scripts/` | `.reviews/prompts/cleanup_v4/c005_scripts.md` |

This is a deliberate exception to the two-lane rule in `lanes.md`, approved by the owner on 20/11. Each lane writes **only inside its own layer** and its own `results/cleanup/c00N_*` files. No lane touches a shared file of another layer.

## Goal

Four review levels per layer, then a cleanup restricted to what is proven unused.

1. **Architecture.** The code is organised per WCA (engine, bench, packaging, scripts) or iWCA (ui), as the skills require:
   - Main as composition root, with no business logic and no workflow calls at runtime;
   - workflows split into Configs / Entities / Adapters / Services / Routers;
   - no workflow importing another workflow's internals;
   - for ui: the logic / kit / screens zones and their dependency rules.
2. **Protocols 07 and 08** of the skill (checkpoint and operation). Every workflow, and every kit or screens unit for ui:
   - has the checkpoint block in the required frame (position, fields, wording rules);
   - has a checkpoint that matches the current code.

   Find any missing, stale or malformed blocks.
3. **Contract match.** Compare the code against `.contracts/api_contract.yaml` and `.contracts/data_schema.yaml` (2.3.0). Look for:
   - every declared endpoint, type and field that is missing in code;
   - every one present in code but not declared;
   - fields sent across a boundary that are not in the declared type;
   - error codes and `shared_values` copies out of sync;
   - workflow status (`đã_hoàn_thiện`) out of step with reality.
4. **Dead code and stale tests.** Find files that are no longer used: modules nobody imports, tests for removed behaviour, superseded scripts, orphan fixtures, leftover scaffolding.

## Two phases — deletion only after approval

**Phase 1 (read-only).** Write `results/cleanup/c00N_findings.md` with four sections, matching the four levels. Each finding gives a file and line, what is wrong, and the evidence.

For level 4, write a **deletion candidate table**. Each row must show:
- the file;
- why it is believed unused;
- **two independent checks**, for example:
  - (a) grep for every reference by module name, file name and symbol across the whole repo, including configs, PyInstaller spec, Vite config, test discovery and string-based imports;
  - (b) run the layer's test suite or build with the file temporarily renamed and restore it afterwards, or show it is unreachable from Main or the entry points;
- the risk (low / medium / high).

If in doubt, the file stays (mark it "keep — unsure").

Then **STOP** and report. The Orchestrator reviews the list with the owner and replies with the approved rows.

**Phase 2 (after approval only).**
1. Delete exactly the approved rows, nothing else.
2. Fix level-2 problems: add or repair checkpoint blocks so they match the code. Text only; no behaviour change.
3. Do **not** fix level-1 or level-3 problems in this wave unless the Orchestrator approves a specific item. They become later sessions.
4. Run tests after the deletions. The count must equal the count before minus the deleted tests, with 0 new failures. Show the arithmetic.
5. Write `results/cleanup/c00N_report.md`, then the checkpoint.

## Never delete

- Logs, notes, `NOTES`, checkpoint blocks, comments that record a decision or a lesson, `results/**`, `.plans/**`, `.reviews/**`, `.docs/**`, `.contracts/**`.
- **Untracked files.** Only git-tracked files may be deleted, so every deletion can be recovered from history. Check with `git ls-files --error-unmatch <file>`.
- Anything outside your own layer.
- Engine fixtures or audio used by e2e or by bench, even if they look unused inside the engine: bench and packaging smoke may load them by path.
- A test because it fails. A failing test is a finding, not dead code (prohibition 11).

## Rules for every lane

- Read first: `CLAUDE.md`, the skill (`wca-implementation`, or `iwca-implementation` for ui) including `07` and `08`, then the two contract files.
- Never `git add/commit/push/rm/stash/checkout/reset/clean`. Delete with ordinary file deletion only after approval. No `git worktree`. Do not kill processes by name.
- Run only your own layer's tests. Do not `pip install` or `npm install` (no dependency changes in this wave).
- Five lanes run at once, so the machine is busy:
  - engine e2e and real-model tests are **not** run by C-001 in this wave;
  - the owner runs the engine full suite once after all lanes finish (`LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_PACKS_DIR=E:\LiveTranslate_models\packs`; baseline 2600 passed + 3 skipped on 19/11).
- Screenshots are not needed. If you take any, they stay local and are never committed.

## Stop and report

- A file is used only through a dynamic path you cannot resolve.
- A deletion would need a change in another layer.
- A contract mismatch looks like a real product bug. Report it; do not fix it.
