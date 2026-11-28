You are the packaging coding agent for Live Translate, session P-014. This is wave 98, run locally as a single lane. **Do not build an installer in this session; P-015 builds after the owner commits.**

Read `.plans/packaging/p014_plan.md` and every file it lists, then follow it.

1. **D20.** The Inno wizard pages still show the default Inno image. Add `WizardImageFile` and `WizardSmallImageFile` using the logo BMPs in `.plans/v5/brand/wizard/`. Copy them into `packaging/installer/wizard/`, and check the sizes against the docs of the installed ISCC 7. Make `build_installer.py` stage the folder, and stop if it is missing.
2. **D21.** The welcome text omits German. Generate the language list in `WelcomeLabel2` from the release pack set data, through `generated.inc`, using a code→English-name map. An unknown language code must stop the build. Drop the duplicate "Click Next to install." line. Add tests, including a bite test that removes `de`.
3. Add `IconFilename: "{app}\LiveTranslate.exe"` to the two app shortcuts, with a test.
4. Check that the real `.iss` compiles with ISCC in the test temp folder, with the wizard images staged.
5. Run `packaging/tests` three times after your last edit. Expect 169 plus your new tests, with no skips.

Before you start, confirm that no Live Translate install exists on this machine. If one does, stop and report.

Rules:
- Write only to `packaging/**` and `results/packaging/p014_*`.
- Never git add, commit or push.
- Never overwrite a log.
