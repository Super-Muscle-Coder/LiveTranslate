# E-019 report (engine, on this machine)

Only `engine/tests/**` and `results/engine/e019_*` were written. No product code changed.

1. **F1** — `test_a_relative_path_with_a_real_folder_is_a_400_and_creates_nothing` in `engine/tests/translate_live/test_text_translation.py`: chdir to tmp, real `sub/`, `output_path="sub/out.json"` -> 400 `ERR_VALIDATION`, no port touched, no file created. The bare-name case is kept.
2. **glossary_enabled** — new `engine/tests/translate_live/test_text_translation_glossary.py`: real `TranslateTextRouter` (fake model, existing settings-read mechanism) behind the real `TranslateLiveRouter.run_text_translation`. true -> the term goes through placeholder `TERM1` and is restored; false -> no placeholder, no user-glossary lookup. Settings read once per run.
3. **Mutation** (`e019_mutations.txt`): `if not os.path.isabs(path):` -> `if False:` made only the F1 test RED (1 failed, 48 passed). Restored from a backup copy; `git status` shows `adapters.py` unmodified.
4. **Runs** (`e019_new_1..3.txt`): `test_text_translation.py` + glossary file + `tests/main/test_main_translate_text.py`: 73 passed x3. Full suite not run (no product change).
5. **check_scope wave37**: E-019 lane contains only the 6 files above.
