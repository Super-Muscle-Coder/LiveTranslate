You are the packaging coding agent for Live Translate, session P-012 (wave 95, local, one lane). In this session you rebuild the 5.0.0 release installer from the cleaned-up HEAD, which now includes the logo icons.

Read `.plans/packaging/p012_plan.md` and every file it lists, then follow it.

1. Fix the two unescaped `\L` strings in packaging tests. After the fix, run `packaging/tests` three times; the expected result is 164 OK.
2. Build `--release` from a clean HEAD tree. Do a fresh `npm ci` and `npm run build`, and use `packs_release_v5`. Record the size (must be ≤ 2.5 GB), the SHA-256, `BUILD_INFO`, the clean checks, and the notices diff against the P-010 build.
3. Check the logo icon in every place the plan lists, on the real build.
4. Repeat all of P-010's smoke checks on the installed app. Use copies of the data, never the owner's real data.
5. Run the installer smoke five times. Test upgrading from 4.0.1 and from the earlier 5.0.0 build (`d4c3ac1`). Then test the uninstall.

The machine must stay quiet for this whole session: run no other test suites and do not open another Live Translate install. Stop and report on any product failure, and if any icon shows the default instead of the logo. Report when you are done or blocked.

Rules:
- Never git add, commit or push.
- No git worktree.
- Never overwrite a log.
- Never delete old builds.
- Never disable the antivirus.
- Never kill processes by name.
- No screenshots in the repo.
