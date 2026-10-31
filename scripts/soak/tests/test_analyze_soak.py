"""Test của analyze_soak: nhật ký và mẫu tổng hợp viết tay. Không có chữ thật trong dữ liệu (trừ chuỗi cài bẫy ở test cuối)."""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analyze_soak as A  # noqa: E402

CFG = A.load_config()
SESSION = "s20261031T000000-abcd"
BASE_WALL = 1_000_000_000_000        # mốc 0 của dòng âm thanh trên đồng hồ tường
START_WALL = BASE_WALL - 4700        # session_start sớm hơn mốc 0 (nạp mô hình)

# 3 lần lặp, mỗi lần một đoạn 200 s, lead 1000, gap 2000: bắt đầu 1000 / 203000 / 405000; hết 201000 / 403000 / 605000.
LAYOUT = {"lead_silence_ms": 1000, "gap_ms": 2000, "iterations": [
    {"k": k, "clips": [{"clip_id": f"r0{k}-ds-a-x", "duration_ms": 200_000}]} for k in (1, 2, 3)]}
STARTS = [1000, 203000, 405000]


def final_events(seg_id, stream_ms, finalize, translation, text=None):
    """final_emitted + message_sent(translation) + translate_done cho một câu, mốc 0 = BASE_WALL."""
    mono = 5_000_000 + stream_ms
    wall = BASE_WALL + stream_ms + finalize
    return [
        {"event": "final_emitted", "segment_id": seg_id, "stream_ms": stream_ms, "value_ms": finalize, "mono_ms": mono,
         "wall_ms": wall, "session_id": SESSION, "detail": "decode_ms=100.0", "text": text},
        {"event": "message_sent", "segment_id": seg_id, "stream_ms": stream_ms, "mono_ms": mono + (translation - finalize),
         "wall_ms": wall + (translation - finalize), "session_id": SESSION, "detail": "translation", "text": text},
        {"event": "translate_done", "segment_id": seg_id, "value_ms": 80.0, "session_id": SESSION, "text": text},
    ]


def build_events(per_iteration):
    """per_iteration: {k: [(stream_ms, finalize, translation), ...]}"""
    events = [{"event": "session_start", "wall_ms": START_WALL, "session_id": SESSION, "detail": "x"}]
    seg = 0
    for k in sorted(per_iteration):
        for stream_ms, fin, tr in per_iteration[k]:
            seg += 1
            events += final_events(seg, stream_ms, fin, tr)
    return [A.Event.from_json_line(json.dumps(e)) for e in events]


def build_samples(by_stream_s):
    """by_stream_s: [(giây trên dòng âm thanh, rss_mb)]"""
    return [A.Sample(BASE_WALL + t * 1000, 50.0, rss) for t, rss in by_stream_s]


def manifest(chunks=0, ended="source_ended", error=None, audio=610_000, offsets=True):
    m = {"run_id": "t", "session": {"session_id": SESSION, "ended_reason": ended, "error_code": error,
                                    "audio_duration_ms": audio, "chunks_dropped": chunks}}
    if offsets:
        m["clip_offsets"] = [{"clip_id": f"r0{k}-ds-a-x", "start_stream_ms": STARTS[k - 1],
                              "end_stream_ms": STARTS[k - 1] + 200_000} for k in (1, 2, 3)]
    return m


def ramp(first, last, n=20):
    """n câu giống hệt nhau trong một lần lặp."""
    return [(STARTS[0] + 130_000 + i * 1000, first, first) for i in range(n)]


def run(first_lat, last_lat, early_lat=None, mid_lat=None, first_rss=1000.0, last_rss=1000.0, early_rss=None, bench_exit=0,
        chunks=0, ended="source_ended", error_events=False):
    """Dựng một lần chạy: lần lặp 1 (đoạn khởi động 50 s có early_lat, từ 130 s trở đi first_lat), lần lặp 2 (mid_lat),
    lần lặp 3 (last_lat)."""
    early_lat = early_lat if early_lat is not None else first_lat
    mid_lat = mid_lat if mid_lat is not None else first_lat
    it1 = [(STARTS[0] + 50_000 + i * 1000, early_lat, early_lat) for i in range(3)] + \
          [(STARTS[0] + 130_000 + i * 1000, first_lat, first_lat) for i in range(5)]
    it2 = [(STARTS[1] + 10_000 + i * 1000, mid_lat, mid_lat) for i in range(5)]
    it3 = [(STARTS[2] + 10_000 + i * 1000, last_lat, last_lat) for i in range(5)]
    events = build_events({1: it1, 2: it2, 3: it3})
    if error_events:
        events.append(A.Event.from_json_line(json.dumps({"event": "session_error", "session_id": SESSION})))
    samples_spec = []
    if early_rss is not None:
        samples_spec += [(1 + i, early_rss) for i in range(110)]                   # 1..110 s: khởi động
    samples_spec += [(130 + i, first_rss) for i in range(80)]                      # lần lặp 1, sau 120 s
    samples_spec += [(210 + i, first_rss) for i in range(10)]                      # lần lặp 2
    samples_spec += [(410 + i, last_rss) for i in range(60)]                       # lần lặp 3
    return A.analyze(manifest(chunks=chunks, ended=ended), LAYOUT, events, build_samples(samples_spec), CFG, bench_exit)


PASS, FAIL, FEW = CFG["labels"]["pass"], CFG["labels"]["fail"], CFG["labels"]["insufficient"]


class AssignmentTests(unittest.TestCase):
    def test_iteration_boundary_by_stream_ms(self):
        self.assertEqual([A.iteration_of(x, STARTS) for x in (0, 1000, 202_999, 203_000, 404_999, 405_000, 900_000)],
                         [1, 1, 1, 2, 2, 3, 3])

    def test_layout_bounds_by_hand(self):
        starts, ends = A.layout_bounds(LAYOUT)
        self.assertEqual((starts, ends), (STARTS, [201_000, 403_000, 605_000]))

    def test_segment_between_clip_end_and_next_start_belongs_to_earlier_iteration_not_by_wall_time(self):
        # stream 201_500 (sau hết đoạn 1, trước lần lặp 2): đúng là lần lặp 1. Theo giờ tường thô (so với session_start,
        # sớm hơn mốc 0 chừng 4,7 s) nó sẽ rơi sang lần lặp 2.
        events = build_events({1: [(201_500, 900, 1200)], 2: [(210_000, 900, 1200)]})
        r = A.analyze(manifest(), LAYOUT, events, [], CFG, 0)
        self.assertEqual([it["final_segments"] for it in r["per_iteration"]], [1, 1, 0])

    def test_sample_assigned_by_stream_clock_not_wall(self):
        events = build_events({1: [(150_000, 900, 1200)]})
        samples = build_samples([(202.0, 9999.0), (210.0, 100.0)])       # 202 s: vẫn lần lặp 1
        r = A.analyze(manifest(), LAYOUT, events, samples, CFG, 0)
        self.assertEqual(r["per_iteration"][0]["samples"], 1)
        self.assertEqual(r["per_iteration"][0]["rss_mb_median"], 9999.0)
        self.assertEqual(r["per_iteration"][1]["rss_mb_median"], 100.0)

    def test_anchor_from_final_events(self):
        events = build_events({1: [(150_000, 900, 1200), (160_000, 700, 1000)]})
        self.assertEqual(A.stream_anchor(events, CFG), BASE_WALL)

    def test_bounds_use_run_manifest_clip_offsets_when_present(self):
        m = manifest()
        m["clip_offsets"][1]["start_stream_ms"] += 500
        events = build_events({1: [(203_200, 900, 1200)]})            # trước ranh giới thật (203_500)
        r = A.analyze(m, LAYOUT, events, [], CFG, 0)
        self.assertEqual(r["bounds_source"], "clip_offsets")
        self.assertEqual(r["bounds_drift_ms"], 500)
        self.assertEqual(r["per_iteration"][0]["final_segments"], 1)


class LatencyRuleTests(unittest.TestCase):
    def test_r2_near_threshold(self):
        # đầu 1000: p95 cuối 1190 / 1200 / 1210 -> đạt / đạt / không đạt (có một câu khởi động 50 000 ms bị bỏ)
        out = [run(1000.0, last, early_lat=50_000.0)["verdict"]["R2"]["overall"] for last in (1190.0, 1200.0, 1210.0)]
        self.assertEqual(out, [PASS, PASS, FAIL])

    def test_r2_baseline_is_iteration_1_not_iteration_2(self):
        # lần lặp 2 chậm 5000: nếu lấy làm mốc đầu thì 1210 vẫn "đạt"
        r = run(1000.0, 1210.0, mid_lat=5000.0)
        self.assertEqual(r["verdict"]["R2"]["overall"], FAIL)

    def test_r2_uses_p95_not_median(self):
        events = build_events({1: [(STARTS[0] + 130_000 + i * 1000, 1000.0, 1000.0) for i in range(20)],
                               2: [(STARTS[1] + 10_000 + i * 1000, 1000.0, 1000.0) for i in range(20)],
                               3: [(STARTS[2] + 10_000 + i * 1000, 1000.0 if i < 18 else 1500.0, 1000.0) for i in range(20)]})
        r = A.analyze(manifest(), LAYOUT, events, [], CFG, 0)
        self.assertEqual(r["last"]["finalize_ms"]["median"], 1000.0)
        self.assertEqual(r["last"]["finalize_ms"]["p95"], 1500.0)
        self.assertEqual(r["verdict"]["R2"]["finalize_ms"], FAIL)

    def test_r2_translation_checked_too(self):
        events = build_events({1: [(STARTS[0] + 130_000 + i * 1000, 1000.0, 1500.0) for i in range(5)],
                               3: [(STARTS[2] + 10_000 + i * 1000, 1000.0, 1900.0) for i in range(5)]})
        r = A.analyze(manifest(), LAYOUT, events, [], CFG, 0)
        self.assertEqual(r["verdict"]["R2"]["finalize_ms"], PASS)
        self.assertEqual(r["verdict"]["R2"]["translation_ms"], FAIL)
        self.assertEqual(r["verdict"]["R2"]["overall"], FAIL)

    def test_warmup_dropped_from_baseline(self):
        r = run(1000.0, 1000.0, early_lat=50_000.0)
        self.assertEqual(r["baseline"]["finalize_ms"]["p95"], 1000.0)
        self.assertEqual(r["baseline"]["final_segments"], 5)
        self.assertEqual(r["per_iteration"][0]["final_segments"], 8)       # bảng theo lần lặp giữ đủ


class MemoryRuleTests(unittest.TestCase):
    def test_r3_near_threshold(self):
        out = [run(1000.0, 1000.0, last_rss=x)["verdict"]["R3"] for x in (1090.0, 1100.0, 1110.0)]
        self.assertEqual(out, [PASS, PASS, FAIL])

    def test_r3_baseline_skips_first_120_seconds(self):
        # 110 mẫu khởi động rss 300 nhiều hơn mẫu sau khởi động của lần lặp 1: nếu không bỏ thì median đầu = 300
        r = run(1000.0, 1000.0, first_rss=1000.0, last_rss=1090.0, early_rss=300.0)
        self.assertEqual(r["baseline"]["rss_mb_median"], 1000.0)
        self.assertEqual(r["verdict"]["R3"], PASS)

    def test_slope_and_peak(self):
        self.assertAlmostEqual(A.slope_per_hour([(0.0, 100.0), (1.0, 150.0), (2.0, 200.0)]), 50.0)
        self.assertIsNone(A.slope_per_hour([(1.0, 5.0)]))
        self.assertIsNone(A.slope_per_hour([(1.0, 5.0), (1.0, 6.0)]))
        r = run(1000.0, 1000.0, last_rss=1500.0)
        self.assertEqual(r["whole_session"]["rss_mb_peak"], 1500.0)
        self.assertEqual(r["extra"]["rss_peak_vs_limit"], "trong giới hạn")

    def test_sample_gap_counted(self):
        events = build_events({1: [(150_000, 900, 1200)]})
        samples = build_samples([(130.0, 1.0), (131.0, 1.0), (140.0, 1.0)])
        r = A.analyze(manifest(), LAYOUT, events, samples, CFG, 0)
        self.assertEqual(r["whole_session"]["sample_gaps_over_limit"], 1)


class StopAndDropRuleTests(unittest.TestCase):
    def test_r1(self):
        self.assertEqual(run(1000.0, 1000.0)["verdict"]["R1"], PASS)
        self.assertEqual(run(1000.0, 1000.0, bench_exit=1)["verdict"]["R1"], FAIL)
        self.assertEqual(run(1000.0, 1000.0, ended="error")["verdict"]["R1"], FAIL)
        self.assertEqual(run(1000.0, 1000.0, error_events=True)["verdict"]["R1"], FAIL)
        self.assertEqual(run(1000.0, 1000.0, bench_exit=None)["verdict"]["R1"], FEW)

    def test_r4(self):
        self.assertEqual(run(1000.0, 1000.0, chunks=0)["verdict"]["R4"], PASS)
        self.assertEqual(run(1000.0, 1000.0, chunks=1)["verdict"]["R4"], FAIL)

    def test_overall_fails_if_any_fails_and_passes_only_if_all_pass(self):
        self.assertEqual(run(1000.0, 1000.0)["verdict"]["overall"], PASS)
        self.assertEqual(run(1000.0, 1000.0, chunks=2)["verdict"]["overall"], FAIL)
        self.assertEqual(run(1000.0, 1000.0, bench_exit=None)["verdict"]["overall"], FEW)
        self.assertEqual(A.overall([FEW, FAIL], CFG), FAIL)

    def test_label_mentions_simulation(self):
        self.assertIn("giả lập 4 nhân", run(1000.0, 1000.0)["note"])
        self.assertIn("chưa kiểm", run(1000.0, 1000.0)["note"])


class InsufficientDataTests(unittest.TestCase):
    def test_empty_last_iteration_is_insufficient_not_division_error(self):
        events = build_events({1: [(STARTS[0] + 130_000, 1000.0, 1000.0)]})
        r = A.analyze(manifest(), LAYOUT, events, [], CFG, 0)
        self.assertEqual(r["verdict"]["R2"]["overall"], FEW)
        self.assertEqual(r["verdict"]["R3"], FEW)

    def test_single_iteration_is_insufficient(self):
        layout = {"lead_silence_ms": 1000, "gap_ms": 2000, "iterations": LAYOUT["iterations"][:1]}
        events = build_events({1: [(STARTS[0] + 130_000, 1000.0, 1000.0)]})
        r = A.analyze(manifest(audio=210_000), layout, events, build_samples([(130, 1.0)]), CFG, 0)
        self.assertEqual(r["verdict"]["R2"]["overall"], FEW)
        self.assertEqual(r["verdict"]["R3"], FEW)

    def test_incomplete_final_iteration_is_not_used(self):
        # phiên dừng ở 500 s: lần lặp 3 (hết ở 605 s) chưa đủ -> mốc cuối là lần lặp 2
        events = build_events({1: [(STARTS[0] + 130_000, 1000.0, 1000.0)], 2: [(STARTS[1] + 10_000, 1000.0, 1000.0)],
                               3: [(STARTS[2] + 10_000, 9999.0, 9999.0)]})
        r = A.analyze(manifest(audio=500_000), LAYOUT, events, [], CFG, 0)
        self.assertEqual(r["last_iteration"], 2)
        self.assertEqual(r["verdict"]["R2"]["overall"], PASS)

    def test_judge_ratio_zero_baseline_no_division(self):
        self.assertEqual(A.judge_ratio(0.0, 5.0, 120, CFG), FAIL)
        self.assertEqual(A.judge_ratio(None, 5.0, 120, CFG), FEW)


class NoTextTests(unittest.TestCase):
    def test_no_recognised_text_in_stdout_or_json(self):
        secret = "CHU-BI-MAT-XYZ"
        with tempfile.TemporaryDirectory() as tmp:
            raw = []
            seg = 0
            for k, base in ((1, STARTS[0] + 130_000), (2, STARTS[1] + 10_000), (3, STARTS[2] + 10_000)):
                for i in range(3):
                    seg += 1
                    raw += final_events(seg, base + i * 1000, 900.0, 1200.0, text=secret)
            raw.append({"event": "session_start", "wall_ms": START_WALL, "session_id": SESSION, "text": secret})
            with open(os.path.join(tmp, "log_events.jsonl"), "w", encoding="utf-8") as handle:
                handle.writelines(json.dumps(e) + "\n" for e in raw)
            with open(os.path.join(tmp, "resource_samples.jsonl"), "w", encoding="utf-8") as handle:
                handle.writelines(json.dumps({"wall_ms": s.wall_ms, "cpu_percent": s.cpu_percent, "rss_mb": s.rss_mb}) + "\n"
                                  for s in build_samples([(130 + i, 900.0) for i in range(5)]))
            m = manifest()
            m.update({"log_events_path": "log_events.jsonl", "resource_samples_path": "resource_samples.jsonl"})
            with open(os.path.join(tmp, "run_manifest.json"), "w", encoding="utf-8") as handle:
                json.dump(m, handle)
            layout_path = os.path.join(tmp, "layout.json")
            with open(layout_path, "w", encoding="utf-8") as handle:
                json.dump(LAYOUT, handle)
            out_json = os.path.join(tmp, "out.json")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = A.main(["--run-dir", tmp, "--layout", layout_path, "--bench-exit-code", "0", "--json", out_json])
            self.assertEqual(code, 0)
            self.assertIn("Phán quyết", buffer.getvalue())
            with open(out_json, encoding="utf-8") as handle:
                self.assertNotIn(secret, handle.read())
            self.assertNotIn(secret, buffer.getvalue())

    def test_event_class_has_no_text_field(self):
        self.assertNotIn("text", A.Event.__dataclass_fields__)

    def test_missing_input_returns_error_code(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(A.main(["--run-dir", "khong-co", "--layout", "khong-co.json"]), A.EXIT_NO_INPUT)


if __name__ == "__main__":
    unittest.main()
