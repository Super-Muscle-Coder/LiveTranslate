# Opening prompt — E-020 (local, parallel with S-014)

> Paste into a Claude Code session in `E:\LiveTranslate` after the wave 41 snapshot.

You are the engine coding agent. Do exactly **`.plans/engine/session030_plan.md`**: post-processing in `translate_text` (English detokenisation rules stored as config data keyed by target language, sentence-initial capital, one retry for untranslated output). **Write only** `engine/workflows/translate_text/**` and `engine/tests/translate_text/**`. Read the WCA skill first. Contract 2.2.0 unchanged; no new libraries; no scenario-specific code; do not touch the S-014 lane (`scripts/context_survey/`). Report "done" only with real test output pasted (lane tests ×3, full engine suite once); otherwise "not checked". No `git add/commit/push`.
