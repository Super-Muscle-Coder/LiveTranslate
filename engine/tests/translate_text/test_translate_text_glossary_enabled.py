"""E-009b A4: user_settings.glossary_enabled có tác dụng. Đọc một lần ở begin_translation; false -> không che thuật ngữ nào."""
from __future__ import annotations

import pytest
from test_translate_text_service import TERM_VI, direct
from tt_support import SESSION_ID, VI_EN, Harness, table

PACK_DEFAULTS = [table(VI_EN, ("học máy", "default ml"))]


def _harness(tmp_path, **kwargs):
    return Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]}, **kwargs)


def test_disabled_masks_nothing_not_the_user_set_and_not_the_pack_defaults(tmp_path):
    h = _harness(tmp_path, glossary_enabled=False)
    h.begin([direct(h, name="pack", glossary=PACK_DEFAULTS)])
    code, body = h.say("Tôi thích học máy lắm.")
    assert code == 200 and body["text"] == "TÔI THÍCH HỌC MÁY LẮM."
    assert h.models["mt-pack"].calls[0][1:-1] == ["Tôi", "thích", "học", "máy", "lắm."]
    assert h.lookups == [], "false: không hỏi bộ thuật ngữ của người dùng"


def test_disabled_does_not_even_read_the_pack_default_glossary_file(tmp_path):
    """Bộ thuật ngữ mặc định hỏng hình dạng là 422 khi bật; khi tắt, tệp không được đọc nên không lỗi."""
    h = _harness(tmp_path, glossary_enabled=False)
    code, _ = h.begin([direct(h, name="pack", glossary={"not": "a list"})])
    assert code == 200
    h2 = _harness(tmp_path / "on", glossary_enabled=True)
    assert h2.begin([direct(h2, name="pack", glossary={"not": "a list"})])[0] == 422


def test_enabled_behaves_as_before(tmp_path):
    h = _harness(tmp_path, glossary_enabled=True)
    h.begin([direct(h, name="pack", glossary=PACK_DEFAULTS)])
    assert h.say("Tôi thích học máy lắm.")[1]["text"] == "TÔI THÍCH machine learning LẮM."
    assert h.lookups == [VI_EN]


def test_disabled_holds_for_the_two_hop_route_too(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "de"): [("học máy", "maschinelles lernen")]}, glossary_enabled=False)
    pack = h.pack("pack")
    from tt_support import EN_DE, hop

    h.begin([hop(VI_EN, pack), hop(EN_DE, pack)])
    h.say("học máy")
    assert h.lookups == []


def test_settings_are_read_exactly_once_per_session(tmp_path):
    h = _harness(tmp_path)
    h.begin([direct(h, name="pack")])
    h.say("a")
    h.say("b", segment_id=2)
    assert h.settings_reads == 1


def test_changing_the_setting_mid_session_does_not_affect_the_running_session_but_the_next(tmp_path):
    h = _harness(tmp_path, glossary_enabled=True)
    h.begin([direct(h, name="pack")])
    h.glossary_enabled = False
    assert h.say("học máy")[1]["text"] == "machine learning"
    h.end()
    h.begin([direct(h, name="pack")])
    assert h.say("học máy")[1]["text"] == "HỌC MÁY"
    h.end()
    h.glossary_enabled = True
    h.begin([direct(h, name="pack")])
    assert h.say("học máy")[1]["text"] == "machine learning"


@pytest.mark.parametrize("lookup", [
    lambda: (500, {"code": "ERR_INTERNAL", "message": "x", "details": None}),
    lambda: (200, {"ui_language": "vi"}),
    lambda: (200, {"glossary_enabled": "no"}),
    lambda: (200, None),
])
def test_unreadable_settings_count_as_enabled_with_one_content_free_warning(tmp_path, capsys, lookup):
    h = _harness(tmp_path, settings_lookup=lookup)
    h.begin([direct(h, name="pack")])
    assert h.say("học máy")[1]["text"] == "machine learning"
    h.end()
    h.begin([direct(h, name="pack")])
    err = capsys.readouterr().err
    assert err.count("glossary stays enabled") == 1 and "học máy" not in err


def test_a_raising_settings_lookup_counts_as_enabled(tmp_path, capsys):
    def boom():
        raise OSError("disk gone")

    h = _harness(tmp_path, settings_lookup=boom)
    h.begin([direct(h, name="pack")])
    assert h.say("học máy")[1]["text"] == "machine learning"
    assert capsys.readouterr().err.count("glossary stays enabled") == 1
    assert SESSION_ID
