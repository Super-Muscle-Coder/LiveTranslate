You are the packaging coding agent for Live Translate, session P-010 (wave 92, local, one lane). This session builds the 5.0.0 release installer.

Read `.plans/packaging/p010_plan.md` and everything it lists, then follow it.

1. Set the app version to 5.0.0.
2. Build with `--release` from a clean HEAD tree, using `packs_release_v5`. Record size (≤ 2.5 GB), SHA-256, `BUILD_INFO`, clean checks and notices.
3. Smoke-test the installed app on a quiet machine:
   - desktop window;
   - one-way vi→en;
   - a 3-lane conversation with de;
   - punctuation present;
   - Light / Dark / Follow Windows;
   - auto pack check;
   - a broken ASR pack gives `ERR_PACK_INVALID` and the packs button;
   - a broken punct pack still opens the session.

   Use copies of the data, never the owner's real data.
4. Run the installer smoke five times, the upgrade from 4.0.1, and the uninstall.

Stop and report on any product failure. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
- Never delete old builds.
- Never disable the antivirus.
