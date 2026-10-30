"""Dụng cụ chung của test độ trễ theo mốc giao diện (score_run, summarize_runs): nhật ký tổng hợp có số biết trước.

Mọi thư mục lần chạy là DỤNG CỤ TEST (`synthetic_run_*` trong thư mục tạm của pytest), không phải số đo.

Quy ước số: giờ hệ thống của engine = BASE + t. Giao diện chạy nhanh hơn engine OFFSET ms (clock_offset_ms = giao diện trừ engine),
nên một xác nhận vẽ lúc engine-giờ T mang peer_wall_ms = BASE + T + OFFSET.
"""
from __future__ import annotations

from sr_support import SESSION_ID, STANDARD_OFFSETS, event, write_run

BASE = 1_700_000_000_000
OFFSET = 1000
UI = "ui-aaaa"
OTHER_UI = "ui-bbbb"
OTHER_SESSION = "s20261023T999999-zzzz"


def ev(name: str, stage: str, t: int, **fields) -> dict:
    """Sự kiện có wall_ms = BASE + t chính xác (mono_ms không dùng trong công thức giao diện)."""
    return event(name, stage, float(t), **fields)


def sent(t: int, seq: int, kind: str, segment_id: int = 1) -> dict:
    return ev("message_sent", "publish", t, segment_id=segment_id, count=seq, detail=kind, stream_ms=3050)


def ack(t_engine: int, seq: int, client: str = UI, session: str = SESSION_ID, offset: int = OFFSET) -> dict:
    return ev("ui_rendered", "ui", t_engine, count=seq, client_id=client, session_id=session,
              peer_wall_ms=BASE + t_engine + offset)


def probe(t: int, offset: int = OFFSET, client: str = UI, session: str | None = None) -> dict:
    return ev("clock_offset_estimated", "session", t, client_id=client, clock_offset_ms=offset, session_id=session)


def sentence(segment_id: int = 1, start_t: int = 10_000, final_t: int = 12_000, first_seq: int = 1, stream_end: int = 3050) -> list[dict]:
    """Một câu: chữ tạm đầu (value 300 ms), câu chốt (value 150 ms) và ba bản tin gửi đi. Tất cả theo giờ engine.

    t_start = (start_t + 300) − 300 = start_t; t_ref = final_t − 150.
    """
    return [
        ev("speech_start", "vad", start_t - 5, segment_id=segment_id, stream_ms=stream_end - 1900),
        ev("partial_emitted", "asr", start_t + 300, segment_id=segment_id, stream_ms=stream_end - 1900, value_ms=300.0, count=1,
           text="a"),
        ev("final_emitted", "asr", final_t, segment_id=segment_id, stream_ms=stream_end, value_ms=150.0, text="a b",
           detail="decode_ms=60.0"),
        sent(start_t + 310, first_seq, "source_partial", segment_id),
        sent(final_t + 10, first_seq + 1, "source_final", segment_id),
        sent(final_t + 100, first_seq + 2, "translation", segment_id),
    ]


def ui_run(tmp, dataset, name, rows, *, process=None, ui_client_id: str | None = UI, **kwargs):
    return write_run(tmp, name, dataset, STANDARD_OFFSETS, [], extra_events=rows, ui_client_id=ui_client_id,
                     ui_browser="msedge 0.0.0 headless", process_events=process if process is not None else [probe(9000)], **kwargs)
