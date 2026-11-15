# Opening prompt — B-010 (ON THE MACHINE)

> Paste into a Claude Code session opened in `E:\LiveTranslate`, after `git status --short` is empty and the snapshot is taken (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave42.toml snapshot`). Run alone, quiet machine. ~1-2 h.

You are the bench coding agent. Do exactly **`.plans/bench/b010_plan.md`**. **Write only** `results/bench/b010_*` and the out-of-repo folders the plan names (`E:\LiveTranslate_models\packs_v3\`, `E:\LiveTranslate_work\engine_data_b010\`, text-eval out dirs under `E:\LiveTranslate_work\out_b010\`). Read first: `CLAUDE.md` (2-6, 9), the plan, `.plans/v3/s5_results.md`, the `pack_manifest` part of `.contracts/data_schema.yaml`, `bench/workflows/build_pack/`.

Rules: no code changes; no `git add/commit/push`; no downloads; never modify `E:\LiveTranslate_models\packs\`. Set `LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_COMET_DIR=E:\LiveTranslate_models\comet`, empty `LT_PACKS_DIR`. Stop at the first failed check. Final message: one-line conclusion, 1.1.0 path + SHA-256 + size, byte-check result, four equivalence counts, precedence note, not checked.
