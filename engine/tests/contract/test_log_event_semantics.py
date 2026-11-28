"""E-009b A9 (backlog 6): khóa ý nghĩa của value_ms / count / detail của các sự kiện nhật ký mà layer khác đọc, đúng chú thích
`shared_values.log_event_names` của hợp đồng hiện hành (test viết từ 1.2.0). Mã không đổi ở phiên này: test đỏ nghĩa là mã khác chú thích (báo Orchestrator, đừng
sửa mã cho khớp). Mỗi test dựng Router thật với bản giả của nhật ký, không cần mô hình."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from contract_types import CONTRACTS_DIR

TESTS = Path(__file__).resolve().parents[1]
for sub in ("translate_live", "recognize_speech", "publish_subtitles"):
    sys.path.insert(0, str(TESTS / sub))

from ps_support import SESSION_ID as PS_SESSION  # noqa: E402
from ps_support import item, make_router, notice, publish  # noqa: E402
from rs_support import FakeModel, Harness, audio  # noqa: E402
from tl_support import Harness as LiveHarness  # noqa: E402

CONTRACT_TEXT = (CONTRACTS_DIR / "data_schema.yaml").read_text(encoding="utf-8")


def comment_line(key: str) -> str:
    """Dòng chú thích của một sự kiện trong log_event_names (đọc thẳng văn bản hợp đồng, vì YAML bỏ chú thích)."""
    match = re.search(rf"^\s*#\s+{re.escape(key)}:.*$", CONTRACT_TEXT, re.MULTILINE)
    assert match, f"contract comment for {key} is gone"
    return match.group(0)


# ---------------------------------------------------------------- session.session_start

def test_session_start_detail_keys_and_their_order_follow_the_contract_comment():
    template = re.search(r"detail = '(engine_version=[^']*)'", comment_line("session.session_start")).group(1)
    expected_keys = re.findall(r"(\w+)=", template)
    assert expected_keys == [
        "engine_version", "app_version", "tier", "vad", "asr", "mt", "asr_threads", "mt_threads", "partials",
    ]
    h = LiveHarness()
    h.ready()
    h.start_ok()
    detail = h.log.of("session_start")[0]["detail"]
    assert detail.startswith("engine_version=")
    assert [part.split("=", 1)[0] for part in detail.split(";")] == expected_keys
    assert " " not in detail, "detail có khóa theo dạng key=value nối bằng ';', không khoảng trắng"
    values = dict(part.split("=", 1) for part in detail.split(";"))
    assert values["tier"] == "minimum" and values["partials"] in ("0", "1") and values["mt"] == "mt-test@1.0.0"
    h.stop()


def test_session_start_detail_keeps_engine_version_first_even_when_truncated():
    h = LiveHarness(detail_max_chars=30)
    h.ready()
    h.start_ok()
    detail = h.log.of("session_start")[0]["detail"]
    assert detail.startswith("engine_version=9.9.9-test") and "mt_threads" not in detail
    h.stop()


# ---------------------------------------------------------------- asr.final_emitted

def test_final_emitted_value_ms_is_end_of_sentence_to_final_and_detail_is_decode_ms(tmp_path):
    assert "detail = 'decode_ms=<" in CONTRACT_TEXT
    h = Harness(tmp_path, script=[(300, 2000)], model=FakeModel(delay_s=0.2, text_fn=lambda seconds, n: "xin chao"))
    try:
        h.begin(partials=False)
        h.feed(audio(4000, [(300, 2000)]))
        h.end()
        (final,) = h.log.of("final_emitted")
        # Hợp đồng 2.0.0: 'decode_ms=<x.y>;lane=<lane_id>' (khóa lane thêm ở v2.0.0, đứng cuối).
        assert re.fullmatch(r"decode_ms=\d+\.\d;lane=1", final["detail"]), final["detail"]
        assert final["stream_ms"] == 2000 and final["segment_id"] == 1, "stream_ms = end_stream_ms của câu"
        assert final["value_ms"] == pytest_approx(200.0) and float(final["detail"].split(";")[0].split("=")[1]) == pytest_approx(200.0)
    finally:
        h.cleanup()


def pytest_approx(value, tol=0.6):
    import pytest

    return pytest.approx(value, abs=tol)


# ---------------------------------------------------------------- publish.message_sent, ui.ui_rendered, session.clock_offset_estimated

def test_message_sent_count_is_the_seq_and_detail_is_the_kind_or_notice_code():
    router, log = make_router()
    sub = router.subscribe("web-1", 0)
    publish(router, item("source_partial", 1, "x"))
    publish(router, item("source_final", 1, "xin"))
    publish(router, item("translation", 1, "hello"))
    publish(router, notice(code="mic_lost"))
    sent = log.of("message_sent")
    messages = [sub.get(0.1) for _ in range(4)]
    assert [e["count"] for e in sent] == [m["seq"] for m in messages] == [1, 2, 3, 4]
    assert [e["detail"] for e in sent] == ["source_partial", "source_final", "translation", "notice:mic_lost"]
    assert [e["segment_id"] for e in sent] == [1, 1, 1, None]
    assert sent[0]["stream_ms"] == messages[0]["subtitle"]["stream_ms"]
    assert "seq" in comment_line("publish.message_sent")


def test_ui_rendered_carries_seq_peer_wall_ms_client_id_and_session_id():
    router, log = make_router()
    router.acknowledge_render({"client_id": "web-7", "session_id": PS_SESSION, "seq": 41, "rendered_wall_ms": 1_700_000_123_456})
    (event,) = log.of("ui_rendered")
    assert (event["stage"], event["count"], event["peer_wall_ms"], event["client_id"], event["session_id"]) == (
        "ui", 41, 1_700_000_123_456, "web-7", PS_SESSION)


def test_clock_offset_is_the_client_clock_minus_the_engine_clock():
    assert "client_wall_ms" in comment_line("session.clock_offset_estimated")
    router, log = make_router()
    reply = router.probe_clock({"client_id": "web-7", "client_wall_ms": 1_700_000_000_500})[1]
    (event,) = log.of("clock_offset_estimated")
    assert event["clock_offset_ms"] == 1_700_000_000_500 - reply["engine_wall_ms"], "giao diện trừ engine"
    assert event["client_id"] == "web-7" and event["stage"] == "session"
    ahead = router.probe_clock({"client_id": "web-7", "client_wall_ms": 1})[1]
    assert log.of("clock_offset_estimated")[1]["clock_offset_ms"] == 1 - ahead["engine_wall_ms"] < 0, "giao diện chạy chậm hơn: số âm"


def test_the_diagnostics_exported_comment_matches_the_event_the_workflow_writes(tmp_path):
    assert "bytes=<size_bytes>" in comment_line("machine.diagnostics_exported")
    sys.path.insert(0, str(TESTS / "export_diagnostics"))
    from xd_support import Rig

    rig = Rig(tmp_path)
    rig.write_log("a.jsonl", ['{"v":1}'])
    bundle = rig.export_ok()
    (record,) = [r for r in rig.events.records if r["event"] == "diagnostics_exported"]
    assert record["count"] == bundle["files_included"] and record["detail"] == f"bytes={bundle['size_bytes']}"
