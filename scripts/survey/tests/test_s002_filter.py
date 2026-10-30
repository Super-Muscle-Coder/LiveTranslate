"""S-002: the `test` split is never loaded."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s002_common as C  # noqa: E402


def _clip(clip_id, split, language="vi"):
    return {"clip_id": clip_id, "speaker_id": "spk01", "split": split, "language": language,
            "audio_file": f"audio/spk01/{clip_id}.wav", "duration_ms": 1000, "reference_text": "xin chào",
            "reference_translation": "hello", "translation_target_lang": "en", "terms": [], "expect_silence": False,
            "mic_label": None}


@pytest.fixture
def datasets(tmp_path):
    base = tmp_path / "ds-fake"
    base.mkdir()
    clips = [_clip("a1", "selection"), _clip("t1", "test"), _clip("a2", "selection", "en"), _clip("t2", "test")]
    (base / "dataset_manifest.json").write_text(json.dumps(
        {"dataset_id": "ds-fake", "kind": "scripted_speech", "consent_ref": "x", "clips": clips}), encoding="utf-8")
    return tmp_path


def test_test_clips_are_dropped_and_counted(datasets):
    clips, dropped = C.load_clips("ds-fake", (C.SELECTION,), datasets_dir=datasets)
    assert [c.clip_id for c in clips] == ["a1", "a2"]
    assert all(c.split == "selection" for c in clips)
    assert dropped == {"test": 2}


def test_requesting_test_is_refused(datasets):
    with pytest.raises(C.TestSplitRefused):
        C.load_clips("ds-fake", ("test",), datasets_dir=datasets)
    with pytest.raises(C.TestSplitRefused):
        C.load_clips("ds-fake", (C.SELECTION, "test"), datasets_dir=datasets)
    with pytest.raises(C.TestSplitRefused):
        C.load_clips("ds-fake", ("other",), datasets_dir=datasets)


def test_audio_reader_refuses_a_test_clip():
    import s002_asr as asr
    clip = C.Clip("ds-fake", "t1", "spk01", "test", "vi", Path("nonexistent.wav"), 1000, "x", None, None, False)
    with pytest.raises(C.TestSplitRefused):
        asr.read_audio(clip)


def test_real_manifests_yield_selection_only():
    for dataset in C.QUALITY_DATASETS:
        if not (C.DATASETS_DIR / dataset / "dataset_manifest.json").exists():
            pytest.skip("D-1a data is not on this machine")
        clips, dropped = C.load_clips(dataset)
        assert clips and all(c.split == C.SELECTION for c in clips)
        assert dropped.get("test", 0) > 0
