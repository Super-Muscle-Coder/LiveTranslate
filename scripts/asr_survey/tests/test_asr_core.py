"""S-017 tests: no models, no real data (fake manifests in tmp_path)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import asr_core as K  # noqa: E402

CFG = K.load_config()


def write_manifest(root: Path, dataset_id: str, clips: list) -> None:
    folder = root / dataset_id
    folder.mkdir(parents=True)
    (folder / "dataset_manifest.json").write_text(json.dumps({"dataset_id": dataset_id, "clips": clips}), encoding="utf-8")


def clip(clip_id, language="en", split="selection", text="hello world", terms=None):
    return {"clip_id": clip_id, "speaker_id": "spk01", "split": split, "language": language,
            "audio_file": f"audio/spk01/{clip_id}.wav", "duration_ms": 1000, "reference_text": text,
            "terms": terms or []}


# ---- 1. refusal of v3test-* and split = test
@pytest.mark.parametrize("dataset_id", ["v3test-t5", "v3test-t6", "v3test-t9"])
def test_v3test_sets_are_refused_before_the_manifest_is_opened(tmp_path, dataset_id):
    with pytest.raises(K.ForbiddenData):
        K.load_clips(dataset_id, CFG, datasets_dir=tmp_path)      # nothing on disk: refusal must come first


def test_unlisted_dataset_is_refused(tmp_path):
    with pytest.raises(K.ForbiddenData):
        K.load_clips("ds-silence", CFG, datasets_dir=tmp_path)


def test_test_split_clips_are_dropped(tmp_path):
    write_manifest(tmp_path, "ds-clean", [clip("a", split="selection"), clip("b", split="test"), clip("c", split="none")])
    loaded = K.load_clips("ds-clean", CFG, datasets_dir=tmp_path)
    assert [c.clip_id for c in loaded] == ["a"]
    assert all(c.split == "selection" for c in loaded)


def test_no_v3test_dataset_in_the_allowed_list():
    assert not any(d.startswith("v3test-") for d in CFG["data"]["dev_datasets"])


# ---- 2. English clips only
def test_only_english_clips_with_reference_are_chosen(tmp_path):
    write_manifest(tmp_path, "v3dev-t1", [clip("en1"), clip("vi1", language="vi"), clip("en2", text=None),
                                          clip("en3", terms=[{"term": "staging", "acceptable_translations": []}])])
    loaded = K.load_clips("v3dev-t1", CFG, datasets_dir=tmp_path)
    assert [c.clip_id for c in loaded] == ["en1", "en3"]
    assert loaded[1].terms == ("staging",)


# ---- 3. joining segments in order
def test_segment_texts_are_joined_in_time_order():
    assert K.join_segment_texts(["first part", " second part ", "", "third"]) == "first part second part third"


# ---- 4. latency estimate
def test_latency_estimate_is_silence_plus_decode():
    assert K.estimated_endpoint_latency_ms(450, 593.5) == pytest.approx(1043.5)
    assert K.estimated_endpoint_latency_ms(250, 0) == 250


# ---- 5. first repeat dropped
def test_first_repeat_is_dropped_from_timing():
    assert K.kept_repeats([900.0, 100.0, 120.0], 1) == [100.0, 120.0]
    assert K.kept_repeats([5, 6, 7], 0) == [5, 6, 7]
    assert CFG["timing"]["discard_first_repeats"] == 1 and CFG["timing"]["repeats"] == 3


def test_percentiles():
    assert K.percentile_95(list(range(1, 101))) == 95
    assert K.percentile_95([]) is None
    assert K.median([3, 1, 2]) == 2


# ---- 6. RAM is an integer
def test_ram_field_is_integer():
    value = K.peak_ram_mb(3_221_225_472 + 123)
    assert isinstance(value, int) and value == 3072


# ---- 7. config labels
@pytest.mark.parametrize("label", ["E0@450ms", "E1@250ms", "E2@800ms+hotwords", "E3@600ms"])
def test_valid_labels(label):
    parsed = K.parse_label(label)
    assert K.make_label(parsed["model"], parsed["silence_ms"], parsed["hotwords"]) == label


@pytest.mark.parametrize("label", ["E4@450ms", "E1@450", "E1-450ms", "e1@450ms", "E1@450ms+hot", "E1@ms"])
def test_invalid_labels(label):
    with pytest.raises(ValueError):
        K.parse_label(label)


def test_every_sweep_label_is_valid():
    for model in ("E0", "E1", "E2", "E3"):
        for ms in CFG["vad"]["min_silence_sweep_ms"]:
            K.make_label(model, ms)
    assert CFG["vad"]["default_min_silence_ms"] in CFG["vad"]["min_silence_sweep_ms"]


# ---- extras: terms, odd segments, alphabet
def test_term_hits_whole_words():
    assert K.term_hits(("staging environment", "deploy"), "We Deploy to the staging environment.") == (2, 2)
    assert K.term_hits(("deploy",), "deployment is ready") == (0, 1)


def test_odd_one_word_and_alphabet():
    assert K.is_odd_one_word("") and K.is_odd_one_word("▁") and K.is_odd_one_word("12")
    assert not K.is_odd_one_word("yes") and not K.is_odd_one_word("two words")
    assert K.alphabet_flag("привет") == "non_latin"
    assert K.alphabet_flag("café") == "non_ascii_latin"
    assert K.alphabet_flag("plain english") is None
