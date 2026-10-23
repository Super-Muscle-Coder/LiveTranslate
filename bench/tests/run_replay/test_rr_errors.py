"""run_replay: kiểm order (400), không thấy (404), bộ dữ liệu không dùng được (422). Không lần nào gọi engine."""
from __future__ import annotations

import json
import wave

import pytest
from rr_support import clip_entry, make_dataset, make_stack, read_calls, write_tone_wav


@pytest.fixture
def stack(tmp_path, fake_env):
    return make_stack(tmp_path)


@pytest.fixture
def dataset(tmp_path):
    return make_dataset(tmp_path)


def outcome(stack, order):
    label, body = stack.router.run_cli(order)
    if label == 200:
        return label, None, None
    return label, body["code"], body.get("details")


def no_engine_call(fake_env):
    assert read_calls(fake_env.calls) == []


# ---------------------------------------------------------------- 400
@pytest.mark.parametrize("mutate", [
    lambda o: o.update(surplus=1),
    lambda o: o.pop("label"),
    lambda o: o.update(repeat_count=0),
    lambda o: o.update(repeat_count=True),
    lambda o: o.update(label="Has Space"),
    lambda o: o.update(label="x" * 64),
    lambda o: o.update(cpu_core_limit=0),
    lambda o: o.update(cpu_core_limit=10_000),
    lambda o: o.update(clip_ids=["a", "a"]),
    lambda o: o.update(clip_ids="a"),
    lambda o: o.update(pack_archives="x.zip"),
    lambda o: o.update(direction={"source_lang": "vi"}),
    lambda o: o.update(direction={"source_lang": "vie", "target_lang": "en"}),
    lambda o: o["tuning"].update(extra=1),
    lambda o: o["tuning"].update(asr_threads=0),
    lambda o: o["tuning"].update(partials_enabled=1),
    lambda o: o["tuning"].update(partial_interval_min_ms=2000),
    lambda o: o.update(out_dir=""),
])
def test_bad_orders_are_400(stack, dataset, fake_env, mutate):
    order = stack.order(dataset)
    mutate(order)
    label, code, _ = outcome(stack, order)
    assert (label, code) == (400, "ERR_VALIDATION")
    no_engine_call(fake_env)


def test_a_non_object_order_is_400(stack):
    assert stack.router.run_cli([1, 2])[0] == 400


def test_label_length_limit_accounts_for_the_repeat_suffix(stack, dataset):
    longest = stack.config.max_label_chars(1)
    assert longest == 64 - len("-r0-") - 15
    ok_label = "a" * longest
    assert outcome(stack, stack.order(dataset, label=ok_label))[0] == 200
    assert outcome(stack, stack.order(dataset, label=ok_label + "a"))[0] == 400


# ---------------------------------------------------------------- 404
def test_missing_dataset_dir_is_404(stack, tmp_path, fake_env):
    assert outcome(stack, stack.order(tmp_path / "nowhere"))[:2] == (404, "ERR_NOT_FOUND")
    no_engine_call(fake_env)


def test_missing_manifest_is_404(stack, tmp_path, fake_env):
    (tmp_path / "empty").mkdir()
    assert outcome(stack, stack.order(tmp_path / "empty"))[:2] == (404, "ERR_NOT_FOUND")
    no_engine_call(fake_env)


def test_missing_pack_archive_is_404(stack, dataset, tmp_path, fake_env):
    label, code, details = outcome(stack, stack.order(dataset, pack_archives=[str(tmp_path / "gone.zip")]))
    assert (label, code, details) == (404, "ERR_NOT_FOUND", "gone.zip")
    no_engine_call(fake_env)


def test_unknown_clip_id_is_404_naming_the_first_missing(stack, dataset, fake_env):
    label, code, details = outcome(stack, stack.order(dataset, clip_ids=["synthetic-a", "ghost", "ghost2"]))
    assert (label, code, details) == (404, "ERR_NOT_FOUND", "ghost")
    no_engine_call(fake_env)


# ---------------------------------------------------------------- 422
def rewrite_manifest(dataset, change):
    path = dataset / "dataset_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    change(manifest)
    path.write_text(json.dumps(manifest), encoding="utf-8")


@pytest.mark.parametrize("change,expected", [
    (lambda m: m.update(surplus=1), "E_MANIFEST_SHAPE"),
    (lambda m: m["clips"][0].pop("mic_label"), "E_MANIFEST_SHAPE"),
    (lambda m: m["clips"][0].update(duration_ms="600"), "E_MANIFEST_SHAPE"),
    (lambda m: m["clips"].clear(), "E_MANIFEST_SHAPE"),
    (lambda m: m["clips"][1].update(clip_id="synthetic-a"), "E_DUPLICATE_CLIP_ID synthetic-a"),
    (lambda m: m["clips"][0].update(clip_id="Bad Id"), "E_ID_FORMAT Bad Id"),
    (lambda m: m["clips"][0].update(audio_file="../x.wav"), "E_AUDIO_PATH synthetic-a"),
    (lambda m: m["clips"][0].update(audio_file="C:\\x.wav"), "E_AUDIO_PATH synthetic-a"),
    (lambda m: m["clips"][0].update(audio_file="/abs.wav"), "E_AUDIO_PATH synthetic-a"),
    (lambda m: m["clips"][0].update(audio_file="audio/gone.wav"), "E_AUDIO_MISSING synthetic-a"),
])
def test_unusable_dataset_is_422_with_the_first_issue_code(stack, dataset, fake_env, change, expected):
    rewrite_manifest(dataset, change)
    label, code, details = outcome(stack, stack.order(dataset))
    assert (label, code, details) == (422, "ERR_DATASET_INVALID", expected)
    no_engine_call(fake_env)


def test_manifest_that_is_not_json_is_422(stack, dataset, fake_env):
    (dataset / "dataset_manifest.json").write_text("not json", encoding="utf-8")
    assert outcome(stack, stack.order(dataset)) == (422, "ERR_DATASET_INVALID", "E_MANIFEST_SHAPE")


def test_wav_that_is_not_pcm16_mono_is_422(stack, dataset, fake_env):
    (dataset / "audio" / "synthetic-a.wav").write_bytes(b"this is not a wav file")
    assert outcome(stack, stack.order(dataset)) == (422, "ERR_DATASET_INVALID", "E_AUDIO_FORMAT synthetic-a")
    with wave.open(str(dataset / "audio" / "synthetic-a.wav"), "wb") as handle:        # stereo
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x00\x00" * 3200)
    assert outcome(stack, stack.order(dataset)) == (422, "ERR_DATASET_INVALID", "E_AUDIO_FORMAT synthetic-a")
    no_engine_call(fake_env)


def test_only_the_selected_clips_are_checked(stack, dataset, fake_env):
    (dataset / "audio" / "synthetic-b.wav").write_bytes(b"broken")
    assert outcome(stack, stack.order(dataset, clip_ids=["synthetic-a"]))[0] == 200


def test_run_replay_does_not_import_validate_dataset():
    import re
    from pathlib import Path

    import workflows.run_replay as package

    pattern = re.compile(r"^\s*(from|import)\s+\S*validate_dataset", re.MULTILINE)
    for source in Path(package.__file__).parent.glob("*.py"):
        assert not pattern.search(source.read_text(encoding="utf-8")), source.name


def test_existing_run_directory_is_refused_not_reused(stack, dataset, tmp_path, monkeypatch):
    monkeypatch.setattr(stack.service._clock, "utc_stamp", lambda: "20260101t000000")
    assert outcome(stack, stack.order(dataset))[0] == 200
    label, code, _ = outcome(stack, stack.order(dataset))
    assert (label, code) == (400, "ERR_VALIDATION")
    assert len(list((tmp_path / "out").iterdir())) == 1
