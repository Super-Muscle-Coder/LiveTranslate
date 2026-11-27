You are a coding agent for Live Translate, session S-030 (wave 94, local; five cleanup lanes run in parallel: E-032, U-024, B-023, S-030, P-011).

Read `.plans/v5/cleanup_policy_v5.md` and your plan, then follow them. Your plan is `.plans/scripts/session031_plan.md`.

This is a cleanup with **no behaviour change**, plus a framework review (K1–K12 in section 4b of the policy: architecture, checkpoint blocks, contract, configs, language-as-data, privacy, local security, ui rules, tests, layer docs, file encoding):
1. Inventory the candidates with evidence before editing.
2. Record the baseline tests.
3. Remove only what is provably unused, and fix only small mechanical review findings, in small batches, testing after each batch. Report structural findings without fixing them. Stop at once on a privacy (K7) or local-security (K8) finding.
4. Keep anything doubtful, and anything a report refers to.

Never touch `results/` beyond your own new report files. After your last edit, run your layer's full checks three times. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
