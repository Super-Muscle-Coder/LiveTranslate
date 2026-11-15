# Opening prompt — P-005 (ON THE MACHINE)

> Paste into a Claude Code session opened in `E:\LiveTranslate`, after B-010 is audited and committed, `git status --short` is empty, the snapshot is taken (`wave42.toml`) and no Live Translate is installed. Run alone, quiet machine. ~2-4 h. **One stop in the middle** (after work 2) for the owner to commit.

You are the packaging coding agent. Do exactly **`.plans/packaging/p005_plan.md`**. **Write only** `packaging/**`, `results/packaging/p005_*` and the `app_version` line of `engine/configs/engine.toml`. Read first: `CLAUDE.md` (2, 4, 5, 6, 9), the plan, `.plans/packaging/p004_plan.md`, `results/packaging/p004_report.md`, `results/bench/b010_report.md`.

Rules: no `git add/commit/push`; nothing outside the lane; no `taskkill /IM`; no signing; deletes only through `build_guard.safe_remove`. Do 1-2, then **stop and report "done with 1-2, waiting for commit"** with the file list; continue from 4 when told. Raw logs into `results/packaging/p005_*`. Final message: one-line conclusion, installer path + SHA-256 + size, smoke app/installer x3, upgrade from 2.0.0, glossary check, unittest x3, not checked.
