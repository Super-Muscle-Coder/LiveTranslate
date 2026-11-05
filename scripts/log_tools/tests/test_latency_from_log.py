"""Test của latency_from_log. Nhật ký tổng hợp nhỏ viết tay (không phải dữ liệu thật); đáp án tính tay trong chú thích.

Chạy: py -3.11 -m unittest discover -s scripts\\log_tools\\tests
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import latency_from_log as L  # noqa: E402

C = L.load_config()
TH = L.load_thresholds()
SID = "s-test"
CLIENT = "clientaaa"
SECRET = "SECRET-TEXT-MARKER"


def ev(event, wall=None, session=SID, seg=None, value=None, count=None, detail=None, mono=None, peer=None, offset=None,
       client=None, stream=None, text=None):
    """Một dòng nhật ký (dict) với đủ trường của kiểu log_event."""
    return {"v": 1, "wall_ms": wall, "mono_ms": mono, "session_id": session, "segment_id": seg, "stage": "x", "event": event,
            "stream_ms": stream, "value_ms": value, "count": count, "text": text, "detail": detail, "peer_wall_ms": peer,
            "clock_offset_ms": offset, "client_id": client}


def events_of(rows):
    return [L.Event.from_json_line(json.dumps(r)) for r in rows]


def offset_row(client=CLIENT, offset=100, wall=9_000):
    """Lượt hỏi giờ nằm ở nhật ký tiến trình (session_id null), như engine thật."""
    return ev("clock_offset_estimated", wall=wall, session=None, offset=offset, client=client)


def one_sentence(base=0, seq0=1, seg=1, client=CLIENT, offset=100, acks=None):
    """Một câu: chữ tạm đầu (value 300) -> chốt (value 500) -> bản dịch.

    Mốc engine (wall): chữ tạm 10000 -> t_start = 10000-300 = 9700; chốt 11000 -> t_ref = 11000-500 = 10500.
    Bản tin: seq0 chữ tạm (wall 10010), seq0+1 câu gốc (wall 11010), seq0+2 bản dịch (wall 11400).
    Vẽ (đồng hồ giao diện = engine + offset): seq0 -> 10150, seq0+1 -> 11130, seq0+2 -> 11520 (cộng base).
    """
    rows = [
        ev("partial_emitted", wall=base + 10_000, seg=seg, value=300, count=1, mono=base + 500),
        ev("message_sent", wall=base + 10_010, seg=seg, count=seq0, detail="source_partial", mono=base + 510),
        ev("final_emitted", wall=base + 11_000, seg=seg, value=500, mono=base + 1_500, detail="decode_ms=100.0"),
        ev("message_sent", wall=base + 11_010, seg=seg, count=seq0 + 1, detail="source_final", mono=base + 1_510),
        ev("translate_done", wall=base + 11_300, seg=seg, value=250.0, mono=base + 1_800),
        ev("message_sent", wall=base + 11_400, seg=seg, count=seq0 + 2, detail="translation", mono=base + 1_900),
    ]
    if acks is None:
        acks = [(seq0, 10_150), (seq0 + 1, 11_130), (seq0 + 2, 11_520)]
    rows += [ev("ui_rendered", wall=base + 12_000, count=n, peer=base + peer, client=client) for n, peer in acks]
    return rows


def run(rows, only_client=None):
    return L.analyze(events_of(rows), C, TH, only_client)


class PercentileTests(unittest.TestCase):
    def test_nearest_rank_definition(self):
        """Phân vị cùng định nghĩa percentile_pair của bench: median thường, p95 = phần tử thứ ceil(0,95 n), không nội suy."""
        cases = [([], (0.0, 0.0, 0)), ([5.0], (5.0, 5.0, 1)),
                 (list(map(float, range(1, 11))), (5.5, 10.0, 10)),     # rank = ceil(9,5) = 10
                 (list(map(float, range(1, 21))), (10.5, 19.0, 20)),    # rank = ceil(19) = 19
                 (list(map(float, range(1, 22))), (11.0, 20.0, 21)),    # rank = ceil(19,95) = 20
                 ([9.0, 1.0, 5.0], (5.0, 9.0, 3))]                      # không cần sắp trước
        for values, (median, p95, n) in cases:
            got = L.percentile_pair(values, 95)
            self.assertEqual((got["median"], got["p95"], got["sample_count"]), (median, p95, n), values)


class UiLatencyTests(unittest.TestCase):
    def test_three_quantities_match_hand_calculation(self):
        """Đáp án tay: chữ tạm 10050-9700=350; chốt 11030-10500=530; bản dịch 11420-10500=920 (vẽ = peer - offset 100)."""
        rows = [offset_row()] + one_sentence()
        (report,) = run(rows)
        client = report["clients"][CLIENT]
        self.assertIsNone(client["error"])
        self.assertEqual(client["first_text_ms"]["median"], 350.0)
        self.assertEqual(client["finalize_ms"]["median"], 530.0)
        self.assertEqual(client["translation_ms"]["median"], 920.0)
        for metric in L.UI_METRICS:
            self.assertEqual(client[metric]["sample_count"], 1)
        self.assertEqual((client["needed"], client["unacked"]), (3, 0))

    def test_uses_ui_render_not_engine_send_time(self):
        """Mốc là lúc giao diện vẽ, không phải lúc engine gửi: bản dịch gửi 11400, vẽ 11420 -> 920 chứ không phải 900."""
        (report,) = run([offset_row()] + one_sentence())
        self.assertNotEqual(report["clients"][CLIENT]["translation_ms"]["median"], 11_400 - 10_500)

    def test_cumulative_ack_covers_lower_seq(self):
        """Xác nhận dồn: seq nhỏ được tính theo lần vẽ đầu tiên phủ nó (count >= seq), không đòi count == seq."""
        # chỉ có hai xác nhận: count 2 (peer 11130 -> 11030) và count 3 (peer 11520 -> 11420). Bản tin seq 1 do count 2 phủ.
        rows = [offset_row()] + one_sentence(acks=[(2, 11_130), (3, 11_520)])
        (report,) = run(rows)
        client = report["clients"][CLIENT]
        self.assertIsNone(client["error"])
        self.assertEqual(client["unacked"], 0)
        self.assertEqual(client["first_text_ms"]["median"], 11_030 - 9_700)          # 1330
        # xác nhận đến muộn rồi sớm hơn: lấy min thời điểm vẽ trên mọi xác nhận có count >= seq
        rows = [offset_row()] + one_sentence(acks=[(3, 11_520), (2, 11_130), (3, 11_700)])
        (report,) = run(rows)
        self.assertEqual(report["clients"][CLIENT]["first_text_ms"]["median"], 11_030 - 9_700)

    def test_two_clients_are_separate(self):
        """Hai client_id có độ lệch đồng hồ và lần vẽ riêng: số tách riêng từng giao diện."""
        rows = [offset_row(client="c1", offset=100), offset_row(client="c2", offset=-50)] + one_sentence(client="c1")
        rows += [ev("ui_rendered", wall=12_000, count=n, peer=peer, client="c2")
                 for n, peer in [(1, 9_980), (2, 11_000), (3, 11_400)]]      # vẽ engine (peer + 50): 10030, 11050, 11450
        (report,) = run(rows)
        self.assertEqual(sorted(report["clients"]), ["c1", "c2"])
        self.assertEqual(report["clients"]["c1"]["translation_ms"]["median"], 920.0)
        self.assertEqual(report["clients"]["c2"]["translation_ms"]["median"], 11_450 - 10_500)    # 950
        self.assertEqual(report["clients"]["c2"]["first_text_ms"]["median"], 10_030 - 9_700)       # 330
        only = run(rows, only_client="c2")[0]
        self.assertEqual(list(only["clients"]), ["c2"])

    def test_unacked_messages_excluded_and_counted(self):
        """Bản tin không có xác nhận bị loại khỏi mẫu (không tính là 0 ms), đếm đúng; dưới ngưỡng thì chỉ cảnh báo."""
        rows = [offset_row()]
        for i in range(20):                       # 20 câu x 3 = 60 bản tin; câu cuối thiếu xác nhận bản dịch
            acks = [(3 * i + 1, 10_150), (3 * i + 2, 11_130)] + ([(3 * i + 3, 11_520)] if i < 19 else [])
            rows += one_sentence(base=i * 20_000, seq0=3 * i + 1, seg=i + 1, acks=acks)
        # xác nhận dồn: count lớn nhất phủ mọi seq nhỏ hơn; ở đây câu cuối chỉ có count 58 nên seq 60 không được phủ
        (report,) = run(rows)
        client = report["clients"][CLIENT]
        self.assertIsNone(client["error"])
        self.assertEqual((client["needed"], client["unacked"]), (60, 1))
        self.assertEqual(client["translation_ms"]["sample_count"], 19)
        self.assertEqual(client["translation_ms"]["median"], 920.0)       # không có mẫu 0 ms nào kéo median xuống
        self.assertEqual(client["translation_ms"]["p95"], 920.0)
        text = L.format_report([report], 0, C)
        self.assertIn("không có xác nhận vẽ: 1", text)

    def test_too_many_unacked_is_an_error_without_numbers(self):
        """Vượt max_unacked_ratio (cùng ngưỡng bench): báo lỗi rõ cho giao diện đó, không in số."""
        rows = [offset_row()] + one_sentence(acks=[(1, 10_150)])          # 2/3 không xác nhận
        (report,) = run(rows)
        entry = report["clients"][CLIENT]
        self.assertIn("không có xác nhận", entry["error"])
        self.assertNotIn("first_text_ms", entry)
        text = L.format_report([report], 0, C)
        self.assertIn("LỖI, không in số", text)
        self.assertNotIn("median", text.split("Giao diện")[1])

    def test_render_before_send_beyond_tolerance_is_clock_error(self):
        """Vẽ trước lúc engine gửi quá clock_tolerance_ms -> lỗi đồng clock cho phiên đó, không in số sai."""
        too_early = 11_400 + 100 - (C.clock_tolerance_ms + 1)                  # vẽ engine = 11400 - 21
        rows = [offset_row()] + one_sentence(acks=[(1, 10_150), (2, 11_130), (3, too_early)])
        (report,) = run(rows)
        entry = report["clients"][CLIENT]
        self.assertIn("đồng hồ", entry["error"])
        self.assertNotIn("translation_ms", entry)
        # đúng ngưỡng dung sai thì chưa phải lỗi (bench chỉ lỗi khi < -dung sai)
        edge = 11_400 + 100 - C.clock_tolerance_ms
        rows = [offset_row()] + one_sentence(acks=[(1, 10_150), (2, 11_130), (3, edge)])
        self.assertIsNone(run(rows)[0]["clients"][CLIENT]["error"])

    def test_missing_clock_offset_is_error(self):
        (report,) = run(one_sentence())
        self.assertIn("clock_offset_estimated", report["clients"][CLIENT]["error"])

    def test_clock_offset_nearest_previous_then_first(self):
        """Độ lệch lấy lượt gần nhất ghi trước ui_rendered; chưa có lượt nào trước thì dùng lượt đầu tiên (như bench)."""
        # ui_rendered ở wall 12000. Hai lượt hỏi giờ: wall 9000 offset 100, wall 11500 offset 130 -> dùng 130 cho mọi lần vẽ.
        rows = [offset_row(offset=100, wall=9_000), offset_row(offset=130, wall=11_500)] + one_sentence()
        client = run(rows)[0]["clients"][CLIENT]
        self.assertEqual(client["translation_ms"]["median"], (11_520 - 130) - 10_500)
        # lượt hỏi giờ duy nhất đến sau ui_rendered -> dùng lượt đầu tiên
        client = run([offset_row(offset=100, wall=13_000)] + one_sentence())[0]["clients"][CLIENT]
        self.assertEqual(client["translation_ms"]["median"], 920.0)


class EngineSideTests(unittest.TestCase):
    def test_engine_numbers_and_no_ui_section(self):
        """Phiên không có giao diện: in số trong engine, ghi rõ 'không có mốc giao diện', không thay bằng số engine."""
        rows = [r for r in one_sentence() if r["event"] != "ui_rendered"]
        (report,) = run(rows)
        self.assertEqual(report["clients"], {})
        self.assertEqual(report["engine"]["finalize_ms"]["median"], 500.0)
        self.assertEqual(report["engine"]["translate_only_ms"]["median"], 250.0)
        self.assertEqual(report["engine"]["finalize_decode_ms"]["median"], 100.0)
        self.assertEqual((report["final_segments"], report["translated_segments"]), (1, 1))
        text = L.format_report([report], 0, C)
        self.assertIn("Không có mốc giao diện", text)
        self.assertNotIn("chữ tạm đầu tiên", text)

    def test_malformed_decode_detail_is_skipped_and_counted(self):
        rows = [r for r in one_sentence() if r["event"] != "ui_rendered"]
        for r in rows:
            if r["event"] == "final_emitted":
                r["detail"] = "decode_ms=abc"
        (report,) = run(rows)
        self.assertEqual(report["decode_malformed"], 1)
        self.assertEqual(report["engine"]["finalize_decode_ms"]["sample_count"], 0)

    def test_decode_detail_with_or_without_lane_gives_the_same_ms(self):
        """B-006: hợp đồng 2.0.0 `decode_ms=<x.y>;lane=<n>`; dạng cũ vẫn đọc được."""
        for detail in ("decode_ms=100.0", "decode_ms=100.0;lane=1", "decode_ms=100.0;lane=2"):
            rows = [r for r in one_sentence() if r["event"] != "ui_rendered"]
            for r in rows:
                if r["event"] == "final_emitted":
                    r["detail"] = detail
            (report,) = run(rows)
            self.assertEqual(report["decode_malformed"], 0, detail)
            self.assertEqual(report["engine"]["finalize_decode_ms"]["median"], 100.0, detail)

    def test_decode_detail_with_a_bad_lane_suffix_is_malformed(self):
        for detail in ("decode_ms=100.0;lane=", "decode_ms=100.0;lane=x", "decode_ms=100.0;lane=1;x=2", "decode_ms=100;lane=1"):
            rows = [r for r in one_sentence() if r["event"] != "ui_rendered"]
            for r in rows:
                if r["event"] == "final_emitted":
                    r["detail"] = detail
            (report,) = run(rows)
            self.assertEqual(report["decode_malformed"], 1, detail)
            self.assertEqual(report["engine"]["finalize_decode_ms"]["sample_count"], 0, detail)

    def test_sessions_are_split_and_start_marked(self):
        """Tách đúng theo session_id; phiên không có session_start được ghi rõ là không có, không đoán loại."""
        a = [ev("session_start", wall=5_000, session="sA", detail="engine_version=0.1.0;tier=minimum;asr_threads=1;zzz=9")]
        a += [dict(r, session_id="sA") for r in one_sentence() if r["event"] != "ui_rendered"]
        b = [dict(r, session_id="sB") for r in one_sentence() if r["event"] != "ui_rendered"]
        reports = run(a + b)
        self.assertEqual([r["session_id"] for r in reports], ["sA", "sB"])      # sB không có wall sớm hơn, sắp theo thời gian
        self.assertTrue(reports[0]["has_session_start"])
        self.assertFalse(reports[1]["has_session_start"])
        self.assertEqual(reports[0]["session_detail"], {"engine_version": "0.1.0", "tier": "minimum", "asr_threads": "1"})
        self.assertIn("Không có session_start", L.format_report(reports, 0, C))


class ThresholdTests(unittest.TestCase):
    def test_thresholds_file_is_table_7_2(self):
        """Khóa giá trị Bảng 7.2 (ms) trong thresholds.toml."""
        self.assertEqual(TH, {
            "translation_ms_p95": {"minimum": 3000.0, "recommended": 2000.0},
            "finalize_ms_p95": {"minimum": 1500.0, "recommended": 1000.0},
            "first_text_ms_p95": {"minimum": 1500.0, "recommended": 1000.0},
            "translate_only_ms_p95": {"minimum": 500.0, "recommended": 300.0},
        })

    def test_verdicts(self):
        def verdict(p95, n=5):
            return L.compare_to_thresholds("finalize_ms", {"p95": p95, "median": p95, "sample_count": n}, TH, C)

        self.assertEqual(verdict(1000), {"minimum": L.VERDICT_PASS, "recommended": L.VERDICT_PASS})      # bằng ngưỡng: đạt
        self.assertEqual(verdict(1001), {"minimum": L.VERDICT_PASS, "recommended": L.VERDICT_FAIL})
        self.assertEqual(verdict(1501), {"minimum": L.VERDICT_FAIL, "recommended": L.VERDICT_FAIL})
        self.assertEqual(verdict(0, n=0), {"minimum": L.VERDICT_FEW, "recommended": L.VERDICT_FEW})


class ReadingTests(unittest.TestCase):
    def test_bad_lines_skipped_and_counted(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "engine-1.jsonl")
            good = json.dumps(ev("final_emitted", wall=1, seg=1, value=5.0))
            with open(path, "w", encoding="utf-8") as h:
                h.write("\n".join([good, "{không phải json", '{"a": 1}', "[1, 2]", "", good, '{"event": 5}']) + "\n")
            events, bad = L.read_events([path])
        self.assertEqual(len(events), 2)
        self.assertEqual(bad, 4)
        self.assertIn("bỏ qua 4 dòng", L.format_report([], bad, C))

    def test_cli_writes_numbers_only_never_text(self):
        """Chữ nhận dạng/bản dịch trong nhật ký không xuất hiện trong đầu ra hay tệp JSON."""
        rows = [offset_row()] + one_sentence()
        for r in rows:
            if r["event"] in ("partial_emitted", "final_emitted", "translate_done"):
                r["text"] = SECRET
        with tempfile.TemporaryDirectory() as d:
            logs = os.path.join(d, "logs")
            os.mkdir(logs)
            with open(os.path.join(logs, "s-test.jsonl"), "w", encoding="utf-8") as h:
                h.write("\n".join(json.dumps(r) for r in rows if r["session_id"] is not None) + "\nnot json\n")
            with open(os.path.join(logs, "engine-9.jsonl"), "w", encoding="utf-8") as h:
                h.write("\n".join(json.dumps(r) for r in rows if r["session_id"] is None) + "\n")
            out_json = os.path.join(d, "out.json")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = L.main([logs, "--json", out_json])
            with open(out_json, encoding="utf-8") as h:
                data = json.load(h)
        self.assertEqual(code, L.EXIT_OK)
        self.assertNotIn(SECRET, buffer.getvalue())
        self.assertNotIn(SECRET, json.dumps(data))
        self.assertEqual(data["bad_lines"], 1)
        self.assertEqual(data["sessions"][0]["clients"][CLIENT]["translation_ms"]["median"], 920.0)

    def test_missing_input_exit_code(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(L.main([os.path.join(tempfile.gettempdir(), "no-such-dir-lt-s005")]), L.EXIT_NO_INPUT)


if __name__ == "__main__":
    unittest.main()
