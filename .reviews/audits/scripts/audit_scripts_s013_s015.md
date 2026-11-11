# Audit — S-013 (core screening) and S-015 (independent review of the screening)

11/11/2026, Orchestrator v3. Verdict: **S-013 Pass with condition (timings unusable); S-015 Pass.** The core decision stands: no candidate passes rule S2 (or S1); v3 keeps envit5.

## Re-checked by the Orchestrator (not testimony)
- S-015 item 4: envit5 run through the S-013 runner (`E:\LiveTranslate_models\s015_runs\envit5-g-t2-*`) vs the M1 engine run (`E:\LiveTranslate_work\out\v2-*-1-r0-*`): vi->en **170/170**, en->vi **174/174** identical translations; en->vi `text_score.json` overall chrF++ 52.159, COMET 0.87380, terms 18/37 = M1. The S-013 runner path is equivalent to the engine path, so the candidate-vs-v2 comparison is like for like.
- `git status --short` after S-015: only `results/survey/s015_*` and `scripts/survey_review/` new. S-013 files committed in `488727f` and unchanged.
- External figures (FLORES-200, third party; Orchestrator web research) agree in direction: NLLB-1.3B > NLLB-600M en->vi; envit5 >= NLLB-1.3B en->vi (published +1.9 chrF2; ours a tie). No published Vietnamese figure for MADLAD-3B was found.

## Testimony accepted with reasons
- S-015 items 1-3, 5, 6 (same inputs and scorer; NLLB tokens identical to the tokenizer's own output; MADLAD `<2xx>` matches sentencepiece; no tag leaks; int8 everywhere; identical decoding parameters). Evidence files: `s015_format_check.json`, `s015_paired.json`.
- Paired bootstrap (S-015): SE of COMET differences ~0.006-0.007; best en->vi candidate (MADLAD b4) +0.0040, short of +0.010. "Not demonstrated", not "proven worse"; recorded as such in the report.

## Conditions / open
- C1: all timings so far (M1, S-013, S-015) were taken on a non-quiet machine (Edge, AVG, WMI; envit5 210-241 ms in S-015 vs 94 ms in M1). Any decision that depends on latency (A6) needs a quiet-machine run with Edge closed and the antivirus scan idle. Not needed for the S2 outcome.
- C2: `check_scope` wave40b reported `ok: false` only because the snapshot was taken before the S-013 commit; accepted after checking `git status`.
- Beam asymmetry (candidates got beam 1 and 4, envit5 greedy only) favours the candidates; does not weaken the outcome.
