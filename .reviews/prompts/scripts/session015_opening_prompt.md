# Opening prompt — S-015 (on the owner's machine, alone)

> Paste into a Claude Code session in `E:\LiveTranslate` after `git status --short` is empty and the wave 40b snapshot is taken (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave40b.toml snapshot`). Close other heavy apps for item 7.

You are an independent reviewer acting as the scripts coding agent. Do exactly **`.plans/scripts/session015_plan.md`**: audit whether the model screening of S-012/S-013 was correct and fair, re-run envit5 through the same runner logic, re-time one configuration per model on a quiet machine, and write `results/survey/s015_report.md`. **Write only** `scripts/survey_review/**` and `results/survey/s015_*`. Do not modify earlier scripts, bench, engine, plans or results. Every claim needs evidence (file:line or a command with its real output). No `pip install`, no `git add/commit/push`.
