# P-014 report (wave 98, local, single lane)

No installer built, installed or removed. Before starting: no Live Translate install on the machine (no uninstall registry entry, no `%LOCALAPPDATA%\Programs\LiveTranslate`).

## Wizard image sizes vs ISCC 7 docs
- `ISetup.chm` could not be opened: `hh.exe -decompile` produced no files (no 7-Zip either). **Sizes were not checked against the CHM text.**
- Evidence used instead: ISCC 7 `whatsnew.htm` confirms `WizardImageFile`/`WizardSmallImageFile` accept `.bmp`/`.png` and the multi-size list; the brand README lists the sizes. ISCC 7 compiled all 15 files with no error and no warning (`p014_iscc_compile.log`).
- Large (7): 164x314, 192x386, 246x459, 273x556, 328x604, 355x700, 410x797. Small (8): 55x55, 64x68, 69x69, 83x80, 92x97, 110x106, 119x123, 138x140.
- Unconfirmed: whether 69x69 is on Inno's official small-size list. It is declared anyway (a size not matching a DPI step is only unused). Owner can drop that one line if wanted. No image was redrawn or edited; BMPs copied byte for byte from `.plans/v5/brand/wizard/`. The test checks that each file's header size equals its name.

## `.iss` changes
- `[Setup]`: `WizardImageFile=` (7 files) and `WizardSmallImageFile=` (8 files), paths `wizard\...` relative to the `.iss`.
- `WelcomeLabel2`: hard-coded "Vietnamese, English and Russian" replaced by `{#WelcomeLanguages}`; the trailing "Click Next to install." removed. Privacy and WebView2 sentences kept.
- `[Icons]`: `IconFilename: "{app}\LiveTranslate.exe"` on the Start Menu and Desktop app shortcuts. Licence shortcut unchanged.
- Checkpoint note added.

## Welcome text generation
`installer_logic.welcome_languages(packs)` takes the languages of `asr` packs, orders them by `required_languages` in `pack_set.toml`, maps codes to English names via `LANGUAGE_NAMES` (vi, en, ru, de), and joins as "A, B, C and D". Unknown code, or no ASR language, raises `PackSetError`. `build_installer.py` calls it right after scanning packs (stops before the long build), and passes the result to `render_generated_inc(..., welcome_languages=...)`, which writes `#define WelcomeLanguages`. `build_installer.py` also stops if `installer/wizard/` is missing or has no BMP, and copies it next to the `.iss` in the stage.

## Tests
New `packaging/tests/test_p014.py` (14 tests): `.iss` declares every wizard file and each exists as a BMP; every BMP in the folder is declared; header size equals file name; build stops when the folder is missing; build copies the folder; 4 languages for the release set; **bite: dropping `asr-de` removes "German"**; unknown code stops; no ASR stops; punct languages add no names; `generated.inc` carries the list and the `.iss` hard-codes no language name; "Click Next" gone; shortcut `IconFilename` on exactly the two app shortcuts, not the licence one.
Updated: `test_installer_logic.py` (new keyword), `test_iss_data_root.py` (stages `wizard\`, defines `WelcomeLanguages`; it compiles the real `.iss` with ISCC 7).
Separate full compile with ISCC 7, no `/Q`, wizard images staged: successful, no warning or error (`p014_iscc_compile.log`).

## Final run x3 (after the last edit): `py -3.11 -m unittest discover -s packaging\tests -v`
| Log | Result | mtime |
|---|---|---|
| p014_unittest_1.log | Ran 183, OK | 2026-11-29 08:51:25 |
| p014_unittest_2.log | Ran 183, OK | 2026-11-29 08:52:03 |
| p014_unittest_3.log | Ran 183, OK | 2026-11-29 08:52:34 |
183 = 169 + 14. No skips (summary line has no `skipped=`).

## Not checked
- How the images look in the real wizard (welcome, finish and header pages), and how they scale at other DPI: P-015.
- Welcome text rendered on screen; Start Menu/Desktop icon in a real install: P-015.
- Image sizes against the CHM text (see above).

## Checkpoint
- Files written: `packaging/installer_logic.py`, `build_installer.py`, `installer/LiveTranslate.iss`, `installer/wizard/*.bmp` (15), `tests/test_p014.py`, `tests/test_installer_logic.py`, `tests/test_iss_data_root.py`; `results/packaging/p014_*`.
- Nothing staged or committed. `git status` shows only these changes.
