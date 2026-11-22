# U-018 report: ui accepts contract 2.6.0 `punct` / `onnx_token_classifier`

## Files changed (ui/src)
- `logic/workflows/choose_session/entities.ts`, `manage_packs_ui/entities.ts`: `PackKind` + `'punct'`, `EngineType` + `'onnx_token_classifier'`.
- `manage_packs_ui/adapters.ts`: `PACK_KINDS`, `ENGINE_TYPES` extended.
- `manage_packs_ui/configs.ts`: `kindOrder` (punct last), `kindTexts.punct`.
- `logic/shared/i18n/texts_vi.ts` ("Dấu câu"), `texts_en.ts` ("Punctuation"): `packs.kind.punct`.
- Version pins 2.3.0 -> 2.6.0: `connect_engine/tests/contract_conformance.test.ts`, `shared/tests/contract_support.ts`, `shared/tests/frames_conformance.test.ts`. (Comments in `frames.ts`, `results.ts`, `check_machine_ui/configs.ts` still say v2.3.0; text only.)
- Tests: `manage_packs_ui/tests/{support,adapters.test,services_routers.test}`.
- No layout change, no screen change, no new library.

## Language list source
Select-session languages come from the engine: `adapters.getLanguageSupport()` (`GET /packs/languages`), not computed by the ui. So E-026 must guarantee the engine never adds `speech_languages`/`reachable` from `punct` packs. (The test fake `ui/src/tests/fake_language_support.ts` already counts only `asr` and `mt`.)

## Tests
Before: 1620 (per CLAUDE.md). After: 1623 passed, x3 runs. `npm run build`, `lint`, `lint:style`, `lint:deps` clean.
Bite: removing `'punct'` from `PACK_KINDS` makes 2 new tests fail (adapter, service); restored.

## Not checked
- Page rendering of a punct row in a real browser (service view tested; page component takes `kindText` as given).
- No installer carrying a real punct pack tried; no real engine answer.
- Checkpoint blocks per workflow not written beyond this list (no new files, only enum/config extensions).

## Checkpoint
Updated (text only) at the head of `manage_packs_ui/services.ts` and `choose_session/services.ts`: header fields, EXP-U018, EV-U018. After the edit: eslint clean, `npm test` once: 98 files, 1623 passed.
