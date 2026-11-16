import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_t7 as b  # noqa: E402

CFG = b.load_config()
STEMS = [f"fake_{i:04d}" for i in range(1, 301)]


def test_same_seed_same_set_other_seed_differs():
    a = b.select_stems(STEMS, CFG["seed"], 100, 10)
    assert a == b.select_stems(list(reversed(STEMS)), CFG["seed"], 100, 10)
    assert a != b.select_stems(STEMS, CFG["seed"] + 1, 100, 10)


def test_test_and_selection_disjoint_and_sizes():
    t, s = b.select_stems(STEMS, CFG["seed"], 100, 10)
    assert len(t) == 100 and len(s) == 10 and not set(t) & set(s)


def test_clip_id_pattern():
    cid = b.make_clip_id("HQTV", "Arctic_A0001", CFG["clip_id_pattern"])
    assert cid == "hqtv-arctic_a0001" and re.fullmatch(CFG["clip_id_pattern"], cid)


def test_manifest_keys_and_text_untouched():
    text = "  fake words [x] ; here  "
    clip = b.make_clip(CFG, "PNV", "pnv-a", "test", 1234, text.strip())
    assert len(clip) == 12 and clip["reference_text"] == "fake words [x] ; here"
    assert clip["audio_file"] == "audio/pnv/pnv-a.wav" and clip["terms"] == [] and clip["expect_silence"] is False
    assert b.count_foreign("ab [c] ;", CFG["allowed_chars"]) == 3


def test_manifest_top_keys(tmp_path):
    import soundfile as sf
    import numpy as np
    w = tmp_path / "a.wav"; t = tmp_path / "a.txt"
    sf.write(str(w), np.zeros(1600, dtype="int16"), 16000, subtype="PCM_16")
    t.write_text("  fake line \n", encoding="utf-8")
    r = b.build_one(CFG, [(w, t, "HQTV", "hqtv-a", "test")], tmp_path / "o", "d", "scripted_speech", False)
    assert list(r["manifest"]) == ["dataset_id", "kind", "consent_ref", "clips"]
    assert r["manifest"]["clips"][0]["duration_ms"] == 100 and r["manifest"]["clips"][0]["reference_text"] == "fake line"
    assert (tmp_path / "o" / "audio/hqtv/hqtv-a.wav").exists()
