import importlib.util
import json
from pathlib import Path
import pytest

_p = Path(__file__).parent / "b011_make_orders.py"
_s = importlib.util.spec_from_file_location("b011_make_orders", _p)
m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m)


class Clip(dict):
    def __getitem__(self, k):
        if k == "reference_text":
            raise AssertionError("text field read")
        return super().__getitem__(k)

    def get(self, k, d=None):
        if k == "reference_text":
            raise AssertionError("text field read")
        return super().get(k, d)

    def items(self):
        raise AssertionError("iterated clip")


def clip(i, lang, split, sil=False):
    return Clip(clip_id=i, language=lang, split=split, expect_silence=sil, reference_text="x")


def test_selects_only_english_selection_non_silence():
    cs = [clip("a", "en", "selection"), clip("b", "vi", "selection"), clip("c", "en", "selection", True),
          clip("d", "en", "none")]
    assert m.select_clips(cs) == ["a"]


def test_refuses_test_split():
    with pytest.raises(ValueError):
        m.select_clips([clip("b", "en", "test")], want_split="test")
    assert m.select_clips([clip("a", "en", "selection"), clip("b", "en", "test")]) == ["a"]


def test_refuses_v3test_dataset():
    with pytest.raises(ValueError):
        m.check_dataset_name("v3test-t5")
    with pytest.raises(ValueError):
        m.build_order("v3test-t6", ["a"], 450)
    assert not any(d.startswith("v3test-") for d in m.DATASETS)


def test_does_not_read_text_field():
    m.select_clips([clip("a", "en", "selection")])
    assert "reference" + "_text" not in _p.read_text(encoding="utf-8")


def test_order_shape():
    o = m.build_order("ds-clean", ["a"], 350)
    assert len(o) == 10 and o["label"] == "b011-sil350" and o["engine_data_root"].endswith("sil350")
    assert o["direction"] == {"source_lang": "en", "target_lang": "vi"} and o["repeat_count"] == 2
    assert len(o["pack_archives"]) == 3 and "packs_v3" in o["pack_archives"][0]
