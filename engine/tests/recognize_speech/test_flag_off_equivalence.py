"""E-027: cờ tắt (punct_pack null) = đường cũ, y hệt 4.0.x. Golden sinh trên cây 4.0.x bằng capture_flag_off_golden.py; ở đây chạy lại cùng đầu vào giả trên mã hiện tại
và so từng khung phát ra (partial/final), từng sự kiện nhật ký, từng lỗi."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from flag_off_scenarios import SCENARIOS

GOLDEN = json.loads((Path(__file__).with_name("golden_flag_off.json")).read_text(encoding="utf-8"))


def test_golden_covers_every_scenario_and_is_not_empty():
    assert set(GOLDEN) == set(SCENARIOS)
    assert all(v["finals"] and v["events"] for v in GOLDEN.values())


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_flag_off_output_and_log_match_4_0_x(name, tmp_path):
    result = json.loads(json.dumps(SCENARIOS[name](tmp_path), ensure_ascii=False))
    golden = GOLDEN[name]
    assert result["failures"] == golden["failures"] == []
    assert result["finals"] == golden["finals"]
    assert result["partials"] == golden["partials"]
    assert result["events"] == golden["events"]
