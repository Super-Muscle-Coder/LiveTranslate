You are the packaging coding agent for Live Translate, session P-013 (wave 96, local; it runs in parallel with U-025, B-024 and S-031). This session does not build, install or uninstall anything.

Read `.plans/packaging/p013_plan.md` and every file it lists, then follow it:

1. **D10.** Add checkpoint blocks to the 7 listed files. Keep `probe.spec` runnable.
2. **D11.** Escape the `\L` in `assemble_packs.py`, then confirm that every `.py` file in `packaging/` compiles under `-W error::SyntaxWarning`.
3. **D12.** Add a `--prefix` option to `p010_app_smoke.py` and `p010_upgrade_check.py`. The default `p010` must keep the old file names. Add tests for both the default and a custom prefix.
4. **D13.** Report any unused entries in `requirements-build.txt`. Report only; do not change the file.
5. Run `packaging/tests` three times after your last edit. Expect 164 plus your new tests, with nothing skipped.

Before you start, confirm that no Live Translate install exists on the machine. If one does, stop and report. Do not uninstall it yourself.

Rules:
- Write only to `packaging/**` and `results/packaging/p013_*`.
- Never git add, commit or push.
- Never overwrite a log.
