# S-030: scripts cleanup (wave 94) — report

27/11/2026 · scripts · contract 2.8.0 · conservative, no behaviour change. Nothing added to git; nothing in `results/` touched except the new `s030_*` files.

## 1. Inventory (before editing)

Method: own AST scan (no pyflakes/vulture in the venvs, no `pip install` allowed) over every `scripts/**/*.py` (venv and `__pycache__` excluded): (a) unused imports, (b) module-level def/class/constant whose name occurs only once in the whole corpus (`scripts`, `bench`, `engine`, `packaging`, `.reviews`, `.plans`, `results`: py/md/toml/txt/json/yaml/spec/iss). Greps for debug prints, `breakpoint`/`pdb`, TODO/FIXME/XXX, commented-out code, `*.bak/*.orig/*.tmp/*~`.

| Path | Kind | Evidence | Proposal |
|---|---|---|---|
| `a0_data/a0_stats.py:2` `hashlib` | unused import | no Name use in file | removed |
| `l2arctic_t7/build_t7.py:46` `hashlib` | unused import | idem | removed |
| `punct_survey/eval_perf.py` `REGISTRY` (in `main`) | unused import | idem; no importer of it from this module | removed |
| `punct_survey/eval_perf.py:69` `import tokenizers` | import for side effect | has `noqa: F401` and a comment (baseline RSS) | **kept** (intentional) |
| `punct_survey/eval_quality.py` `align`, `cut_after`, `norm_words` | unused imports | idem; no module imports them from `eval_quality` | removed |
| `punct_survey/models_xlmr.py` `Path` | unused import | idem | removed |
| `punct_survey/s024_extra.py` `lat_summary` | unused import | idem (other modules import it from `s024_metrics`, not from here) | removed |
| `punct_survey/s024_run.py` `itertools` | unused import | idem | removed |
| `punct_survey/s024_tables.py` `datetime`, `statistics` | unused imports | idem | removed |
| `punct_survey/s024_timing_state.py` `statistics` | unused import | idem (`datetime` is used) | removed |
| `ru_survey/ru_fetch.py` `urllib.request` | unused import | only the import line mentions `urllib`/`request` | removed |
| `soak/analyze_soak.py` `field` | unused import | idem | removed |
| `survey/s002_check_norm.py:12` `tomllib` | unused import | the `tomllib` uses are inside the `CHILD_CODE` string, which has its own import | removed |
| `survey_review/run_envit5.py` `os` | unused import | idem | removed |
| `punct_survey/punct_core.py:18` `PUNCT_KINDS` | dead constant | 1 occurrence in the whole corpus (incl. `results/`, `.reviews`, `.plans`) | removed |
| `dataset_tools/tests/test_dt.py` `Path` | unused import in test | idem | removed (no test removed) |
| `soak/tests/test_analyze_soak.py` `copy` | unused import in test | idem | removed (no test removed) |
| debug `print` | — | grep: none; the `print`s are CLI/progress output (e.g. `s006_librispeech.py`) | none |
| commented-out code, TODO/FIXME | — | grep: none | none |
| `*.bak/*.orig/*.tmp/*~`, empty dirs | — | `find`: none | none |
| stale contract-version comments | — | only dated headers of generated tables (`s027_tables.py` "2.7.0", `s029_tables.py` "2.8.0") describing the run they report | **kept** (historical record of the run) |
| `s002_main.py:16-18` comment on COMET/numpy | comment | describes a venv fact at S-002 time; not verifiable now | **kept, doubtful** |
| whole scripts / dirs | — | none removed: every script is under the rule "a report names it" or could not be disproved | none |
| `UNREF_DEF` hits in `tests/` | false positives | pytest/unittest collect them by name | ignored |

D-4: `grep -rn v3_script_tool scripts` returns nothing. No script in `scripts/` calls `.reviews/tools/v3_script_tool.py`. Not edited (Orchestrator zone).

## 2. Framework review K1–K12

| # | Applies to S-030? | How reviewed | Result | Fixed / proposed |
|---|---|---|---|---|
| K1 WCA architecture | no (outside layer) | — | n/a | — |
| K2 iWCA | no | — | n/a | — |
| K3 checkpoint blocks | no (no workflows in `scripts/`) | — | n/a | — |
| K4 contract | no (scripts are not an interface point; `a0_data` has `test_answer_key_contract.py`, which stays green) | ran the suite | pass | — |
| K5 configs | partly (`config.toml` per tool) | not cross-checked key by key | **not checked** | see §6 |
| K6 language as data | policy says engine/ui/bench/packaging; scripts are survey tools that name `vi/en/ru` by design | grep `== "vi"` etc. | listed (about 20 literal tuples such as `("vi", "en", "ru")` in `punct_survey`, `context_survey`, `core_survey`, `de_survey`, `a0_data`); all survey data lists, none is product logic | not a violation, no change |
| K7 privacy | no (engine only) | — | n/a | — |
| K8 local security | no | — | n/a | — |
| K9 ui | no | — | n/a | — |
| K10 tests | yes | grep `skip`; all 13 suites report 0 skipped | the only `pytest.skip` calls are conditional on data or model not present on the machine (`a0_chk`, `a0_v2`, `answer_key_contract`, `s024b`); here the data exist, so they run. Reasons still correct. No duplicate or never-run tests found by name scan; test names mention old versions only as history of the session that wrote them | none |
| K11 layer docs | yes | read `README` commands: `dataset_tools` (venv path, pytest), `log_tools` (`py -3.11 -m unittest discover -s scripts\log_tools\tests`), `survey` (venv), `soak`. Ran the test commands that exist with the venvs that exist | `survey` venv runs every suite except `dataset_tools`; this is **not stated** in the READMEs (only `dataset_tools` and `log_tools` say how to run tests). `.claude`/policy mention a venv hint "or the venv the README names" | **proposed**: add one line to `scripts/survey/README_survey.md` on which venv runs which suite (not done: texts of reports and READMEs are conservative here) |
| K12 encoding | yes | script reading the first 3 bytes of all 169 `.toml/.json/.yaml/.py/.md/.txt/.csv` in `scripts/` | **no BOM**. Line ends mixed in the tree (37 files CRLF, 132 LF) under `.gitattributes` `* text=auto`; my edits kept each file's own EOL | none |

No K7/K8 finding (not in scope of this lane), so no stop.

## 3. Done

| Batch | Files | Change |
|---|---|---|
| 1: unused imports (non-test) | 14 files (table above) | removed the names |
| 2: unused imports (test) and dead constant | `test_dt.py`, `test_analyze_soak.py`, `punct_core.py` | removed |

Total: 16 files, 7 insertions / 15 deletions per `git diff --stat`. Compiled all with `py_compile`; re-run of the AST scan finds only the intentional `tokenizers`.

## 4. Tests deleted

None. (Counts unchanged.)

## 5. Baselines and final numbers

| Suite | Venv | Baseline | Final ×3 |
|---|---|---|---|
| `punct_survey/tests` | `scripts\survey\.venv` | 133 | 133 / 133 / 133 |
| `a0_data/tests` | survey | 33 | 33 ×3 |
| `log_tools/tests` | survey (stdlib `unittest` style) | 20 | 20 ×3 |
| `asr_survey/tests` | survey | 25 | 25 ×3 |
| `baseline/tests` | survey | 16 | 16 ×3 |
| `context_survey/tests` | survey | 18 | 18 ×3 |
| `core_survey/tests` | survey | 21 | 21 ×3 |
| `de_survey/tests` | survey | 7 | 7 ×3 |
| `l2arctic_t7/tests` | survey | 5 | 5 ×3 |
| `ru_survey/tests` | survey | 6 | 6 ×3 |
| `soak/tests` | survey | 40 | 40 ×3 |
| `survey/tests` | survey | 36 | 36 ×3 |
| `dataset_tools/tests` | `scripts\dataset_tools\.venv` | 43 | 43 ×3 |
| **Total** | | **403** | **403, 0 failed, 0 skipped, ×3** |

Logs: `results/survey/s030_final_run1.txt`, `s030_final_run2.txt`, `s030_final_run3.txt` (new files, none overwritten). The baseline was recorded in this conversation (not saved to a file).

## 6. mtime

Last source edit: 2026-11-27 10:03:08 (`test_dt.py`, `test_analyze_soak.py`, `punct_core.py`); the other 13 edited files 10:03:00. Final run logs: run 1 10:03:44–10:04:58, run 2 10:04:58–10:06:11, run 3 10:06:12–10:07:22 (+07:00), so all are newer than every edited file.

## 7. Not checked

- No import of the edited scripts that need unavailable data or models (e.g. `eval_perf`, `ru_fetch`, `run_envit5`, `s002_check_norm`, `build_t7`, `a0_stats`, `s024_*` tables) was **run**; they were compiled (`py_compile`) and the removed names confirmed unused by AST scan. A name that is used only through `exec`/dynamic strings would not show in an AST scan; grep found none.
- K5: `config.toml` keys vs. code reads in `scripts/*` not compared key by key.
- Scripts without a test directory (`survey_review/`, parts of `survey/`) are not executed.
- Name-frequency scan counts a name used only in a comment or report as "used"; so more dead code may remain (kept on purpose, doubtful).
- `dataset_tools` and `survey` pip dependency lists not checked for unused packages (policy: only report).

## 8. Checkpoint

```
S-030 | scripts cleanup | wave 94 | contract 2.8.0
Status: done, no behaviour change.
Edited: 16 files under scripts/ (14 unused imports, 2 test-file imports, 1 dead constant PUNCT_KINDS). No test removed.
Kept (doubtful): eval_perf `import tokenizers` (intentional), s002_main.py comment on COMET venv, dated table headers.
D-4: no script in scripts/ refers to v3_script_tool.py.
Tests: 13 suites, 403 passed, 0 failed, 0 skipped, final x3 (logs results/survey/s030_final_run{1,2,3}.txt).
Proposal: one README line stating which venv runs which suite (survey venv vs dataset_tools venv).
Not git-added, no worktree, no log overwritten, results/ untouched apart from s030_* files.
```
