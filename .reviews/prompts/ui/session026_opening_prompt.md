You are the ui coding agent for Live Translate, session U-019 phase B (wave 84, local, one lane).

Read `.plans/ui/session026_plan.md` and everything it lists, then follow it.

Apply the owner-approved two-mode theme (U-019A round 3, values only from `results/ui/u019_final_tokens.txt`) to the app:
- token sets for light and dark;
- a Light / Dark / Follow Windows setting stored in `ui_theme` through `manage_settings`, with no localStorage;
- `subtitle_theme` removed from the UI but round-tripped unchanged on PUT;
- the three unthemed components themed;
- the ui contract pins moved to 2.8.0.

No gold and no left language bar. Add automated contrast and ΔE tests. Run the full ui tests three times and the build after your last edit.

Then stop for the owner's visual acceptance. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
