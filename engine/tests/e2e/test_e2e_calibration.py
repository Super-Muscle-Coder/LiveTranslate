"""Đầu-cuối thật của translate_live.run_calibration (E-008 Việc 4): gói thật, đoạn cắt từ test_wavs của nhà phát hành, theo thời gian thực.

Bật bằng:  $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
           engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_calibration.py -m e2e -s -q
Số in ra là số đo thật của máy đang chạy (ghi vào NOTES); test chỉ kiểm hình dạng và độ hợp lý, không đặt ngưỡng hiệu năng.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))

from machine_support import context_with_calibration_dir, make_calibration_dir  # noqa: E402
from test_replay_e2e import PACKS  # noqa: E402

pytestmark = pytest.mark.e2e

CALIBRATION_TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
REALTIME_SLACK_S = 20
CALIBRATION_PASSES = 3  # translate_live/configs.toml
TIER_ORDER = ("below_minimum", "minimum", "recommended")  # thấp -> cao, như TIER_NAMES của assess_machine


@pytest.fixture(scope="module")
def live_env(e2e_dirs, tmp_path_factory):
    import main as engine_main

    packs_dir, models = e2e_dirs
    root = tmp_path_factory.mktemp("e2e_cal") / "data_root"
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    clips_dir = make_calibration_dir(models, root.parent / "calibration")
    routers = engine_main.build_web_routers(context_with_calibration_dir(engine_main.EngineContext(config=config, event_log=event_log), clips_dir))
    for pack in PACKS:
        archive = Path(os.environ.get("LT_PACK_ARCHIVES_DIR") or packs_dir) / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        label, body = routers["manage_packs"].import_pack_http({"archive_path": str(archive)})
        assert label == 200, body
    yield routers, config
    event_log.close()


def test_run_calibration_on_real_packs_gives_plausible_numbers_in_real_time(live_env):
    routers, config = live_env
    began = time.monotonic()
    label, result = routers["translate_live"].run_calibration({"tuning": CALIBRATION_TUNING})
    elapsed = time.monotonic() - began
    print("\ncalibration_result:", json.dumps(result, ensure_ascii=True), f"\nwall time {elapsed:.1f} s")
    assert label == 200, result
    assert result["tuning"] == CALIBRATION_TUNING
    assert [c["language"] for c in result["clips"]] == ["vi", "en"]
    for clip in result["clips"]:
        assert set(clip) == {"language", "audio_ms", "asr_rtf", "finalize_ms", "translate_ms"}
        assert 0 < clip["audio_ms"] <= 15_030 and clip["asr_rtf"] > 0 and clip["translate_ms"] > 0 and clip["finalize_ms"] >= 0
    # E-009c: mỗi đoạn đo calibration_passes lượt theo thời gian thực; audio_ms là độ dài MỘT lượt.
    audio_s = sum(c["audio_ms"] for c in result["clips"]) / 1000 * CALIBRATION_PASSES
    assert audio_s - 1 <= elapsed <= audio_s + REALTIME_SLACK_S * CALIBRATION_PASSES
    # không còn phiên, không ghi chữ: nhật ký chỉ có số và cờ
    assert routers["translate_live"].get_session_state() == (200, {"active": False, "current": None})
    log_text = "".join(p.read_text(encoding="utf-8") for p in Path(config.log_dir).glob("*.jsonl"))
    assert '"calibration_run"' in log_text
    assert all(json.loads(line)["text"] is None for line in log_text.splitlines() if line)


def test_assess_machine_end_to_end_builds_and_stores_a_profile_then_reuses_it(live_env):
    routers, config = live_env
    label, profile = routers["assess_machine"].run_assessment({"force_recalibration": False})
    print("\nmachine_profile:", json.dumps(profile, ensure_ascii=True))
    assert label == 200 and profile["tier_source"] == "calibration" and profile["measurements"] is not None
    assert json.loads(Path(config.profile_file).read_text(encoding="utf-8")) == profile
    began = time.monotonic()
    label, second = routers["assess_machine"].run_assessment({"force_recalibration": False})
    if profile["tier"] != "below_minimum":
        assert (label, second) == (200, profile)
        assert time.monotonic() - began < 5  # không hiệu chuẩn lại
    else:
        # D-1 (17/11): hợp đồng 1.3.0 — hồ sơ below_minimum được đo lại ĐÚNG MỘT LẦN ở lần kiểm tra kế tiếp, giữ mức cao hơn.
        # Đoạn en ghép từ test_wavs có câu đầu dài (78 ký tự) với finalize_ms 1000-1560 ms, sát ngưỡng 1500: lần đo đầu có thể
        # rơi xuống below_minimum chỉ vì nó. Khi đó lần gọi thứ hai là lần đo lại, và chỉ lần thứ ba mới dùng lại hồ sơ.
        assert label == 200 and second["tier_source"] == "calibration" and second["measurements"] is not None
        assert TIER_ORDER.index(second["tier"]) >= TIER_ORDER.index(profile["tier"])
        profile = second
        began = time.monotonic()
        assert routers["assess_machine"].run_assessment({"force_recalibration": False}) == (200, profile)
        assert time.monotonic() - began < 5  # đã đánh dấu đã đo lại: không hiệu chuẩn nữa
    assert routers["assess_machine"].get_profile() == (200, profile)
    label, manual = routers["assess_machine"].set_tier({"tier": "below_minimum"})
    assert label == 200 and manual["tier_source"] == "manual" and manual["measurements"] == profile["measurements"]
    assert routers["assess_machine"].set_tier({"tier": None}) == (200, profile)
