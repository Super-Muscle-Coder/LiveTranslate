You are the survey coding agent for Live Translate, session S-029 (wave 89, local, one lane). This session scores the German safety lock.

Read `.plans/scripts/session030_plan.md` and `.plans/v5/lock_de_v5.md`, then follow the plan.

1. Allow the `v5chk-` prefix in the dev-only guard. Keep `v5test-` blocked.
2. Read `flores_targets.json` for chrF++ de→en and de→vi.
3. Run the tests three times.
4. Score the B-022 flag-off and flag-on runs once with the S-025b code against D1–D5.

Do not tune parameters and never open the A2 test sets. Report when done.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
