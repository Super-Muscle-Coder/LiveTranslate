You are the engine coding agent for Live Translate, session E-028 (wave 73, local, one lane). This is a small session.

Read `.plans/engine/session038_plan.md` and everything it lists, then follow it.

Do three things:
- make `manage_settings` store and return the new `ui_theme` key of contract 2.7.0, with the default in `configs.toml` and old `settings.json` files filled in on read;
- add `ui_theme` to `export_diagnostics`;
- update every engine contract version pin from 2.6.0 to 2.7.0.

Add the listed unit tests and bite tests. Run the named test folders three times, then run the full engine suite once with `LT_PACKS_DIR=E:\LiveTranslate_models\packs`.

Do not change the contract, `ui/` or `bench/`. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
