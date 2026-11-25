"""S-028: mục de trong cấu hình; khớp FLORES đủ mọi câu; bộ chk không lẫn vào vòng dev/test."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a0_build as b  # noqa: E402
import a0_chk as c  # noqa: E402

CFG = b.load_config()


def test_de_entry_in_config_and_flagged_chk():
    de = [x for x in CFG["fleurs_langs"] if x["lang"] == "de"]
    assert de == [{"lang": "de", "cfg": "de_de", "dir": "fleurs_de", "chk": True}]
    assert CFG["chk_dataset_id"] == "v5chk-de-longform-v3" and CFG["chk_split"] == "test"


def test_chk_lang_not_in_dev_test_job_loops():
    jobs = [lc["lang"] for lc in CFG["fleurs_langs"] if not lc.get("chk")]
    assert "de" not in jobs and {"vi", "en", "ru"} <= set(jobs)


def test_norm_key_ignores_case_and_punctuation():
    assert c.norm_key("Löwen (aber nicht), Tiere.") == c.norm_key("löwen aber nicht tiere")


def _lookup():
    return {"idx": {c.norm_key("Hallo Welt."): [1]}, "targets": {"en": ["x", "Hello world."], "vi": ["y", "Chào thế giới."]}, "n": 2}


def test_match_clip_maps_to_same_line_of_targets():
    u = [{"index": 0, "source_id": "s0", "reference_text": "hallo, Welt"}, {"index": 1, "source_id": "s1", "reference_text": "unbekannt"}]
    r = c.match_clip(u, _lookup())
    assert r[0]["flores_index"] == 1 and r[0]["en"] == "Hello world." and r[0]["vi"] == "Chào thế giới."
    assert r[1]["flores_index"] is None and r[1]["en"] is None


def test_write_flores_stops_when_any_sentence_unmatched(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "flores_lookup", lambda cfg: _lookup())
    specs = [{"clip_id": "de-test-001", "detail": {"utterances": [
        {"index": 0, "source_id": "s0", "reference_text": "Hallo Welt"}, {"index": 1, "source_id": "s1", "reference_text": "nichts"}]}}]
    with pytest.raises(SystemExit):
        c.write_flores(tmp_path, specs, CFG)


def test_write_flores_ok_when_all_match(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "flores_lookup", lambda cfg: _lookup())
    specs = [{"clip_id": "de-test-001", "detail": {"utterances": [{"index": 0, "source_id": "s0", "reference_text": "Hallo Welt"}]}}]
    c.write_flores(tmp_path, specs, CFG)
    d = json.loads((tmp_path / CFG["chk_flores_name"]).read_text(encoding="utf-8"))
    assert d["matched"] == d["total"] == 1


def test_every_fleurs_de_sentence_matches_flores():
    p = Path(CFG["public_root"]) / "fleurs_de/data/de_de/test.tsv"
    if not p.exists():
        pytest.skip("FLEURS de not on this machine")
    lk = c.flores_lookup(CFG)
    rows = b.read_tsv(p)
    assert all(c.norm_key(r["text"]) in lk["idx"] for r in rows)


def test_built_set_matches_every_utterance_and_key_is_contract_shaped():
    root = Path(CFG["datasets_root"]) / CFG["chk_dataset_id"]
    if not (root / CFG["answer_name"]).exists():
        pytest.skip("set not built")
    key = json.loads((root / CFG["answer_name"]).read_text(encoding="utf-8"))
    fl = json.loads((root / CFG["chk_flores_name"]).read_text(encoding="utf-8"))
    assert fl["matched"] == fl["total"] == sum(len(cl["utterances"]) for cl in key["clips"])
    for cl in key["clips"]:
        assert set(cl) == set(b.CLIP_FIELDS) and 30000 <= cl["utterances"][-1]["end_ms"] <= 90000
        assert [r["index"] for r in fl["clips"][cl["clip_id"]]] == [u["index"] for u in cl["utterances"]]
        assert all(r["en"] and r["vi"] for r in fl["clips"][cl["clip_id"]])
    assert len(key["clips"]) == 40
