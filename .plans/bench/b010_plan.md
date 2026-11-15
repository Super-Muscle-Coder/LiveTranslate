# Plan B-010 — bench, ON THE MACHINE (build pack mt-envit5 1.1.0 with the v3 glossary, prove equivalence)

Orchestrator v3, 15/11/2026 · v1.0 · Contract 2.2.0 (unchanged) · Lane B-010 (`.plans/lanes/wave42.toml`) · ~1-2 h, quiet machine. **Open when:** `git status --short` empty; `snapshot` taken with `wave42.toml`. Read first: `CLAUDE.md` (2-6, 9), `.plans/v3/s5_results.md`, `.contracts/data_schema.yaml` (`pack_manifest`, `glossary_file`, `pack_file_layouts`), `bench/workflows/build_pack/`, `bench/README*`, `engine/workflows/translate_text/` (read only: how the pack glossary and the user glossary combine).

## Why
v3 = envit5 + E-020 + the multi-word glossary. During v3 measurement the glossary sat in the user glossary store (`E:\LiveTranslate_work\engine_data_v3\glossary.json`). A fresh install has an empty user store, so the glossary must ship inside the translation pack as its default (`pack_manifest.glossary_file`, already in the contract). Nothing else changes: same model, same files.

## Work
1. **Find how 1.0.0 was built.** Locate the build_pack order/sources that produced `E:\LiveTranslate_models\packs\mt-envit5-1.0.0.zip` (bench results, pack README, earlier plans). Record what you found. If you cannot find it, stop and report; do not guess sources.
2. **Build `mt-envit5-1.1.0`** with `bench build-pack`, same sources and settings as 1.0.0, `version` 1.1.0, `glossary_source_file` = `E:\LiveTranslate_work\engine_data_v3\glossary.json` (already `list[glossary_table]`; check shape and both directions against the manifest `directions`). Output to a new folder `E:\LiveTranslate_models\packs_v3\`; copy the three other 1.0.0 zips (vad-silero, asr-vi-zipformer, asr-en-parakeet) there unchanged. Never modify `E:\LiveTranslate_models\packs\`.
3. **Byte check:** every model file in 1.1.0 (`model.bin`, vocab, spm, config) has the same SHA-256 as in 1.0.0; the only differences are `manifest.json` (version, glossary_file, files) and the glossary file. Table in the report.
4. **Equivalence (gate):** with a **new, empty** data root `E:\LiveTranslate_work\engine_data_b010` (no `glossary.json`), run `bench text-eval` importing the four `packs_v3` zips:
   - test set `E:\LiveTranslate_work\script_test_build\eval_sentences.jsonl` vi→en and en→vi → must equal `E:\LiveTranslate_work\out_s5\s5v3-{vi,en}-r0-*` translations **153/153**;
   - dev set (`E:\LiveTranslate_work\script\eval_sentences.jsonl`) vi→en and en→vi → must equal the `v3c` runs used in blind sheet 2 (`.plans/v3/m1_text_orders/order_v3c_{vi,en}_1.json` names the out dir) **170/170 and 174/174**.
   Compare `translation` strings exactly (script in `results/bench/b010_compare.py` or inline; paste counts). Any mismatch → stop and report the first 5 ids; do not change engine code (that is another lane).
5. Record the precedence you observed (pack default vs user store) in one or two sentences, from the code you read.

## Deliver
`results/bench/b010_report.md`: one-line conclusion; how 1.0.0 was built; 1.1.0 path, size, SHA-256; byte-check table; equivalence counts (4 lines); precedence note; **not checked**. Raw logs `results/bench/b010_*`.

## Do not
Write outside `results/bench/b010_*` and the out-of-repo folders named above. No code changes in `bench/`, `engine/`, `packaging/` (if build_pack cannot add a glossary, stop and report). No `git add/commit/push`. No downloads. Do not touch the test-set text beyond running text-eval on it.

## Stop and report when
1.0.0 sources unknown; glossary shape wrong; any byte difference in model files; any equivalence mismatch; build_pack refuses the order.
