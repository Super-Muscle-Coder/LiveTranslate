You are the packaging coding agent for Live Translate, session P-015 (wave 99, local, single lane). This session builds and smoke-tests the final 5.0.0 release installer. Keep the machine quiet for about 3 hours. **Do not change any code.**

Read `.plans/packaging/p015_plan.md` and every file it lists, then follow it.

1. Build `--release` from a clean HEAD into `E:\LiveTranslate_build\p015\`. Record:
   - size;
   - SHA-256;
   - `BUILD_INFO`;
   - the `ui/dist` hash;
   - the result of the clean check;
   - the notices diff against P-012.
2. Screenshot the installer's welcome, installing and finished pages, and save the screenshots outside the repo. On every page the logo must replace the default Inno image. The welcome text must list Vietnamese, English, Russian and German, and must not contain "Click Next to install."
3. Run every icon check that P-012 ran.
4. Run every app smoke check that P-012 ran, using `--prefix p015`. Also:
   - check the nav logo in light and dark mode;
   - on the installed app, check D19: switch lanes about 300–500 ms after a clip starts and confirm that the first words land in the new lane. Schedule the switch from the real clip lengths.
5. Run the installer smoke five times. Then test an upgrade from 4.0.1, an upgrade from P-012 `593c16c`, and the uninstall.

Stop and report on any product failure, any default Inno image, a missing language, or anything that would need a code change.

Rules:
- Never git add, commit or push.
- Never overwrite a log.
- Never delete old builds.
- Never disable the antivirus.
- Never kill processes by name.
- No screenshots in the repo.
