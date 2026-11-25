You are the ui coding agent for Live Translate, session U-020 (wave 85, local, one lane).

Read `.plans/ui/session027_plan.md` and `.plans/v5/u020_findings.md` first, then follow the plan.

Fix the four issues from the owner's web acceptance:
1. Selected items in `SegmentedControl`, `ChoiceToggles` and `SideNav` use a lapis fill: `#3164a3` light, `#2f6db5` dark, no ring.
2. Navigation header: the title starts the row and the collapse button sits on the same row and line as the expand button. Both buttons are about 30% larger through tokens, with a thin separator line under the header (lapis in light, white in dark).
3. The range slider is drawn with tokens in both modes, so the dark track is no longer white.
4. The packs are verified automatically once in the background after connecting. After import or remove there is no automatic re-check: new packs show "Not checked", and failures show "Could not check".

Do not change the contract, preload models or use localStorage. Run the full ui tests three times, lint and build after your last edit. Then stop for the owner.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
