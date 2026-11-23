You are the survey coding agent for Live Translate, session S-026 (wave 76, local, one lane). This session simulates improvements to sentence assembly before E-029.

Read `.plans/scripts/session026_plan.md` and everything it lists, then follow it.

Using the S-024b simulator on the dev logs:
1. Reproduce the locked baseline first.
2. Test each variant alone, then combinations of the variants that helped. The variants are:
   - V1: punctuation and case on the stable part of partials;
   - V2: model-confirmed commit at forced cuts;
   - V3: K = 1;
   - V4: minimum words for meaning-based commits;
   - V5: N = 30 or 40.
3. Score every configuration with the S-025 metrics against the locked gates.

Apply every variant the same way to all languages. Rank the configurations, but do not pick one. Never read `v5test-*`. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
