# Session plan 015 — scripts, on the owner's machine (S-015: independent review of the S-012/S-013 screening)

Code: S-015 (v3) · Author: Orchestrator, 11/11/2026 · Version 1.0 · Contract 2.2.0 unchanged · Lane S-015 (`.plans/lanes/wave40b.toml`), **alone**, before wave 41 · Estimate 3-5 h · Windows, CPU.

**Why:** the owner asked for an independent check that the screening logic is correct and fair before the core decision is relied on. You did **not** write S-012/S-013; review them as an auditor. The decision rule and its outcome (no core passes S2) are in `.plans/v3/thresholds.md` and `.plans/v3/reinforce_plan.md`; your job is to find anything that makes the comparison unfair or wrong, not to defend or attack the outcome.

**Read first:** `CLAUDE.md`; `.plans/scripts/session012_plan.md`, `session013_plan.md`; `results/survey/s012_report.md`, `s013_report.md`, `s013_summary.csv`; `scripts/baseline/**`, `scripts/core_survey/**`; `bench/workflows/run_text_eval/**`, `bench/workflows/score_text_eval/**` (read only); `engine/workflows/translate_text/**` (read only: how the engine runs envit5).

## Write scope
`scripts/survey_review/**` (check scripts, optional) and `results/survey/s015_*`. Everything else read-only. Do **not** modify `scripts/baseline`, `scripts/core_survey`, `bench`, `engine`.

## Checklist (answer each with evidence: file:line, a command and its real output)
1. **Same input:** all systems (envit5 via engine `text-eval`, NLLB-600M, NLLB-1.3B, MADLAD-3B) used the same `eval_sentences.jsonl`, same sentence ids in the same order, same direction split; same `score_meta.jsonl`; same COMET checkpoint and chrF++ settings in `text-score`.
2. **Model input format** per official model cards: MADLAD `<2xx>` target token in the **source** (exact spacing); NLLB source language token + `</s>` and target language token as decoder prefix (check against the tokenizer's own `__call__` output for one sentence: tokens must match exactly); envit5 `vi: `/`en: ` prefix and output-prefix stripping.
3. **Output handling:** detokenisation, special tokens removed, no truncation at `max_decoding_length = 256` (report the longest output in tokens per run), no leftover language tags in translations (grep).
4. **Same pipeline for the baseline:** the engine path adds things the scripts do not (long-sentence split, prefix strip, glossary — empty in M1). Run **envit5 through the S-013 runner logic** (write a minimal envit5 family adapter in `scripts/survey_review/`, reuse the run-directory shape) on the same dev set, both directions, greedy, 2 threads; score with `bench text-score`; compare to the M1 engine numbers (chrF++, COMET) and report the per-sentence match rate of translations. A difference > 0.003 COMET in either direction is a finding.
5. **Quantisation fairness:** all candidates are int8 CTranslate2 — confirm compute type at load time for each (log it). Note any model loaded with a different compute type.
6. **Decoding fairness:** beam 1 vs beam 4 settings, `max_decoding_length`, `length_penalty`/`repetition_penalty` defaults identical across families.
7. **Timing method:** monotonic clock, warm-up discarded, one sentence at a time; then **re-time** one configuration per model (MADLAD b1 t2, NLLB-1.3B b1 t2, envit5 greedy t2, vi->en only) on a quiet machine, three repeats, report p50/p95 each. Record what else was running (Task Manager snapshot summary is enough).
8. **External sanity check:** compare our relative ordering with published FLORES-200 figures the Orchestrator collected (below). Our dev set is conversational, so absolute values differ; report only whether the **direction** of each difference agrees.
9. **Spot check:** 15 random sentences per direction: print source, reference, and the four systems' outputs side by side in `s015_spotcheck.md` (no judgement).

External figures (collected by the Orchestrator, 11/11/2026; FLORES-200 devtest; third-party measurements):
- envit5-translation CT2 int8, 300 sentences, beam 1: chrF2 vi->en 64.9, en->vi 60.9 (HF card `luigi000/envit5-translation-ct2-int8`).
- en->vi, full devtest (quickmt-en-vi card): NLLB-600M chrF2 57.27 / COMET-22 0.8695; NLLB-1.3B 59.04 / 0.8811.

## Report `results/survey/s015_report.md`
For each checklist item: OK / finding (severity: changes the decision / changes numbers but not the decision / cosmetic), evidence. A final section "Does any finding change the S2 outcome?" answered with numbers. Not-checked list. Do not edit thresholds, plans or the earlier results.

## Do not / stop
No `pip install`; no new models other than those already downloaded under `E:\LiveTranslate_models\`; no online translation services; no `git add/commit/push`. Stop and report if a check needs writing outside scope or a required file is missing.
