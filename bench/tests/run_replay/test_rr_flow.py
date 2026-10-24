"""run_replay với engine giả: ghép âm thanh, vòng lặp, giới hạn nhân, lấy mẫu, hết hạn, kết quả ghi ra."""
from __future__ import annotations

import json
import subprocess
import sys
import time

import psutil
import pytest
from rr_support import (
    DIRECTION,
    TUNING,
    argument_after,
    make_dataset,
    make_stack,
    read_calls,
    wav_spans,
)

from workflows.run_replay.adapters import Clock, ResourceSampler
from workflows.run_replay.entities import RUN_MANIFEST_KEYS

TOLERANCE_MS = 8
BYTES_PER_MB = 1048576


def run_ok(stack, order):
    label, body = stack.router.run_cli(order)
    assert label == 200, body
    return body


# ---------------------------------------------------------------- R3: ghép âm thanh và clip_offsets
def test_clip_offsets_match_where_the_sound_really_is_in_the_composed_stream(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    manifests = run_ok(stack, stack.order(make_dataset(tmp_path)))
    offsets = manifests[0]["clip_offsets"]
    spans = wav_spans(fake_env.wav_copy)
    assert [o["clip_id"] for o in offsets] == ["synthetic-a", "synthetic-b"]
    assert len(spans) == 2
    for offset, (start, end) in zip(offsets, spans):
        assert abs(offset["start_stream_ms"] - start) <= TOLERANCE_MS
        assert abs(offset["end_stream_ms"] - end) <= TOLERANCE_MS
    assert abs(offsets[0]["start_stream_ms"] - stack.config.lead_silence_ms) <= 1     # lead_silence_ms được tính


def test_offsets_with_the_shipped_lead_and_gap(tmp_path, fake_env):
    stack = make_stack(tmp_path, lead_silence_ms=1000, gap_ms=2000)
    offsets = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]["clip_offsets"]
    assert offsets[0]["start_stream_ms"] == 1000
    assert offsets[0]["end_stream_ms"] == 1600
    assert offsets[1]["start_stream_ms"] == 1600 + 2000
    assert offsets[1]["end_stream_ms"] == 3600 + 500


def test_composed_stream_ends_with_exactly_gap_ms_of_silence_after_the_last_clip(tmp_path, fake_env):
    import wave

    stack = make_stack(tmp_path, lead_silence_ms=1000, gap_ms=2000)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    clips_ms = 600 + 500
    expected_ms = 1000 + clips_ms + 2 * 2000            # lead + Σ(đoạn + gap), mỗi đoạn một gap
    with wave.open(str(fake_env.wav_copy), "rb") as handle:
        total_ms = handle.getnframes() * 1000 // handle.getframerate()
    assert total_ms == expected_ms
    assert manifest["session"]["audio_duration_ms"] == expected_ms
    last_end = manifest["clip_offsets"][-1]["end_stream_ms"]
    assert total_ms - last_end == 2000                    # đúng gap_ms im lặng sau đoạn cuối


def test_clip_ids_select_in_the_given_order(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    dataset = make_dataset(tmp_path, [("synthetic-a", 16000, 300), ("synthetic-b", 16000, 400), ("synthetic-c", 16000, 500)])
    manifest = run_ok(stack, stack.order(dataset, clip_ids=["synthetic-c", "synthetic-a"]))[0]
    assert [o["clip_id"] for o in manifest["clip_offsets"]] == ["synthetic-c", "synthetic-a"]
    assert len(wav_spans(fake_env.wav_copy)) == 2


def test_composed_wav_is_16k_mono_16bit(tmp_path, fake_env):
    import wave

    stack = make_stack(tmp_path)
    run_ok(stack, stack.order(make_dataset(tmp_path)))
    with wave.open(str(fake_env.wav_copy), "rb") as handle:
        assert (handle.getframerate(), handle.getnchannels(), handle.getsampwidth()) == (16000, 1, 2)


def test_composed_wav_is_gone_after_success_and_nothing_audio_is_written_to_out_dir(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    run_ok(stack, stack.order(make_dataset(tmp_path)))
    path = read_calls(fake_env.calls)[-1]["request"]["source"]["file_path"]
    assert not __import__("os").path.exists(path)
    assert not list((tmp_path / "out").rglob("*.wav"))


def test_composed_wav_is_gone_after_an_engine_failure(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MODE", "replay_fail")
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path)))
    assert (label, body["code"]) == (502, "ERR_ENGINE_FAILED")
    path = read_calls(fake_env.calls)[-1]["request"]["source"]["file_path"]
    assert not __import__("os").path.exists(path)


def test_the_request_given_to_the_engine_is_the_contract_file_session_request(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    run_ok(stack, stack.order(make_dataset(tmp_path)))
    request = read_calls(fake_env.calls)[-1]["request"]
    assert list(request) == ["source", "direction", "log_text", "tuning"]
    source = request["source"]
    assert list(source) == ["kind", "device_name", "host_api", "file_path", "realtime_factor"]
    assert (source["kind"], source["device_name"], source["host_api"], source["realtime_factor"]) == ("file", None, None, 1.0)
    assert request["direction"] == DIRECTION and request["tuning"] == TUNING and request["log_text"] is True


# ---------------------------------------------------------------- R4: lặp, data_root riêng, --mode cli
def test_every_repeat_gets_its_own_data_root_and_run_dir(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    manifests = run_ok(stack, stack.order(make_dataset(tmp_path), repeat_count=3))
    replays = [c for c in read_calls(fake_env.calls) if c["request"] is not None]
    roots = [argument_after(c["argv"], "--data-root") for c in replays]
    assert len(replays) == 3 and len(set(roots)) == 3
    assert all(r.startswith(str(tmp_path / "engine_data")) for r in roots)
    assert [m["repeat_index"] for m in manifests] == [0, 1, 2]
    assert len({m["run_id"] for m in manifests}) == 3
    assert len(list((tmp_path / "out").iterdir())) == 3


def test_every_engine_command_line_has_mode_cli(tmp_path, fake_env):
    zip_path = tmp_path / "pack-one.zip"
    zip_path.write_bytes(b"synthetic")
    stack = make_stack(tmp_path)
    run_ok(stack, stack.order(make_dataset(tmp_path), pack_archives=[str(zip_path)], repeat_count=2))
    calls = read_calls(fake_env.calls)
    assert len(calls) == 4                                     # 2 lần lặp x (import-pack + replay)
    assert all(c["argv"][:2] == ["--mode", "cli"] for c in calls)


def test_packs_are_imported_into_the_run_own_data_root_in_order(tmp_path, fake_env):
    zips = []
    for name in ("pack-one", "pack-two"):
        path = tmp_path / f"{name}.zip"
        path.write_bytes(b"synthetic")
        zips.append(str(path))
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path), pack_archives=zips))[0]
    data_root = tmp_path / "engine_data" / manifest["run_id"]
    assert sorted(p.name for p in (data_root / "packs").iterdir()) == ["pack-one", "pack-two"]
    imports = [c for c in read_calls(fake_env.calls) if c["request"] is None]
    assert [argument_after(c["argv"], "--archive_path") for c in imports] == zips
    assert all(argument_after(c["argv"], "--data-root") == str(data_root) for c in imports)


def test_a_pack_that_the_engine_refuses_is_a_502_naming_the_zip(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MODE", "import_fail")
    zip_path = tmp_path / "pack-one.zip"
    zip_path.write_bytes(b"synthetic")
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path), pack_archives=[str(zip_path)]))
    assert (label, body["code"], body["details"]) == (502, "ERR_ENGINE_FAILED", "ERR_FAKE_FAILURE pack-one.zip")
    assert not [c for c in read_calls(fake_env.calls) if c["request"] is not None]      # chưa replay


# ---------------------------------------------------------------- R5, R6: giới hạn nhân và lấy mẫu
@pytest.mark.skipif((psutil.cpu_count(logical=True) or 1) < 3, reason="cần ít nhất 3 CPU logic")
def test_cpu_core_limit_really_restricts_the_engine_process(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MIN_RUN_S", "1.5")
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path), cpu_core_limit=2))[0]
    log = (tmp_path / "out" / manifest["run_id"] / manifest["log_events_path"]).read_text(encoding="utf-8")
    end = [json.loads(line) for line in log.splitlines() if json.loads(line)["event"] == "session_end"][0]
    assert end["count"] == 2 and manifest["cpu_core_limit"] == 2
    assert any("giả lập 2 nhân" in note for note in stack.notifier.notes)


def test_without_a_limit_the_engine_keeps_every_cpu_and_nothing_is_announced(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MIN_RUN_S", "0.5")
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    log = (tmp_path / "out" / manifest["run_id"] / manifest["log_events_path"]).read_text(encoding="utf-8")
    end = [json.loads(line) for line in log.splitlines() if json.loads(line)["event"] == "session_end"][0]
    assert end["count"] == psutil.cpu_count(logical=True)
    assert manifest["cpu_core_limit"] is None
    assert not any("giả lập" in note for note in stack.notifier.notes)


@pytest.mark.skipif((psutil.cpu_count(logical=True) or 1) < 2, reason="cần ít nhất 2 CPU logic")
def test_cpu_percent_is_a_share_of_the_whole_machine(tmp_path):
    cpus = psutil.cpu_count(logical=True)
    busy = subprocess.Popen([sys.executable, "-c", "while True: pass"])
    try:
        sampler = ResourceSampler(busy.pid, 0.2, cpus, BYTES_PER_MB, Clock(), None)
        sampler.start()
        time.sleep(1.6)
        samples = sampler.stop()
    finally:
        busy.kill()
    one_core = 100 / cpus
    assert len(samples) >= 3
    peak = max(s.cpu_percent for s in samples)
    assert 0.4 * one_core < peak < 1.6 * one_core, (peak, one_core)       # một nhân bận = 100/số CPU logic, không phải 100
    assert all(s.rss_mb > 0 for s in samples)


class _FakePsutil:
    """psutil giả: một tiến trình gốc không có con, mỗi lần đọc báo `busy_percent` (tính theo một nhân = 100)."""

    class Error(Exception):
        pass

    def __init__(self, busy_percent: float) -> None:
        busy = busy_percent

        class Process:
            def __init__(self, pid):
                self.pid = pid

            def children(self, recursive=False):
                return []

            def cpu_affinity(self, cpus=None):
                return None

            def cpu_percent(self, interval=None):
                return busy

            def memory_info(self):
                return type("MemoryInfo", (), {"rss": 100 * BYTES_PER_MB})()

        self.Process = Process


def _sample_with_fake_psutil(monkeypatch, busy_percent, cpu_count, cpus):
    monkeypatch.setitem(sys.modules, "psutil", _FakePsutil(busy_percent))
    sampler = ResourceSampler(4242, 0.01, cpu_count, BYTES_PER_MB, Clock(), cpus)
    return sampler._take()


def test_cpu_percent_with_a_core_limit_is_a_share_of_the_simulated_machine(monkeypatch):
    sample = _sample_with_fake_psutil(monkeypatch, 200.0, 12, [0, 1])       # chạy kín hai nhân của máy giả lập 2 nhân
    assert sample.cpu_percent == 100.0


def test_cpu_percent_without_a_limit_is_a_share_of_the_real_machine(monkeypatch):
    sample = _sample_with_fake_psutil(monkeypatch, 200.0, 12, None)
    assert sample.cpu_percent == pytest.approx(16.67, abs=0.01)


def test_engine_process_hands_the_core_limit_to_the_sampler(monkeypatch):
    from workflows.run_replay.adapters import EngineProcess

    monkeypatch.setitem(sys.modules, "psutil", _FakePsutil(150.0))
    popen = type("FakePopen", (), {"pid": 4242})()
    process = EngineProcess(popen, 0, Clock(), 12)
    process._cpus = [0, 1, 2]
    process.start_sampling(10, BYTES_PER_MB)
    try:
        assert process._sampler._cpu_count == 3
    finally:
        process.stop_sampling()


def test_resource_samples_are_written_as_jsonl_with_the_contract_keys(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MIN_RUN_S", "1.0")
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    lines = (tmp_path / "out" / manifest["run_id"] / manifest["resource_samples_path"]).read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 2
    for line in lines:
        sample = json.loads(line)
        assert list(sample) == ["wall_ms", "cpu_percent", "rss_mb"]
        assert sample["rss_mb"] > 0 and 0 <= sample["cpu_percent"] <= 100


# ---------------------------------------------------------------- R7: hết hạn và mã thoát
def test_replay_that_hangs_is_killed_at_the_deadline_with_its_children(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MODE", "hang")
    stack = make_stack(tmp_path, timeout_factor=0.0, timeout_margin_s=1.5)
    started = time.monotonic()
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path)))
    assert (label, body["code"]) == (502, "ERR_ENGINE_FAILED") and body["details"].startswith("timeout")
    assert time.monotonic() - started < 30
    pid = read_calls(fake_env.calls)[-1]["pid"]
    deadline = time.monotonic() + 5
    while psutil.pid_exists(pid) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not psutil.pid_exists(pid)


def test_replay_exit_code_becomes_502_with_the_engine_error_code(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MODE", "replay_fail")
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path)))
    assert (label, body["code"], body["details"]) == (502, "ERR_ENGINE_FAILED", "ERR_FAKE_FAILURE")


def test_a_command_that_cannot_start_is_502(tmp_path):
    stack = make_stack(tmp_path, command=[str(tmp_path / "no-such-engine.exe")])
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path)))
    assert (label, body["code"], body["details"]) == (502, "ERR_ENGINE_FAILED", "cannot_start")


def test_a_failed_repeat_keeps_the_finished_ones_and_drops_its_own_run_dir(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_MODE", "replay_fail_second")
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path), repeat_count=2))
    assert (label, body["code"]) == (502, "ERR_ENGINE_FAILED")
    runs = list((tmp_path / "out").iterdir())
    assert len(runs) == 1 and (runs[0] / "run_manifest.json").is_file()
    assert any("1 finished" in note for note in stack.notifier.notes)


# ---------------------------------------------------------------- R8, R10: kết quả ghi ra
def test_run_manifest_is_written_with_relative_paths_and_read_back(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    before = int(time.time() * 1000)
    returned = run_ok(stack, stack.order(make_dataset(tmp_path), tuning=dict(TUNING), label="synthetic-cfg"))[0]
    after = int(time.time() * 1000)
    run_dir = tmp_path / "out" / returned["run_id"]
    assert tuple(returned) == RUN_MANIFEST_KEYS
    assert returned["log_events_path"] == "log_events.jsonl" and returned["resource_samples_path"] == "resource_samples.jsonl"
    assert (run_dir / "log_events.jsonl").is_file() and (run_dir / "resource_samples.jsonl").is_file()
    assert returned["engine_version"] == "0.0.0-fake"
    assert before <= returned["started_wall_ms"] <= after
    assert returned["dataset_id"] == "synthetic-set" and returned["label"] == "synthetic-cfg"
    assert returned["run_id"].startswith("synthetic-cfg-r0-") and returned["run_id"] == returned["run_id"].lower()
    assert returned["session"]["ended_reason"] == "source_ended" and returned["session"]["final_segment_count"] == 2
    on_disk = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    assert on_disk == returned
    label, read_back = stack.router.read_run({"run_dir": str(run_dir)})
    assert (label, read_back) == (200, returned)


def test_log_is_copied_from_a_path_relative_to_the_data_root(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_RELATIVE_LOG", "1")
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    assert manifest["session"]["log_path"].startswith("logs")
    rows = [json.loads(x) for x in (tmp_path / "out" / manifest["run_id"] / "log_events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows[0]["event"] == "session_start"


def test_engine_version_unknown_when_the_log_has_no_version_and_a_warning_is_given(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_VERSION_DETAIL", "no version here")
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    assert manifest["engine_version"] == "unknown"
    assert any("engine_version" in note and "warning" in note for note in stack.notifier.notes)


def test_read_run_missing_is_404_and_malformed_is_value_error(tmp_path):
    stack = make_stack(tmp_path)
    run_dir = tmp_path / "some-run"
    run_dir.mkdir()
    label, body = stack.router.read_run({"run_dir": str(run_dir)})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    (run_dir / "run_manifest.json").write_text(json.dumps({"run_id": "x"}), encoding="utf-8")
    with pytest.raises(ValueError):
        stack.router.read_run({"run_dir": str(run_dir)})
    (run_dir / "run_manifest.json").write_text("not json", encoding="utf-8")
    with pytest.raises(ValueError):
        stack.router.read_run({"run_dir": str(run_dir)})
    for bad in ({}, {"run_dir": ""}, {"run_dir": str(run_dir), "extra": 1}, "x"):
        with pytest.raises(ValueError):
            stack.router.read_run(bad)


def test_read_run_rejects_a_manifest_with_a_wrong_nested_shape(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    returned = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    run_dir = tmp_path / "out" / returned["run_id"]
    broken = dict(returned)
    broken["tuning"] = {"asr_threads": 1}
    (run_dir / "run_manifest.json").write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(ValueError):
        stack.router.read_run({"run_dir": str(run_dir)})


# ---------------------------------------------------------------- B-003b F1: engine_version chỉ là phiên bản, không phải cả detail
REAL_DETAIL = ("engine_version=0.1.0;app_version=0.1.0;tier=none;vad=vad-silero@1.0.0;asr=asr-vi-zipformer@1.0.0;"
               "mt=mt-envit5@1.0.0;asr_threads=1;mt_threads=2;partials=1")


@pytest.mark.parametrize("detail, expected", [
    (REAL_DETAIL, "0.1.0"),
    ("engine_version=0.2.0", "0.2.0"),
    ("engine_version=", "unknown"),
    ("app_version=0.1.0;engine_version= 0.3.0 ;tier=none", "0.3.0"),
])
def test_engine_version_is_cut_at_the_first_separator(tmp_path, fake_env, detail, expected):
    fake_env.set("FAKE_ENGINE_VERSION_DETAIL", detail)
    stack = make_stack(tmp_path)
    manifest = run_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    assert manifest["engine_version"] == expected
    assert ";" not in manifest["engine_version"]
