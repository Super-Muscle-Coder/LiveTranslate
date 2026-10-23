"""validate_dataset: mỗi mã vấn đề V1-V5 có một bộ dữ liệu tối thiểu gây ra nó; bộ chuẩn không có vấn đề nào."""
from __future__ import annotations

import json

import pytest
from vd_support import (
    CLIP_MS,
    DT_CLIP_KEYS,
    DT_MANIFEST_KEYS,
    build,
    clip,
    codes,
    make_router,
    tree_hash,
    validate,
    write_wav,
)


def test_a_clean_dataset_has_no_issue(tmp_path):
    report = validate(build(tmp_path, [clip("c1"), clip("c2", split="test", speaker_id="spk02")]))
    assert report == {"dataset_id": "ds-synthetic", "ok": True, "clip_count": 2, "speaker_count": 2, "issues": []}


def test_report_has_the_contract_keys_in_order(tmp_path):
    report = validate(build(tmp_path, [clip("c1", audio_file="audio/missing.wav")], write_audio=False))
    assert list(report) == ["dataset_id", "ok", "clip_count", "speaker_count", "issues"]
    assert list(report["issues"][0]) == ["clip_id", "code", "message"]


# ---------------------------------------------------------------- V2: manifest
def test_manifest_with_an_extra_key_is_a_shape_error(tmp_path):
    report = validate(build(tmp_path, surplus=1))
    assert report["ok"] is False and codes(report) == ["E_MANIFEST_SHAPE"] and report["issues"][0]["clip_id"] is None


def test_manifest_that_is_not_json_is_a_shape_error(tmp_path):
    directory = build(tmp_path)
    (directory / "dataset_manifest.json").write_text("{not json", encoding="utf-8")
    report = validate(directory)
    assert report["ok"] is False and codes(report) == ["E_MANIFEST_SHAPE"]


@pytest.mark.parametrize("change", [
    lambda c: c.pop("mic_label"),
    lambda c: c.update(surplus=1),
    lambda c: c.update(split="validation"),
    lambda c: c.update(duration_ms="200"),
    lambda c: c.update(expect_silence="no"),
    lambda c: c.update(terms="x"),
    lambda c: c.update(terms=[{"term": "a"}]),
    lambda c: c.update(reference_text=5),
])
def test_clip_with_a_wrong_shape_is_reported_with_its_id(tmp_path, change):
    entry = clip("c1")
    change(entry)
    report = validate(build(tmp_path, [entry, clip("c2")], write_audio=False))
    shape = [i for i in report["issues"] if i["code"] == "E_MANIFEST_SHAPE"]
    assert shape and shape[0]["clip_id"] == "c1" and report["ok"] is False


def test_unknown_dataset_kind_is_a_shape_error(tmp_path):
    assert codes(validate(build(tmp_path, kind="mystery"))) == ["E_MANIFEST_SHAPE"]


@pytest.mark.parametrize("manifest_change,expected", [
    ({"dataset_id": "Has Upper"}, "E_ID_FORMAT"),
    ({"dataset_id": "x" * 65}, "E_ID_FORMAT"),
    ({"consent_ref": ""}, "E_CONSENT_MISSING"),
    ({"consent_ref": "   "}, "E_CONSENT_MISSING"),
])
def test_dataset_level_issues(tmp_path, manifest_change, expected):
    report = validate(build(tmp_path, **manifest_change))
    assert codes(report) == [expected] and report["ok"] is False


@pytest.mark.parametrize("overrides,expected", [
    ({"clip_id": "Bad Id", "audio_file": "audio/c1.wav"}, "E_ID_FORMAT"),
    ({"speaker_id": "S P"}, "E_ID_FORMAT"),
    ({"speaker_id": "x" * 65}, "E_ID_FORMAT"),
    ({"language": "vie"}, "E_LANGUAGE_FORMAT"),
    ({"language": "VI"}, "E_LANGUAGE_FORMAT"),
    ({"translation_target_lang": "english"}, "E_LANGUAGE_FORMAT"),
])
def test_clip_level_format_issues(tmp_path, overrides, expected):
    entry = clip(**{"clip_id": "c1", **overrides})
    directory = build(tmp_path, [entry], write_audio=False)
    write_wav(directory / "audio" / "c1.wav")
    report = validate(directory)
    assert expected in codes(report) and report["ok"] is False


def test_duplicate_clip_id(tmp_path):
    report = validate(build(tmp_path, [clip("c1"), clip("c1")]))
    assert codes(report) == ["E_DUPLICATE_CLIP_ID"] and report["issues"][0]["clip_id"] == "c1"


# ---------------------------------------------------------------- V3: âm thanh
@pytest.mark.parametrize("path", ["../outside.wav", "audio/../../x.wav", "C:\\x.wav", "/abs.wav", "\\\\server\\share\\x.wav", ""])
def test_audio_path_must_be_relative_and_inside(tmp_path, path):
    report = validate(build(tmp_path, [clip("c1", audio_file=path)], write_audio=False))
    assert codes(report) == ["E_AUDIO_PATH"]


def test_missing_audio_file(tmp_path):
    assert codes(validate(build(tmp_path, [clip("c1", audio_file="audio/nope.wav")], write_audio=False))) == ["E_AUDIO_MISSING"]


def test_audio_that_is_not_a_wav(tmp_path):
    directory = build(tmp_path)
    (directory / "audio" / "c1.wav").write_bytes(b"not a wav at all")
    assert codes(validate(directory)) == ["E_AUDIO_FORMAT"]


@pytest.mark.parametrize("channels,width", [(2, 2), (1, 1)])
def test_audio_must_be_pcm16_mono(tmp_path, channels, width):
    directory = build(tmp_path)
    write_wav(directory / "audio" / "c1.wav", channels=channels, width=width)
    assert codes(validate(directory)) == ["E_AUDIO_FORMAT"]


def test_any_sample_rate_is_accepted(tmp_path):
    directory = build(tmp_path)
    for rate in (8000, 16000, 44100, 48000):
        write_wav(directory / "audio" / "c1.wav", rate=rate)
        assert validate(directory)["ok"] is True


def test_duration_tolerance_boundary(tmp_path):
    ok = validate(build(tmp_path, [clip("c1", duration_ms=CLIP_MS + 50)]))
    assert ok["ok"] is True
    bad = validate(build(tmp_path / "second", [clip("c1", duration_ms=CLIP_MS + 51)]))
    assert codes(bad) == ["E_DURATION_MISMATCH"] and bad["ok"] is False


# ---------------------------------------------------------------- V4: đáp án
def test_clip_that_expects_silence_must_not_have_a_reference(tmp_path):
    report = validate(build(tmp_path, [clip("c1", expect_silence=True)]))
    assert codes(report) == ["E_SILENCE_HAS_REFERENCE"]
    report = validate(build(tmp_path / "t", [clip("c1", expect_silence=True, reference_text=None, reference_translation="x",
                                                translation_target_lang="en")]))
    assert "E_SILENCE_HAS_REFERENCE" in codes(report)


@pytest.mark.parametrize("kind", ["scripted_speech", "terminology", "mic_variants", "natural_speech"])
def test_scored_kinds_need_reference_text(tmp_path, kind):
    terms = [{"term": "a", "acceptable_translations": ["b"]}]
    report = validate(build(tmp_path, [clip("c1", reference_text=None, terms=terms)], kind=kind))
    assert codes(report) == ["E_REFERENCE_MISSING"]


@pytest.mark.parametrize("kind", ["calibration", "long_session"])
def test_unscored_kinds_do_not_need_reference_text(tmp_path, kind):
    assert validate(build(tmp_path, [clip("c1", reference_text=None)], kind=kind))["ok"] is True


@pytest.mark.parametrize("target", [None, "vi"])
def test_translation_needs_a_different_target_language(tmp_path, target):
    report = validate(build(tmp_path, [clip("c1", reference_translation="hello", translation_target_lang=target)]))
    assert codes(report) == ["E_TRANSLATION_LANG"]


def test_translation_with_a_proper_target_is_fine(tmp_path):
    assert validate(build(tmp_path, [clip("c1", reference_translation="hello", translation_target_lang="en")]))["ok"] is True


def test_terminology_without_terms_is_only_a_warning(tmp_path):
    report = validate(build(tmp_path, [clip("c1", split="selection")], kind="terminology"))
    assert codes(report) == ["W_NO_TERMS"] and report["ok"] is True


def test_silence_dataset_clips_must_expect_silence(tmp_path):
    good = clip("c1", expect_silence=True, reference_text=None, speaker_id="none", split="none")
    assert validate(build(tmp_path, [good], kind="silence_noise"))["ok"] is True
    bad = clip("c1", expect_silence=False, reference_text=None, speaker_id="none", split="none")
    report = validate(build(tmp_path / "t", [bad], kind="silence_noise"))
    assert codes(report) == ["E_SILENCE_FLAG"] and report["ok"] is False


# ---------------------------------------------------------------- V5: phần chia
def test_one_speaker_in_both_splits_is_a_warning_not_an_error(tmp_path):
    report = validate(build(tmp_path, [clip("c1", split="selection"), clip("c2", split="test")]))
    assert report["ok"] is True
    assert codes(report) == ["W_SPEAKER_IN_BOTH_SPLITS"] and report["issues"][0]["clip_id"] is None
    assert "spk01" in report["issues"][0]["message"]


def test_dataset_built_the_way_dt_py_writes_it_passes_with_the_split_warning(tmp_path):
    """Khuôn bộ D-1a: một người nói, chia theo câu, đoạn nhiễu speaker_id 'none'. Khóa chép từ dt.py."""
    clips = [
        clip("s001", split="selection"), clip("s002", split="selection"), clip("s003", split="test"),
        clip("n001", speaker_id="none", split="none", expect_silence=True, reference_text=None),
    ]
    directory = build(tmp_path, clips, kind="calibration")
    manifest = json.loads((directory / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert tuple(manifest) == DT_MANIFEST_KEYS and all(tuple(c) == DT_CLIP_KEYS for c in manifest["clips"])
    report = validate(directory)
    assert report["ok"] is True and report["clip_count"] == 4 and report["speaker_count"] == 1
    assert codes(report) == ["W_SPEAKER_IN_BOTH_SPLITS"]


def test_split_none_warns_only_for_kinds_that_need_a_split(tmp_path):
    needs = validate(build(tmp_path, [clip("c1", split="none")], kind="scripted_speech"))
    assert codes(needs) == ["W_SPLIT_NONE"] and needs["ok"] is True
    free = validate(build(tmp_path / "t", [clip("c1", split="none")], kind="natural_speech"))
    assert free["issues"] == [] and free["ok"] is True


# ---------------------------------------------------------------- V6 và tính chỉ-đọc
def test_speaker_count_excludes_the_none_speaker(tmp_path):
    clips = [clip("c1", speaker_id="a"), clip("c2", speaker_id="b", split="test"), clip("c3", speaker_id="none", split="none")]
    assert validate(build(tmp_path, clips))["speaker_count"] == 2


def test_validation_never_changes_the_dataset_directory(tmp_path):
    directory = build(tmp_path, [clip("c1"), clip("c2", audio_file="audio/missing.wav"), clip("c3", split="test")])
    before = tree_hash(directory)
    validate(directory)
    assert tree_hash(directory) == before


# ---------------------------------------------------------------- 400 và 404
def test_missing_directory_and_missing_manifest_are_404(tmp_path):
    router = make_router()
    assert router.validate_cli({"dataset_dir": str(tmp_path / "nowhere")})[0] == 404
    (tmp_path / "empty").mkdir()
    label, body = router.validate_cli({"dataset_dir": str(tmp_path / "empty")})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


@pytest.mark.parametrize("order", [{}, {"dataset_dir": ""}, {"dataset_dir": 5}, {"dataset_dir": "x", "extra": 1}, [], "x"])
def test_bad_orders_are_400(order):
    label, body = make_router().validate_cli(order)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
