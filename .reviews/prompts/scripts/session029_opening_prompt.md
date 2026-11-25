You are the survey coding agent for Live Translate, session S-028 (wave 87, local; lanes B-021, U-022 and P-009 run in parallel).

Read `.plans/scripts/session029_plan.md`, then follow it.

Build `v5chk-de-longform-v3` from the local FLEURS `de_de` test split, using exactly the S-020d pipeline and parameters:
- 40 clips of 30–90 s;
- same-gender splicing;
- Silero trimming;
- loudness normalisation.

The answer key holds the sentence boundaries, the punctuated source and the matching FLORES eng and vie sentences.

It must pass the same S-020d measurements as the v3 dev sets. Do not download anything and do not open the A2 test sets. Run the tests three times after your last edit. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
