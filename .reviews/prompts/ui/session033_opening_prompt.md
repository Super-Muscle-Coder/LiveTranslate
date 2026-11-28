You are the ui coding agent for Live Translate, session U-026 (wave 96b, local). It runs in parallel with B-024b.

Read `.plans/ui/session033_plan.md` and every file it lists, then follow it.

**Task.** Replace the "Live Translate" text at the top of the side navigation with the app logo.
- The logo is blue `#207CC7` in light mode and white `#FFFFFF` in dark mode, set through a new token `--color-brand-mark`.
- The preferred method is a `mask-image` of the logo coloured by that token.
- Keep the accessible name "Live Translate".
- The logo must show when the navigation is collapsed.

**Tests.** Update the tests that look for the text so they look for the accessible name instead, and list every one you change.

**Visual check.** Take screenshots of light, dark, collapsed light and collapsed dark. Save them outside the repo, in `E:\LiveTranslate_work\u026_screens\`.

**Final check.** Run test, lint, lint:style, lint:deps and build three times after your last edit, with `NO_COLOR=1`. Record the new `ui/dist` hash.

**Rules:**
- Write only to `ui/**`, `results/ui/u026_*` and the screenshot folder.
- Do not run engine tests. Do not open the installed app.
- Never git add, commit or push.
- Never overwrite a log.
- Never delete a test.
