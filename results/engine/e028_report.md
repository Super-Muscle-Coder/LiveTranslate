# E-028 report (engine, contract 2.7.0, local)

## Changes per file (engine/)
- `workflows/manage_settings/entities.py`: `ui_theme` added to `SETTINGS_KEYS` (13, after `subtitle_theme`), `SETTINGS_KEYS_ADDED_IN_V2_7`, `_v2_7_defaults`, validation with shared `THEMES`, `UserSettings.ui_theme`, `as_dict`, `default_settings`.
- `workflows/manage_settings/configs.toml`: `default_ui_theme = "system"`.
- `workflows/export_diagnostics/entities.py`: `USER_SETTINGS_KEYS` + `ui_theme`.
- `workflows/*/services.py`: checkpoint notes (manage_settings, export_diagnostics).
- Tests: new `tests/manage_settings/test_manage_settings_v2_7.py`; edited `ms_support.py`, `test_manage_settings.py`, `test_manage_settings_v2.py`, `tests/contract/test_manage_settings_contract.py`, `tests/export_diagnostics/test_export_diagnostics.py`.

## Pins updated
- `tests/contract/test_contract_config.py`: `CONTRACT_VERSION` 2.7.0, test renamed `..._pin_is_2_7_0_...`.
- `configs/shared_values.toml` line 1: (2.7.0).
- 12-key pins: `ms_support.VALID`, defaults expectation in `test_manage_settings.py`, test name in `test_manage_settings_v2.py`, docstrings in entities.
- Left as-is (historical E-027 comments): `configs/engine.toml`, `main.py`, `README_dev.md` mention 2.6.0.

## Tests
- manage_settings + export_diagnostics + contract + main: 445 passed, x3.
- Full engine suite (`LT_PACKS_DIR`, `LT_MODELS_DIR` set): 2737 passed, 8 skipped, 0 failed (31 min).
- Bites (all caught, then restored): remove default fill for old files; derive `ui_theme` from `subtitle_theme`; drop `ui_theme` from export_diagnostics.

## Notes
- Router returns 400 ERR_VALIDATION (not 422) for missing/unknown `ui_theme`; existing behaviour kept.

## Not checked
- Cause of 8 skips (previous run reported 6); not investigated.
- Last 3x pass overlapped with the full-suite run in time.
- No UI/bench interaction tested.
