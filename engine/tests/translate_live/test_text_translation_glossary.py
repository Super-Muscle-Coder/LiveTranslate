"""E-019 (hợp đồng 2.1.0): translate-text theo cờ user_settings.glossary_enabled, qua Router dịch thật với mô hình giả.

Router translate_live (cổng giả cho các cổng khác) + TranslateTextRouter thật + cơ chế đọc cài đặt có sẵn; không thêm cờ.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from tl_support import VI_EN, Harness as LiveHarness

_TT = str(Path(__file__).resolve().parents[1] / "translate_text")
sys.path.insert(0, _TT)
try:
    import tt_support  # noqa: E402
finally:
    sys.path.remove(_TT)

TERM_VI = ("học máy", "machine learning")
SENTENCE = "Tôi thích học máy lắm."


def run(tmp_path: Path, glossary_enabled: bool):
    text = tt_support.Harness(tmp_path / "packs", user_glossary={("vi", "en"): [TERM_VI]}, glossary_enabled=glossary_enabled)
    pack = text.pack("pack")
    live = LiveHarness()
    live.ports.route = {
        **live.ports.route, "mt_hops": [{"hop_direction": dict(VI_EN), "pack": pack}],
    }
    live.ports.overrides["begin_translation"] = text.router.begin_translation
    live.ports.overrides["translate_sentence"] = text.router.translate_sentence
    live.ports.overrides["end_translation"] = text.router.end_translation
    out = tmp_path / "out.json"
    order = {"direction": dict(VI_EN), "mt_threads": 1, "sentences": [SENTENCE], "output_path": str(out)}
    label, body = live.router.run_text_translation(order)
    assert label == 200, body
    result = json.loads(out.read_text(encoding="utf-8"))
    return text, result["items"][0]["translation"]


def test_glossary_enabled_masks_the_term_with_a_placeholder_and_restores_it(tmp_path):
    text, translation = run(tmp_path, True)
    assert text.models["mt-pack"].calls[0][1:-1] == ["Tôi", "thích", "TERM1", "lắm."]  # đi qua ký hiệu giữ chỗ
    assert translation == "TÔI THÍCH machine learning LẮM."
    assert text.lookups == [VI_EN]


def test_glossary_disabled_does_not_mask_anything(tmp_path):
    text, translation = run(tmp_path, False)
    assert text.models["mt-pack"].calls[0][1:-1] == ["Tôi", "thích", "học", "máy", "lắm."]  # không có ký hiệu giữ chỗ
    assert not any(t.startswith("TERM") for t in text.models["mt-pack"].calls[0])
    assert translation == "TÔI THÍCH HỌC MÁY LẮM."
    assert text.lookups == []  # không hỏi bộ thuật ngữ của người dùng
    assert text.settings_reads == 1


@pytest.mark.parametrize("enabled", [True, False])
def test_the_setting_is_read_once_for_the_whole_run(tmp_path, enabled):
    text, _ = run(tmp_path, enabled)
    assert text.settings_reads == 1
