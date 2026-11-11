# Session plan 014 — scripts, on the owner's machine (S-014: context experiment on envit5)

Code: S-014 (v3 R1, wave 41) · Author: Orchestrator, 11/11/2026 · Version 1.0 · Contract 2.2.0 unchanged · Lane S-014, parallel with E-020 · Estimate 3-4 h · Windows, CPU.

**Read first:** `.plans/v3/reinforce_plan.md` (context screen, fixed before measuring), `scripts/core_survey/` (runner and matrix you will reuse; read only), `results/survey/s013_report.md`.

## Question
Does giving envit5 the previous sentence(s) of the same speaker improve translation (criterion C4)?

## Method (CTranslate2 directly on `E:\LiveTranslate_models\envit5_ct2_int8`, the model inside the engine pack)
- "Previous sentence" = the previous sentence **of the same language in the same topic** in `E:\LiveTranslate_work\script\eval_sentences.jsonl` (sentence_id prefix `t<n>-`); none for the first one of a topic.
- Variants (at most three):
  - **X0** no context. Must reproduce the engine v2 translations (`E:\LiveTranslate_work\out\v2-vi-1-*` and `v2-en-1-*`) for >= 95% of sentences; if not, stop and report (prefixing / decoding differs from the engine).
  - **X1** previous sentence as context: source tokens = `<lang>: ` + prev + " " + cur (one prefix, as the engine does); decoder `target_prefix` = tokens of X0's translation of prev (with the engine's output prefix if envit5 emits one). Output = generated text after the forced prefix.
  - **X2** as X1 with the two previous sentences.
- Greedy (beam 1), 2 threads, one sentence at a time, warm-up discarded; same run-directory shape as `bench text-eval`; score with `bench text-score` (unchanged).

## Write scope
`scripts/context_survey/**` and `results/survey/s014_*`. Read `scripts/core_survey/` (do not modify). Weights stay outside the repo.

## Tasks
1. Runner + tests (fake translator: prefix building, topic boundary, first-sentence case, forced-prefix stripping, manifest shape). Tests ×3; bites: cross topic boundary; forget to strip the forced prefix; wrong language prefix → red, then green.
2. Runs X0, X1, X2 × both directions; score; `results/survey/s014_summary.csv` (variant, direction, chrF++, COMET, terms, p50/p95, X0-vs-engine match rate).
3. Ten sentence pairs per direction where X1 differs from X0, in `s014_report.md`, without judging them.
4. Machine quiet for timings; record it. Do not apply the screen; the Orchestrator does.

## Do not / stop
As S-013. Stop if X0 does not reproduce the engine (>= 95%), a library is missing, or writing outside scope is needed.
