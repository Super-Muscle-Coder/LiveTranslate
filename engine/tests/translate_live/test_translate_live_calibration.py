"""translate_live.run_calibration (E-008, C1-C3): cổng giả ghi lời gọi, đồng hồ giả; không có âm thanh nào (điều cấm 4)."""
from __future__ import annotations

import threading

import pytest
from tl_support import (
    FakeEventLog,
    FakePorts,
    SequentialIds,
    Timeline,
    capture_notice,
    final,
    make_config,
    profile,
    route_dict,
    session_request,
    tuning,
)

from workflows.translate_live.entities import ClipInvalid, ClipMissing
from workflows.translate_live.routers import TranslateLiveRouter

CAL_THREAD_PREFIX = "translate-live-cal"
SECOND = 1.0


class FakeClock:
    """Đồng hồ giả: đồng hồ chung do luồng giao hàng đặt; luồng dịch có đồng hồ riêng (không đua)."""

    def __init__(self):
        self.t = 100.0
        self.cpu = 5.0
        self.local = threading.local()

    def utc_stamp(self):
        return "20261024T100000"

    def monotonic(self):
        if threading.current_thread().name.startswith(CAL_THREAD_PREFIX):
            return self.local.__dict__.setdefault("t", 0.0)
        return self.t

    def process_cpu(self):
        return self.cpu


class FakeClips:
    def __init__(self):
        self.missing: set = set()
        self.invalid: set = set()

    def path_of(self, file_name):
        if file_name in self.missing:
            raise ClipMissing(file_name)
        return "C:\\cal\\" + file_name

    def duration_ms(self, path):
        if path.endswith(tuple(self.invalid)) and self.invalid:
            raise ClipInvalid(path)
        return 10000


class Rig:
    def __init__(self, **config_overrides):
        self.timeline = Timeline()
        self.log = FakeEventLog(self.timeline)
        self.ports = FakePorts(self.timeline, route_dict())
        self.clock = FakeClock()
        self.clips = FakeClips()
        config_overrides.setdefault("calibration_passes", 1)  # các test cũ mô tả MỘT lượt; nhiều lượt: phần E-009c cuối tệp
        self.config = make_config(**config_overrides)
        self.router = TranslateLiveRouter(self.config, self.log, self.ports, clock=self.clock, id_source=SequentialIds(), clips=self.clips)
        # kịch bản theo ngôn ngữ nguồn: finals = [(giây tới, end_stream_ms, chữ)], cpu = giây CPU, translate_s = thời gian một lần dịch
        # vi: finalize 500, 300, 800 ms; en: 800, 600, 1000 ms (max khác trung vị); translate_s là số hoặc danh sách theo từng câu
        self.script = {
            "vi": {"finals": [(2.0, 1500, "xin chào."), (4.0, 3700, "tạm biệt."), (6.8, 6000, "cảm ơn.")], "cpu": 3.0, "translate_s": 0.1},
            "en": {"finals": [(3.0, 2200, "hello there."), (5.0, 4400, "good bye."), (7.5, 6500, "thank you.")], "cpu": 1.0, "translate_s": 0.2},
        }
        self.translate_calls: dict[str, int] = {}
        self.warmups: list = []
        self.sessions: dict[str, str] = {}
        self.accepted: list = []
        self.ports.overrides["resolve_route"] = lambda direction: (200, route_dict(direction))
        self.ports.overrides["start_capture"] = self._start_capture
        self.ports.overrides["translate_sentence"] = self._translate
        self.deliveries: list[threading.Thread] = []

    def _language(self, session_id):
        return [p for p in self.ports.payloads["begin_recognition"] if p["session_id"] == session_id][0]["language"]

    def _start_capture(self, payload):
        sid = payload["session_id"]
        lang = [p for p in self.ports.payloads["begin_recognition"] if p["session_id"] == sid][0]["language"]
        self.sessions[sid] = lang
        script = self.script[lang]
        base = self.clock.t

        def deliver():
            for index, (arrival, end_ms, text) in enumerate(script["finals"], start=1):
                self.clock.t = base + arrival
                self.accepted.append(self.router.on_final_segment(final(sid, index, text, 0, end_ms, lang)))
            self.clock.cpu += script["cpu"]
            if not script.get("no_end"):
                self.router.on_capture_notice(capture_notice(sid, "source_ended"))

        thread = threading.Thread(target=deliver, name="fake-capture")
        self.deliveries.append(thread)
        thread.start()
        return 200, None

    def _translate(self, payload):
        sid = payload["session_id"]
        lang = self._language(sid)
        if sid not in self.sessions:  # lần dịch khởi động: trước start_capture, trên luồng gọi
            self.warmups.append((lang, payload["text"], list(self.timeline.names({"port"}))))
            return 200, {"session_id": sid, "segment_id": payload["segment_id"], "target_lang": "xx", "text": "W"}
        index = self.translate_calls.get(sid, 0)
        self.translate_calls[sid] = index + 1
        seconds = self.script[lang]["translate_s"]
        if isinstance(seconds, list):
            seconds = seconds[index]
        self.clock.local.t = self.clock.local.__dict__.setdefault("t", 0.0) + seconds
        return 200, {
            "session_id": payload["session_id"], "segment_id": payload["segment_id"], "target_lang": "xx", "text": "T:" + payload["text"],
        }

    def calibrate(self, **tuning_overrides):
        return self.router.run_calibration({"tuning": tuning(**tuning_overrides)})

    def calibrate_ok(self, **tuning_overrides) -> dict:
        label, body = self.calibrate(**tuning_overrides)
        assert label == 200, body
        return body

    def names(self) -> list:
        return self.timeline.names({"port"})


@pytest.fixture
def rig():
    return Rig()


def test_result_is_computed_from_arrival_times_cpu_and_translation_time(rig):
    result = rig.calibrate_ok()
    assert set(result) == {"tuning", "clips"} and result["tuning"] == tuning()
    vi, en = result["clips"]
    assert set(vi) == {"language", "audio_ms", "asr_rtf", "finalize_ms", "translate_ms"}
    assert vi["language"] == "vi" and en["language"] == "en"
    assert vi["audio_ms"] == en["audio_ms"] == rig.ports.chunks_total * rig.config.chunk_ms
    assert vi["finalize_ms"] == 800 and en["finalize_ms"] == 1000
    assert vi["translate_ms"] == 100 and en["translate_ms"] == 200
    assert vi["asr_rtf"] == pytest.approx(3.0 / 3.0) and en["asr_rtf"] == pytest.approx(1.0 / 3.0)


def test_a_clip_is_aggregated_by_the_maximum_not_the_median(rig):
    rig.script["vi"]["finals"] = [(2.0, 1500, "a."), (4.0, 3000, "b."), (6.5, 5000, "c.")]  # 500, 1000, 1500
    rig.script["vi"]["translate_s"] = [0.9, 0.1234, 0.5]
    vi = rig.calibrate_ok()["clips"][0]
    assert vi["finalize_ms"] == 1500  # trung vị sẽ là 1000
    assert vi["translate_ms"] == 900  # trung vị sẽ là 500


def test_sentences_taking_900_and_1600_give_1600(rig):
    rig.script["vi"]["finals"] = [(2.4, 1500, "a."), (3.9, 2300, "b."), (6.6, 5000, "c.")]  # 900, 1600, 1600
    rig.script["vi"]["translate_s"] = [0.9, 1.6, 0.2]
    vi = rig.calibrate_ok()["clips"][0]
    assert vi["translate_ms"] == 1600 and vi["finalize_ms"] == 1600


def test_translate_ms_is_rounded_up(rig):
    rig.script["vi"]["translate_s"] = [0.1234, 0.01, 0.01]
    assert rig.calibrate_ok()["clips"][0]["translate_ms"] == 124  # 123.4 làm tròn lên


def test_negative_finalize_is_clamped_to_zero(rig):
    rig.script["vi"]["finals"] = [(1.0, 1500, "x."), (1.5, 2500, "y."), (2.0, 3500, "z.")]
    assert rig.calibrate_ok()["clips"][0]["finalize_ms"] == 0


def test_a_warm_up_translation_runs_before_capture_with_the_configured_text_and_is_not_measured(rig):
    rig.script["vi"]["translate_s"] = [0.1, 0.2, 0.3]
    result = rig.calibrate_ok()
    assert [w[0] for w in rig.warmups] == ["vi", "en"]
    assert rig.warmups[0][1] == rig.config.calibration_warmup_text["vi"]
    assert rig.warmups[1][1] == rig.config.calibration_warmup_text["en"]
    for _, _, before in rig.warmups:
        assert "begin_recognition" in before
    assert rig.warmups[0][2].count("start_capture") == 0 and rig.warmups[1][2].count("start_capture") == 1
    assert len(rig.ports.payloads["translate_sentence"]) == 2 * (1 + 3)
    assert result["clips"][0]["translate_ms"] == 300
    # chữ khởi động không đi ra nhật ký
    assert rig.config.calibration_warmup_text["vi"] not in str(rig.log.events)


def test_a_warm_up_failure_is_500_and_unwinds(rig):
    rig.ports.overrides["translate_sentence"] = lambda p: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    label, body = rig.calibrate()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    names = rig.names()
    assert "start_capture" not in names and names.count("end_recognition") == 1 and names.count("end_translation") == 1


@pytest.mark.parametrize("count", [0, 1, 2])
def test_fewer_than_three_sentences_is_422_pack_invalid_with_a_hint(rig, count):
    rig.script["vi"]["finals"] = rig.script["vi"]["finals"][:count]
    label, body = rig.calibrate()
    assert label == 422 and body["code"] == "ERR_PACK_INVALID"
    assert "ít nhất 3 câu" in body["details"]


def test_exactly_the_minimum_number_of_sentences_is_enough(rig):
    assert rig.calibrate_ok()["clips"][0]["language"] == "vi"


def test_each_clip_runs_the_pipeline_in_order_with_the_given_tuning_and_a_real_time_file_source(rig):
    given = tuning(asr_threads=1, mt_threads=3, partials_enabled=False, partial_interval_min_ms=111, partial_interval_max_ms=222)
    rig.calibrate_ok(asr_threads=1, mt_threads=3, partials_enabled=False, partial_interval_min_ms=111, partial_interval_max_ms=222)
    per_clip = ["begin_translation", "begin_recognition", "set_lane_gate", "start_capture", "stop_capture", "end_recognition", "end_translation"]
    names = [n for n in rig.names() if n not in ("resolve_route", "translate_sentence")]
    assert names == per_clip * 2
    # dịch chạy trên luồng riêng, đồng thời với nhận dạng: chỉ ràng buộc nó nằm giữa start_capture và end_translation của đoạn đó
    full = [n for n in rig.names() if n != "resolve_route"]
    second = len(full) - 1 - full[::-1].index("begin_translation")
    for clip in (full[:second], full[second:]):
        # lần dịch khởi động nằm sau begin_recognition và trước start_capture; các lần dịch thật nằm sau start_capture
        assert clip.index("begin_recognition") < clip.index("translate_sentence") < clip.index("start_capture")
        assert clip.index("start_capture") < len(clip) - 1 - clip[::-1].index("translate_sentence") < clip.index("end_translation")
    for name in ("begin_translation", "begin_recognition"):
        for payload in rig.ports.payloads[name]:
            assert payload["tuning"] == given and payload["log_text"] is False
    sources = [p["source"] for p in rig.ports.payloads["start_capture"]]
    assert sources == [
        {"kind": "file", "device_name": None, "host_api": None, "file_path": "C:\\cal\\cal_vi.wav", "realtime_factor": 1.0},
        {"kind": "file", "device_name": None, "host_api": None, "file_path": "C:\\cal\\cal_en.wav", "realtime_factor": 1.0},
    ]


def test_directions_follow_the_clip_languages_vi_to_en_and_en_to_vi(rig):
    rig.calibrate_ok()
    assert rig.ports.payloads["resolve_route"] == [
        {"source_lang": "vi", "target_lang": "en"}, {"source_lang": "en", "target_lang": "vi"},
    ]
    assert [p["language"] for p in rig.ports.payloads["begin_recognition"]] == ["vi", "en"]
    assert [p["targets"][0]["hops"][0]["hop_direction"] for p in rig.ports.payloads["begin_translation"]] == [
        {"source_lang": "vi", "target_lang": "en"}, {"source_lang": "en", "target_lang": "vi"},
    ]


def test_calibration_publishes_nothing_and_writes_no_session_log(rig):
    rig.calibrate_ok()
    assert rig.ports.items == [] and rig.ports.notices == []
    assert rig.log.open_session is None and "begin_session" not in rig.timeline.names({"log"})
    assert [e["event"] for e in rig.log.events] == ["calibration_run"]


def test_one_calibration_run_event_with_count_and_no_text(rig):
    rig.calibrate_ok()
    (event,) = rig.log.of("calibration_run")
    assert event["stage"] == "machine" and event["count"] == 2 and isinstance(event["value_ms"], float)
    given = tuning()
    assert event["detail"] == f"clips=vi,en;asr_threads={given['asr_threads']};mt_threads={given['mt_threads']};partials={int(given['partials_enabled'])}"
    assert "text" not in event
    assert "xin" not in str(rig.log.events) and "hello" not in str(rig.log.events)


def test_calibration_events_use_a_session_id_per_clip_and_are_accepted_only_during_the_clip(rig):
    rig.calibrate_ok()
    assert all(rig.accepted) and len(rig.accepted) == 6
    ids = [p["session_id"] for p in rig.ports.payloads["begin_recognition"]]
    assert len(set(ids)) == 2
    # sau khi xong: chữ muộn của đoạn cũ bị từ chối
    assert rig.router.on_final_segment(final(ids[0]))[0] == 409
    assert rig.router.on_capture_notice(capture_notice(ids[0], "source_ended"))[0] == 409


def test_partials_are_accepted_and_ignored_during_calibration(rig):
    from tl_support import partial

    holder = {}
    original = rig.ports.overrides["start_capture"]

    def with_partial(payload):
        holder["label"] = rig.router.on_partial_segment(partial(payload["session_id"]))[0]
        return original(payload)

    rig.ports.overrides["start_capture"] = with_partial
    rig.calibrate_ok()
    assert holder["label"] == 200 and rig.ports.items == []


# ---- thiếu / hỏng đoạn mẫu ----

def test_a_missing_clip_is_404_pack_missing_before_any_port_is_called(rig):
    rig.clips.missing = {"cal_en.wav"}
    label, body = rig.calibrate()
    assert label == 404 and body["code"] == "ERR_PACK_MISSING" and set(body) == {"code", "message", "details"}
    assert rig.names() == [] and rig.log.events == []


def test_an_unreadable_clip_is_422_pack_invalid(rig):
    rig.clips.invalid = {"cal_vi.wav"}
    label, body = rig.calibrate()
    assert label == 422 and body["code"] == "ERR_PACK_INVALID" and rig.names() == []


def test_a_clip_without_a_translation_route_is_skipped_and_the_other_is_measured(rig):
    failure = {"code": "ERR_PACK_MISSING", "message": "m", "details": None}
    rig.ports.overrides["resolve_route"] = lambda d: (404, failure) if d["source_lang"] == "en" else (200, route_dict(d))
    result = rig.calibrate_ok()
    assert [c["language"] for c in result["clips"]] == ["vi"]


def test_a_route_without_a_translation_hop_is_skipped(rig):
    rig.ports.overrides["resolve_route"] = lambda d: (200, route_dict(d, mt=d["source_lang"] == "vi"))
    assert [c["language"] for c in rig.calibrate_ok()["clips"]] == ["vi"]


def test_no_route_for_any_clip_returns_the_pack_missing_body(rig):
    failure = {"code": "ERR_PACK_MISSING", "message": "no pack", "details": "d"}
    rig.ports.overrides["resolve_route"] = lambda d: (404, failure)
    assert rig.calibrate() == (404, failure)
    assert "begin_recognition" not in rig.names()


def test_a_non_404_route_failure_is_not_swallowed(rig):
    rig.ports.overrides["resolve_route"] = lambda d: (422, {"code": "ERR_PACK_INVALID", "message": "m", "details": None})
    assert rig.calibrate()[0] == 422


# ---- C3: loại trừ ----

def test_calibration_is_refused_with_409_while_a_session_is_active(rig):
    rig.router.apply_profile(profile())
    label, started = rig.router.start_session(session_request())
    assert label == 200, started
    label, body = rig.calibrate()
    assert label == 409 and body["code"] == "ERR_CONFLICT"
    assert rig.names().count("begin_recognition") == 1  # chỉ của phiên, không có của hiệu chuẩn


def test_a_session_start_is_refused_with_409_while_calibrating_and_after_it_works(rig):
    rig.router.apply_profile(profile())
    entered, release = threading.Event(), threading.Event()
    original = rig.ports.overrides["start_capture"]

    def blocking(payload):
        entered.set()
        release.wait(10)
        return original(payload)

    rig.ports.overrides["start_capture"] = blocking
    results = []
    worker = threading.Thread(target=lambda: results.append(rig.calibrate()))
    worker.start()
    assert entered.wait(5)
    label, body = rig.router.start_session(session_request())
    second = rig.calibrate()
    assert label == 409 and body["code"] == "ERR_CONFLICT" and second[0] == 409
    release.set()
    worker.join(30)
    assert results[0][0] == 200
    rig.ports.overrides["start_capture"] = original
    assert rig.router.start_session(session_request())[0] == 200


def test_a_failed_calibration_releases_the_exclusion(rig):
    rig.router.apply_profile(profile())
    rig.ports.overrides["begin_recognition"] = lambda p: (422, {"code": "ERR_PACK_INVALID", "message": "m", "details": None})
    assert rig.calibrate()[0] == 422
    del rig.ports.overrides["begin_recognition"]
    assert rig.router.start_session(session_request())[0] == 200


# ---- lỗi trong lúc đo ----

def test_recognition_failure_during_a_clip_is_500_and_everything_is_unwound(rig):
    original = rig.ports.overrides["start_capture"]

    def failing(payload):
        out = original(payload)
        rig.router.on_recognition_failure({"session_id": payload["session_id"], "detail": "boom", "stream_ms": 10})
        return out

    rig.ports.overrides["start_capture"] = failing
    label, body = rig.calibrate()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    names = rig.names()
    assert names.count("end_recognition") == names.count("begin_recognition") == 1
    assert names.count("end_translation") == 1


def test_translation_failure_is_500_and_stops_cleanly(rig):
    rig.ports.overrides["translate_sentence"] = lambda p: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    label, body = rig.calibrate()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert rig.names().count("end_translation") == 1 and rig.names().count("end_recognition") == 1
    assert rig.router.start_session(session_request())[0] in (200, 503)


def test_a_clip_that_never_ends_times_out_as_500_and_unwinds(monkeypatch):
    rig = Rig(calibration_wait_margin_s=0.05)
    rig.clips.duration_ms = lambda path: 0
    rig.script["vi"]["no_end"] = True
    label, body = rig.calibrate()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    names = rig.names()
    assert names.count("stop_capture") >= 1 and names.count("end_recognition") == 1 and names.count("end_translation") == 1
    rig.script["vi"]["no_end"] = False
    assert rig.calibrate()[0] == 200  # khóa đã nhả


def test_a_clip_with_no_recognised_sentence_is_422(rig):
    rig.script["vi"]["finals"] = []
    label, body = rig.calibrate()
    assert label == 422 and body["code"] == "ERR_PACK_INVALID"


def test_blank_final_text_is_not_counted_as_a_sentence(rig):
    rig.script["vi"]["finals"] = [(2.0, 1500, "   ")]
    assert rig.calibrate()[0] == 422


# ---- hình dạng đầu vào ----

@pytest.mark.parametrize("payload", [{}, {"tuning": tuning(), "x": 1}, {"tuning": {"asr_threads": 1}}, {"tuning": "x"}, None])
def test_bad_calibration_request_is_a_programming_error_not_a_label(rig, payload):
    with pytest.raises(ValueError):
        rig.router.run_calibration(payload)
    assert rig.names() == []


def test_a_calibration_with_unknown_wait_margin_config_is_rejected():
    with pytest.raises(ValueError):
        make_config(calibration_wait_margin_s=0)
    with pytest.raises(ValueError):
        make_config(calibration_clips=[{"file": "a.wav", "language": "vi"}])
    with pytest.raises(ValueError):
        make_config(calibration_clips=[{"file": "a.wav", "language": "vi"}, {"file": "b.wav", "language": "vi"}])
    with pytest.raises(ValueError):
        make_config(calibration_min_sentences=0)
    with pytest.raises(ValueError):
        make_config(calibration_warmup_text={"vi": "x"})
    with pytest.raises(ValueError):
        make_config(calibration_warmup_text={"vi": "x", "en": "  "})


def test_default_clips_are_the_two_files_named_in_the_configs():
    config = make_config()
    assert [(c.file, c.language) for c in config.calibration_clips] == [("cal_vi.wav", "vi"), ("cal_en.wav", "en")]
    assert config.calibration_realtime_factor == 1.0


def test_a_final_that_arrives_after_end_recognition_is_refused_and_not_translated(rig):
    late = []

    def end_translation(payload):
        late.append(rig.router.on_final_segment(final(payload["session_id"], 9, "muộn.", 0, 100, "vi"))[0])
        return 200, None

    rig.ports.overrides["end_translation"] = end_translation
    rig.calibrate_ok()
    assert late == [409, 409]
    assert rig.names().count("translate_sentence") == 2 * (1 + 3)  # khởi động + ba câu thật mỗi đoạn, không có câu muộn


# ---- E-009c: nhiều lượt (G2) ----

def test_the_default_config_runs_three_passes():
    assert make_config().calibration_passes == 3
    with pytest.raises(ValueError):
        make_config(calibration_passes=0)


def test_three_passes_capture_every_clip_three_times_pass_major_and_warm_up_only_once():
    rig = Rig(calibration_passes=3)
    rig.calibrate_ok()
    languages = [p["language"] for p in rig.ports.payloads["begin_recognition"]]
    assert languages == ["vi", "en"] * 3  # lượt-chính-trước
    assert len(rig.ports.payloads["start_capture"]) == 6
    assert [w[0] for w in rig.warmups] == ["vi", "en"]  # khởi động chỉ ở lượt đầu
    assert len(rig.ports.payloads["translate_sentence"]) == 2 + 6 * 3
    assert rig.names().count("end_translation") == 6 and rig.names().count("end_recognition") == 6
    events = [e for e in rig.log.events if e.get("event") == "calibration_run"]
    assert len(events) == 1 and events[0]["count"] == 2 and "clips=vi,en" in events[0]["detail"]


def test_merge_passes_takes_the_median_of_the_per_pass_maxima_and_pools_cpu_over_all_passes():
    merged = TranslateLiveService_merge([
        {"language": "en", "audio_ms": 10000, "asr_rtf": 0.5, "finalize_ms": 900, "translate_ms": 100},
        {"language": "en", "audio_ms": 10000, "asr_rtf": 1.5, "finalize_ms": 4000, "translate_ms": 90},
        {"language": "en", "audio_ms": 10000, "asr_rtf": 0.4, "finalize_ms": 1000, "translate_ms": 300},
    ])
    assert merged == {"language": "en", "audio_ms": 10000, "asr_rtf": pytest.approx(0.8), "finalize_ms": 1000, "translate_ms": 100}


def test_merge_passes_with_unequal_audio_weights_cpu_by_seconds():
    merged = TranslateLiveService_merge([
        {"language": "vi", "audio_ms": 10000, "asr_rtf": 1.0, "finalize_ms": 1, "translate_ms": 1},
        {"language": "vi", "audio_ms": 30000, "asr_rtf": 0.2, "finalize_ms": 1, "translate_ms": 1},
    ])
    assert merged["asr_rtf"] == pytest.approx((10.0 + 6.0) / 40.0)


def test_a_later_pass_below_the_minimum_sentences_is_422():
    rig = Rig(calibration_passes=3)
    original = rig.ports.overrides["start_capture"]
    calls = []

    def start_capture(payload):
        calls.append(payload)
        if len(calls) == 4:  # lượt hai, đoạn en
            rig.script["en"]["finals"] = rig.script["en"]["finals"][:2]
        return original(payload)

    rig.ports.overrides["start_capture"] = start_capture
    label, body = rig.calibrate()
    assert label == 422 and body["code"] == "ERR_PACK_INVALID"
    assert rig.names().count("end_translation") == rig.names().count("begin_translation")


def TranslateLiveService_merge(passes):
    from workflows.translate_live.services import TranslateLiveService
    return TranslateLiveService._merge_passes(passes)
