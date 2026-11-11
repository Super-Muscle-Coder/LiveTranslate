# Session plan 013 — scripts, ON THE OWNER'S MACHINE (S-013: core model screening for v3)

Code: S-013 (v3, wave 40) · Author: Orchestrator, 11/11/2026 · Version 1.0 (replaces draft 0.1) · Contract 2.2.0, **unchanged** · Lane S-013 (`.plans/lanes/wave40.toml`), **alone** · Estimate: 4-8 h, most of it unattended download/convert/run · Windows, CPU only.

**Scope change since draft 0.1 (owner, 11/11/2026):** the project is non-commercial research on the owner's machine. Licence bans and the "no third-party conversion" rule were relaxed (`CLAUDE.md` sections 1 and 6, items 5 and 8). Licences are still **recorded**, not approved per model.

**Opening conditions:** `git status --short` empty; snapshot taken (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave40.toml snapshot`); machine quiet for the timed runs; network available for downloads. Read first: `CLAUDE.md` (4, 5, 6, 9), `.plans/v3/thresholds.md` (A6, A7, **Core selection rule S1-S5**), `.plans/scripts/session012_plan.md` and `results/survey/s012_report.md` (the NLLB-600M pattern you will reuse), `scripts/baseline/nllb_baseline.py`, `scripts/baseline/baseline_config.toml`, `bench/README_dev.md` (`text-eval`, `text-score`).

## Goal
Measure, with **one identical method**, candidate translation cores that the engine could run through its existing adapter type `ct2_seq2seq` (CTranslate2 `Translator`), so the Orchestrator can apply the core selection rule. This is screening on automatic metrics plus speed and memory. No engine integration, no pack, no contract change. Blind grading is done later by the owner on the selected core.

## Candidates (in this order; stop after the time box)
| # | Model (Hugging Face repo) | Params | How the direction is chosen | Notes |
|---|---|---|---|---|
| C1 | `google/madlad400-3b-mt` | ~3B, T5 | Source prefix `<2vi>` / `<2en>` (verify the token exists in the vocabulary; do not guess) | Same family as envit5 (prefix style). Expect ~12 GB download. |
| C2 | `facebook/nllb-200-distilled-1.3B` | 1.3B | `target_prefix` language token, codes `vie_Latn` / `eng_Latn` (as S-012) | Same family as the NLLB-600M baseline: shows the effect of size. |
| C3 (optional, only if C1 and C2 are done and time remains) | `facebook/nllb-200-3.3B` | 3.3B | as C2 | Upper point of the size ladder. |

Pin the full commit hash of each repo (HF API), as `scripts/survey/fetch_hf.py` does. Record the licence string from the model card and the licence file if present. **No other model.**

## Write scope
- **Write:** `scripts/core_survey/**` (new folder) and `results/survey/s013_*`. Everything else read-only. Weights and conversions under `E:\LiveTranslate_models\<model>_hf\` and `...\<model>_ct2_int8\` (outside the repo; never `git add`).
- **Environment:** run with the existing `scripts\survey` venv (as S-012) if it has `ctranslate2`, `transformers`, `torch`, `sentencepiece`, `huggingface_hub`. Missing library → **stop and report**. Memory measurement: use `psutil` if present in that venv; otherwise use the Windows API through `ctypes` (stdlib) to read the process peak working set. No `pip install`.

## Tasks
0. Environment and disk check (need about 30 GB free on `E:\` for C1+C2; 45 GB with C3). Record CPU, cores, RAM, Python, library versions in `results/survey/s013_env.txt`.
1. **Download** each candidate at a pinned commit; SHA-256 of every file; append to `results/survey/s013_models.jsonl` (name, repo, commit, licence string, size, SHA-256).
2. **Convert** to CTranslate2 **int8** with `ct2-transformers-converter --quantization int8` (exact command in the log; copy tokenizer files needed). Record converter version, output size on disk, SHA-256. Conversion failing for a candidate → record why and continue with the next one.
3. **Runner** `scripts/core_survey/core_baseline.py` (+ `core_config.toml`): generalise `scripts/baseline/nllb_baseline.py` (read it, do not modify it) with a per-family table in the config: `nllb` (target_prefix token) and `madlad` (source prefix token). Same output shape as `bench text-eval` (run directory, `sentences.jsonl`, `text_translation_result.json`, `text_eval_manifest.json` with exactly the ten keys in order, `environment.json`). One sentence at a time, monotonic `translate_ms`, one discarded warm-up sentence, `max_decoding_length = 256` (same as `engine/workflows/translate_text/configs.toml`), offline at run time (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`). **New vs S-012:** record in `environment.json` the process **peak working set (MB)** after the run, the model load time, the CT2 directory size on disk, beam size and thread count.
4. **Runs** on `E:\LiveTranslate_work\script\eval_sentences.jsonl` (the frozen development set, same file as v2 and NLLB-600M), both directions, for each converted candidate:
   - `beam 1, threads 2`; `beam 4, threads 2`; and `beam 4, threads 4` only if `beam 4, threads 2` has p95 > 1000 ms.
   - Labels: `<short>-<b1|b4>-t<2|4>-<vi|en>`, e.g. `madlad3b-b1-t2-vi` (must match `^[a-z0-9._-]{1,45}$`).
   - **Machine quiet.** Do not run anything else heavy at the same time. Close the browser if possible.
   - Time box: if a single run would take more than 20 minutes (estimate from the first 10 sentences), stop that configuration and record it as "too slow".
5. **Score** every run directory with `bench\.venv\Scripts\python bench\main.py text-score --input <order>` (`run_dir`, `meta_path = E:/LiveTranslate_work/script/score_meta.jsonl`). Do not modify bench.
6. **Summary table** `results/survey/s013_summary.csv`, one row per run: model, params, disk_mb, direction, beam, threads, chrF++, COMET, terms_correct, terms_total, translate_ms_p50, translate_ms_p95 (first sentence excluded), peak_ws_mb, load_ms. Include v2 and NLLB-600M rows copied from `.plans/v3/m1_text_results_v2.md` (mark them `source=m1`). **Do not apply the selection rule and do not interpret**; the Orchestrator does that.
7. **Tests** `scripts/core_survey/tests/` (no model needed): fake translator; both family adapters produce the right prefix / target_prefix per direction; sentence selection by language and order; manifest ten keys in order; warm-up not in results; label validation; peak-memory field present and integer. Run ×3. **Bites (three):** wrong prefix for one direction; warm-up leaks into results; manifest key order changed → each turns a test red; restore from a copy (no `git checkout`).
8. **Check:** `check_scope.py --lanes-file .plans\lanes\wave40.toml check`; `git status --short` shows only allowed files; no weights in git.
9. **Report** `results/survey/s013_report.md`: versions, pinned commits, SHA-256, conversion commands, the summary table, timings, bites, licences as recorded (one line per model), **not checked** list.

## Do not
Do not edit `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ bench/ packaging/`, old `results/`, `scripts/baseline/`, `scripts/survey/`. No other models, no online translation services, no weights in git, no `pip install`, no `git add/commit/push`, no loosened tests or thresholds.

## Stop and report when
A required library is missing; disk space is insufficient; peak RAM of a run exceeds 16 GB (stop the run, record, continue with the next candidate); `bench text-score` rejects a run directory; you would need to write outside the allowed paths; the MADLAD vocabulary has no `<2vi>`/`<2en>` token.

## Done when
Summary table has at least C1 and C2 for both directions (or a recorded reason why a candidate could not run); tests ×3 green; bites red then green; `check_scope` clean; report written. The Orchestrator re-runs one configuration of the selected candidate on Windows before blind grading.
