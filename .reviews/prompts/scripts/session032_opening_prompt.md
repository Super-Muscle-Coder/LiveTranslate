You are the scripts coding agent for Live Translate, session S-031 (wave 96, local). It runs in parallel with U-025, B-024 and P-013.

Read `.plans/scripts/session032_plan.md` and everything it lists, then follow it.

**Part A.**
- Add the venv note to `scripts/survey/README_survey.md`.
- Do the K5 config-key check. Report only.
- Run all 13 suites three times after your last edit. The expected total is 403.

**Part B: read-only analysis.** In the 3-lane sessions of P-010 and P-012, a German segment landed in the en lane. Find out how often lanes are misassigned in the evidence we already have, and where in the timeline it happens. Read the engine code, without changing it, to explain the mechanism, then classify the cause. Propose a fix for the next release. Do not write the fix.
- If any script is needed, it goes in `scripts/lane_switch_review/` and reads only `results/`.
- Use segment ids and timestamps only. Never print test-set sentences.
- Stop and report at once if the evidence shows segments or translations being lost, not just misassigned.

Do not run the engine or engine tests, and do not open the installed app.

Rules:
- Write only to `scripts/**` and `results/survey/s031_*`.
- Never `pip install`.
- Never git add, commit or push.
- Never overwrite a log.
