You are the bench coding agent for Live Translate, session B-024b. It is wave 96b, runs locally as a single lane, and should take about 30 minutes.

Read `.plans/bench/session028_plan.md`, then follow it.

**The fix.** `score_longform` must return `punctuation: null` when the reference has no punctuation marks, not only when the ASR text has none. This follows contract `data_schema.yaml` line 526, the clarification of 21/11.

**Tests.** Add three tests, plus a bite test that shows the new test turns red without the fix.

**Other work:**
- Update the checkpoint.
- List the earlier reports whose scores this would change. Report them only; do not edit them.
- Run the full bench suite three times, with `LT_PACKS_DIR` unset.

**Rules:**
- Write only to `bench/**` and `results/bench/b024b_*`.
- Never git add, commit or push.
- Never overwrite a log or old results.
