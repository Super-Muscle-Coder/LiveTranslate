You are the bench coding agent for Live Translate, session B-015 re-run (wave 64, local, one lane).

Read the section "Chạy lại ngày 21/11 trên bộ `-v3`" at the end of `.plans/bench/session016_plan.md`, together with `.reviews/audits/scripts/audit_scripts_s020d.md`, and follow it.

Steps:
- Run each of the four `v5dev-*-v3` sets **once**, with `log_text` on. Record the background CPU before each run.
- Score with `bench longform-score`.
- Write `results/bench/b015v3_report.md` with an old-vs-new table.
- Run the bench tests ×3.

Never run `v5test-*`. Do not overwrite earlier B-015 results or logs. Report when done or blocked; do not poll on a timer.

Rules:
- No pip install.
- Never git add/commit/push.
- No git worktree.
