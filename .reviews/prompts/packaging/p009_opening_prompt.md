You are the packaging coding agent for Live Translate, session P-009 (wave 87, local; lanes B-021, U-022 and S-028 run in parallel).

Read `.plans/packaging/p009_plan.md`, then follow it. This session prepares 5.0.0. Do not build the release installer.

1. `--release` always rebuilds `ui/dist`, and the dist hash goes into `BUILD_INFO`.
2. Assemble `packs_release_v5` by copying packs (v4 release, 3 German, punct) and record SHA-256s. Required languages come from config, with `de` added.
3. Install `requirements-nodeps.txt` with `--no-deps` in the build venv, and run the clean checks: no torch, onnxruntime and tokenizers present.
4. Make notices complete, with `unresolved` empty, and diff them against 4.0.1.
5. Build one trial installer and run `smoke_installer.py` five times from clean to investigate the first-install failure.
6. Record the installer size (≤ 2.5 GB).

Run the packaging tests three times after your last edit. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
- Never delete old packs or builds.
- Never disable the antivirus.
