"""E-026: cờ sentence_assembly của environment_config (mặc định true từ E-030) và biến môi trường ghi đè do Main đọc."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
import main as engine_main  # noqa: E402

TOML = {"environment_config": {"sentence_assembly": False, "sentence_assembly_env_var": "LT_TEST_SA"}}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("LT_TEST_SA", raising=False)
    monkeypatch.delenv("LT_SENTENCE_ASSEMBLY", raising=False)


def test_engine_toml_default_is_on_and_env_var_is_named():
    env = engine_main.read_toml(engine_main.ENGINE_TOML)["environment_config"]
    assert env["sentence_assembly"] is True and env["sentence_assembly_env_var"] == "LT_SENTENCE_ASSEMBLY"
    assert engine_main.resolve_sentence_assembly() is True


def test_real_env_var_zero_turns_the_default_off(monkeypatch):
    monkeypatch.setenv("LT_SENTENCE_ASSEMBLY", "0")
    assert engine_main.resolve_sentence_assembly() is False


def test_toml_value_is_used_without_env():
    assert engine_main.resolve_sentence_assembly(TOML) is False
    on = {"environment_config": {**TOML["environment_config"], "sentence_assembly": True}}
    assert engine_main.resolve_sentence_assembly(on) is True


@pytest.mark.parametrize("raw, expected", [("1", True), ("true", True), ("ON", True), ("0", False), ("false", False), ("", False)])
def test_env_var_overrides_toml_both_ways(monkeypatch, raw, expected):
    monkeypatch.setenv("LT_TEST_SA", raw)
    on = {"environment_config": {**TOML["environment_config"], "sentence_assembly": True}}
    assert engine_main.resolve_sentence_assembly(TOML) is expected
    assert engine_main.resolve_sentence_assembly(on) is expected


def test_real_env_var_name_turns_the_flag_on(monkeypatch):
    monkeypatch.setenv("LT_SENTENCE_ASSEMBLY", "1")
    assert engine_main.resolve_sentence_assembly() is True


def test_garbage_env_value_is_an_error(monkeypatch):
    monkeypatch.setenv("LT_TEST_SA", "maybe")
    with pytest.raises(ValueError):
        engine_main.resolve_sentence_assembly(TOML)


def test_non_boolean_toml_value_is_an_error():
    with pytest.raises(ValueError):
        engine_main.resolve_sentence_assembly({"environment_config": {"sentence_assembly": "no", "sentence_assembly_env_var": "LT_TEST_SA"}})


@pytest.mark.parametrize("env, expected", [(None, True), ("1", True), ("0", False)])
def test_web_routers_hand_the_flag_to_translate_live(monkeypatch, tmp_path, env, expected):
    if env is not None:
        monkeypatch.setenv("LT_SENTENCE_ASSEMBLY", env)
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(tmp_path / "data"))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    try:
        routers = engine_main.build_web_routers(engine_main.EngineContext(config=config, event_log=event_log))
        assert routers["translate_live"]._service._config.sentence_assembly is expected
    finally:
        event_log.close()
