# Session plan 030 — engine (E-020: translation post-processing for v3)

Code: E-020 (v3 R1, wave 41) · Author: Orchestrator, 11/11/2026 · Version 1.0 · Contract 2.2.0, **unchanged** · Lane E-020 (`.plans/lanes/wave41.toml`), parallel with S-014 (scripts) · Estimate 3-4 h · Windows, local.

**Opening conditions:** `git status --short` empty; snapshot `check_scope.py --lanes-file .plans\lanes\wave41.toml snapshot`. Read first: `CLAUDE.md`, `.claude/skills/wca-implementation/` (Services, Configs), `.plans/v3/reinforce_plan.md`, `engine/workflows/translate_text/` (all files; the checkpoint block at the top of `services.py`).

## Why
On the dev set, envit5 output contains tokenisation artefacts in English (e.g. "is n't", "Do n't", "forty - seven", "2: 00", "$ 4,700,000"; about 9 of 170 vi->en sentences), lowercase sentence starts after glossary restore ("checkout: Late", "thoi gian hoan von ..."), and occasional untranslated output equal to the source ("Bye, yeah." -> "Bye, yeah."). These are fixable without changing the model or the contract.

## Write scope
`engine/workflows/translate_text/**` and `engine/tests/translate_text/**` only. Nothing else (no Main, no `engine/configs/`, no requirements, no contract).

## Tasks
1. **Detokenisation rules as data.** In `translate_text/configs.toml` add a table of regex rewrite rules keyed by **target language code** (no language name in Python code; convention 5). Initial `en` rules, each with a test from a real dev example:
   - space before English contractions: `(\w) n't\b` -> `\1n't`; `(\w) '(s|re|ve|ll|d|m)\b` -> `\1'\2`;
   - hyphen between numbers / words split with spaces: `(\w) - (\w)` -> `\1-\2`;
   - time with a space after the colon: `(\d): (\d{2})\b` -> `\1:\2`;
   - currency symbol followed by space before a digit: `([$€£]) (\d)` -> `\1\2`.
   No rules for `vi` (no artefacts observed). Unknown target language = no rules.
2. **Sentence-initial capital.** After restoring glossary terms: if the source text starts with an uppercase letter and the translation starts with a lowercase letter, uppercase that first letter (Unicode-aware; language-independent).
3. **One retry for untranslated output.** If the translation, normalised (casefold, collapse whitespace, strip punctuation at the ends), equals the normalised source **and** the source has >= 2 words, translate once more with `retry_beam_size` (new config value, 4). Keep the retry result if it differs; else keep the original. Same lock and timing rules as a normal translation; `translate_ms` covers both attempts.
4. **Order of steps** (document in the checkpoint block): translate -> strip prefix -> restore terms -> detokenise (target rules) -> capitalise -> untranslated check/retry (retry output goes through the same steps).
5. **Tests** (`engine/tests/translate_text/`): each rule with the dev example and a negative case (e.g. "rock 'n' roll" not changed wrongly, "2:00" unchanged, Vietnamese text untouched); capitalisation with Vietnamese diacritics ("thoi" -> "Thoi" with real diacritics); retry happens once, only when equal, only for >= 2 words, keeps the original if retry is equal; `translate_ms` includes the retry. Run the lane tests ×3 and the full engine suite once.
6. **Bites (four):** remove one rule; capitalise even when the source starts lowercase; retry without the word-count guard; retry twice → each red; restore from a copy.
7. **Check:** `check_scope.py ... check`; `git status --short` shows only allowed files.
8. **Report** `engine/workflows/translate_text` checkpoint block updated; summary in the session's final message with test counts (×3), bites, not-checked list.

## Do not
Change the contract, Main, other workflows, `bench/`, `scripts/`; add libraries; change `beam_size` (stays 1); add scenario-specific rules; `git add/commit/push`.

## Stop and report when
A rule needs information the workflow does not have (e.g. the target language at that point); a change would alter a contract type; tests outside the lane fail.
