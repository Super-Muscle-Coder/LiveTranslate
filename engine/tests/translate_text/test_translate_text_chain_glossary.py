"""E-023 (hợp đồng 2.3.0): ở đường hai chặng, bộ thuật ngữ mặc định của gói áp theo TỪNG chặng (che trước, trả ngay sau chặng đó);
bộ người dùng vẫn theo chiều tổng (che trước chặng đầu, trả sau chặng cuối) và thắng khi trùng nguồn với bộ mặc định chặng đầu."""
from __future__ import annotations

from tt_support import EN_VI, SESSION_ID, VI_EN, FakeModel, Harness, hop, table  # noqa: F401

ML = ("học máy", "machine learning")


def make(tmp_path, *, first=None, second=None, user=None, models=None, **kwargs):
    h = Harness(tmp_path, user_glossary=user or {}, models=models, **kwargs)
    packs = [h.pack("first", glossary=first), h.pack("second", glossary=second)]
    h.begin([hop(VI_EN, packs[0]), hop(EN_VI, packs[1])])
    return h


def body(h, name, call=0):
    return h.models[f"mt-{name}"].calls[call][1:-1]


def test_a_default_of_the_first_hop_is_masked_in_hop_1_and_visible_as_text_to_hop_2(tmp_path):
    """Phép cắn: bỏ áp bộ mặc định theo chặng (đường hai chặng lại bỏ bộ mặc định)."""
    h = make(tmp_path, first=[table(VI_EN, ML)])
    assert h.say("tôi học máy")[1]["text"] == "TÔI MACHINE LEARNING"
    assert body(h, "first") == ["tôi", "TERM1"]
    assert body(h, "second") == ["TÔI", "machine", "learning"]  # thuật ngữ đã trả sau chặng 1, chặng 2 dịch nó như chữ thường


def test_defaults_in_both_hops_are_each_masked_and_restored_in_their_own_hop(tmp_path):
    h = make(tmp_path, first=[table(VI_EN, ML)], second=[table(EN_VI, ("machine learning", "máy học"))])
    assert h.say("tôi học máy")[1]["text"] == "TÔI máy học"
    assert body(h, "first") == ["tôi", "TERM1"]
    assert body(h, "second") == ["TÔI", "TERM1"]  # bộ của chặng 2 khớp trên đầu ra (đã trả) của chặng 1


def test_a_default_of_the_second_hop_alone_works(tmp_path):
    h = make(tmp_path, second=[table(EN_VI, ("TÔI", "mình"))])
    assert h.say("tôi ơi")[1]["text"] == "mình ƠI"
    assert body(h, "second") == ["TERM1", "ƠI"]


def test_the_default_of_each_hop_uses_that_hops_direction_not_the_total_one(tmp_path):
    # bộ của chặng 2 ghi theo chiều VI_EN (không phải EN_VI): không được áp ở chặng 2
    h = make(tmp_path, second=[table(VI_EN, ("TÔI", "mình"))])
    assert h.say("tôi ơi")[1]["text"] == "TÔI ƠI"


def test_the_user_set_wins_over_the_first_hop_default_on_the_same_source_term(tmp_path):
    """Phép cắn: bộ người dùng thua bộ mặc định."""
    h = make(tmp_path, first=[table(VI_EN, ML)], user={("vi", "vi"): [("Học Máy", "USER ML")]})
    assert h.say("tôi học máy")[1]["text"] == "TÔI USER ML"
    assert body(h, "first") == ["tôi", "TERM1"]
    assert "machine" not in body(h, "second")


def test_user_and_default_terms_coexist_with_different_numbers(tmp_path):
    h = make(tmp_path, first=[table(VI_EN, ML)], user={("vi", "vi"): [("tên riêng", "Proper Name")]})
    assert h.say("tên riêng học máy")[1]["text"] == "TERM1 machine learning".replace("TERM1", "Proper Name").upper().replace("PROPER NAME", "Proper Name")
    assert body(h, "first") == ["TERM1", "TERM2"]  # người dùng 1, bộ mặc định 2
    assert body(h, "second")[0] == "TERM1"          # ký hiệu người dùng đi nguyên qua chặng 2


def test_glossary_disabled_masks_nothing_in_either_hop(tmp_path):
    h = make(tmp_path, first=[table(VI_EN, ML)], second=[table(EN_VI, ("machine learning", "máy học"))],
             user={("vi", "vi"): [("tên riêng", "X")]}, glossary_enabled=False)
    assert h.say("tôi học máy tên riêng")[1]["text"] == "TÔI HỌC MÁY TÊN RIÊNG"
    assert body(h, "first") == ["tôi", "học", "máy", "tên", "riêng"]


def test_a_broken_placeholder_in_hop_2_retranslates_only_that_hop_unmasked_and_logs_it(tmp_path):
    def drop_terms(tokens):
        return [t if t.endswith(":") else t.upper() for t in tokens if not t.startswith("TERM")]

    h = make(tmp_path, first=[table(VI_EN, ML)], second=[table(EN_VI, ("machine learning", "máy học"))],
             models={"mt-second": FakeModel(drop_terms)})
    assert h.say("tôi học máy")[1]["text"] == "TÔI MACHINE LEARNING"
    assert len(h.log.of("placeholder_broken")) == 1
    assert len(h.models["mt-first"].calls) == 1            # chặng 1 không dịch lại
    assert body(h, "second", 1) == ["TÔI", "machine", "learning"]  # chặng 2 dịch lại không che


def test_a_broken_user_placeholder_falls_back_to_no_user_masking_but_keeps_the_hop_defaults(tmp_path):
    def drop_terms(tokens):
        return [t if t.endswith(":") else t.upper() for t in tokens if not t.startswith("TERM")]

    h = make(tmp_path, first=[table(VI_EN, ML)], user={("vi", "vi"): [("tên riêng", "Proper Name")]},
             models={"mt-second": FakeModel(drop_terms)})
    assert h.say("tên riêng học máy")[1]["text"] == "TÊN RIÊNG MACHINE LEARNING"
    assert len(h.log.of("placeholder_broken")) >= 1
