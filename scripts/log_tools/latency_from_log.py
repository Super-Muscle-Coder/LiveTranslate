# ===WCA-CHECKPOINT-START===
# workflow: log_tools (ngoài layer, scripts/)
# clause: không thuộc hợp đồng (công cụ ngoài ba layer)
# component: latency_from_log
# last_updated_by: coding-agent@2026-11-05#B006
# last_updated_at: 2026-11-05T00:00:00+07:00
#
# EXPERIENCES:
#   - id: log_tools-EXP-001
#     content: >
#       Thuật toán chép từ bench/workflows/score_run (chỉ thư viện chuẩn, không import bench vì hai venv khác nhau). Mỗi hàm
#       chép có dòng "nguồn:". Nhật ký tiến trình (engine-*.jsonl, session_id null: clock_offset_estimated) và nhật ký phiên
#       (s*.jsonl) phải gộp theo wall_ms trước khi chọn độ lệch đồng hồ (EXP-003 của score_run). ui_rendered là xác nhận dồn.
#   - id: log_tools-EXP-002
#     content: >
#       Nhật ký thật (data\logs) có phiên không có session_start: lượt đo máy ghi final_emitted nhưng không có message_sent.
#       Công cụ chỉ ghi "không có session_start", không khẳng định đó là đo máy (không đoán).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Số của công cụ khớp bench (median và p95 lệch 0,000 ms, cùng số mẫu) trên ba lượt B-004, hai kiểu đầu vào.
#     how: >
#       Chạy lại hàm độ trễ của bench trong bộ nhớ (bench\.venv, chỉ đọc) và so với latency_from_log.analyze; bảng đầy đủ ở
#       results/log_tools/s005_crosscheck.md.
#     result: >
#       34/34 hàng khớp, hiệu lớn nhất 0,0 ms.
#     recorded_at: 2026-10-31T00:00:00+07:00
#   - claim: >
#       20 test xanh (31/10: 18 test x3; chạy lại 20/11/2026: 20 passed); bốn phép cắn (đo 31/10) (mốc engine thay mốc vẽ, bỏ xác nhận dồn, đổi phân vị, bản tin không xác nhận = 0 ms) đều đỏ.
#     how: >
#       py -3.11 -m unittest discover -s scripts\log_tools\tests (31/10: 3 lần; 20/11/2026: pytest scripts\log_tools\tests, 1 lần); phép cắn trên bản sao ngoài kho.
#     result: >
#       31/10: Ran 18 tests, OK x3; phép cắn đỏ 7, 1, 1, 1 test. 20/11/2026: 20 passed.
#     recorded_at: 2026-11-20T00:00:00+07:00
#
# NOTES:
#   - content: >
#       Khác bench có chủ đích: (1) lỗi đồng hồ / quá nhiều bản tin không xác nhận làm hỏng riêng từng (phiên, giao diện) chứ
#       không dừng cả lần chạy, và khi đó không in số; (2) final_emitted.detail sai dạng decode_ms thì bỏ mẫu và cảnh báo
#       (bench dừng 422). Cả hai chỉ khác cách phản ứng, không khác phép tính.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Tính độ trễ tới lúc giao diện vẽ từ nhật ký engine (data\\logs), theo đúng định nghĩa của bench. Chỉ thư viện chuẩn.

    py -3.11 scripts\\log_tools\\latency_from_log.py <tệp.jsonl | thư_mục_logs> [...] [--client-id ID] [--json OUT]

Công cụ không in và không ghi chữ nhận dạng hay bản dịch; chỉ số đo, mã phiên, mã giao diện, tên gói.
"""
from __future__ import annotations

import argparse
import bisect
import datetime
import json
import os
import re
import statistics
import sys
import tomllib
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "configs.toml")
THRESHOLDS_PATH = os.path.join(HERE, "thresholds.toml")
LEVELS = ("minimum", "recommended")
VERDICT_PASS, VERDICT_FAIL, VERDICT_FEW = "đạt", "không đạt", "không đủ mẫu"
UI_METRICS = ("first_text_ms", "finalize_ms", "translation_ms")
EXIT_OK, EXIT_NO_INPUT = 0, 2


class LogToolError(Exception):
    """Nhật ký trái định nghĩa (đồng hồ lệch, thiếu mốc...). Không bao giờ kèm chữ nhận dạng."""


# ---------------------------------------------------------------------------------------------------- cấu hình
@dataclass(frozen=True)
class Config:
    p95_percent: int
    first_partial_update_index: int
    clock_tolerance_ms: float
    max_unacked_ratio: float
    decode_ms_pattern: str
    min_samples: int
    p95_is_max_up_to_samples: int
    kind_translation: str
    kind_partial: str
    kind_final: str
    ev_partial: str
    ev_final: str
    ev_translate_done: str
    ev_message_sent: str
    ev_clock_offset: str
    ev_ui_rendered: str
    ev_session_start: str
    detail_pair_sep: str
    detail_value_sep: str
    detail_keys: tuple[str, ...]


def load_config(path: str = CONFIG_PATH) -> Config:
    with open(path, "rb") as handle:
        raw = tomllib.load(handle)
    kinds, events, detail = raw["message_kinds"], raw["events"], raw["session_detail"]
    return Config(
        p95_percent=raw["p95_percent"], first_partial_update_index=raw["first_partial_update_index"],
        clock_tolerance_ms=float(raw["clock_tolerance_ms"]), max_unacked_ratio=float(raw["max_unacked_ratio"]),
        decode_ms_pattern=raw["decode_ms_pattern"], min_samples=raw["min_samples"],
        p95_is_max_up_to_samples=raw["p95_is_max_up_to_samples"],
        kind_translation=kinds["translation"], kind_partial=kinds["partial"], kind_final=kinds["final"],
        ev_partial=events["partial"], ev_final=events["final"], ev_translate_done=events["translate_done"],
        ev_message_sent=events["message_sent"], ev_clock_offset=events["clock_offset_estimated"],
        ev_ui_rendered=events["ui_rendered"], ev_session_start=events["session_start"],
        detail_pair_sep=detail["pair_separator"], detail_value_sep=detail["value_separator"],
        detail_keys=tuple(detail["keys"]),
    )


def load_thresholds(path: str = THRESHOLDS_PATH) -> dict[str, dict[str, float]]:
    with open(path, "rb") as handle:
        raw = tomllib.load(handle)
    return {name: {level: float(table[level]) for level in LEVELS} for name, table in raw.items()}


# ---------------------------------------------------------------------------------------------------- sự kiện
def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


@dataclass(frozen=True)
class Event:
    """Chỉ các trường công cụ cần. Cố ý không có trường `text`: chữ nhận dạng không bao giờ được đọc vào bộ nhớ công cụ."""

    event: str
    segment_id: int | None
    stream_ms: int | None
    value_ms: float | None
    count: int | None
    detail: str | None
    mono_ms: float | None
    wall_ms: float | None
    session_id: str | None
    peer_wall_ms: float | None
    clock_offset_ms: float | None
    client_id: str | None

    @classmethod
    def from_json_line(cls, line: str) -> "Event":
        """nguồn: bench/workflows/score_run/entities.py:LogEvent.from_json_line (bỏ `text`, `stage`)."""
        try:
            raw = json.loads(line)
        except ValueError as exc:
            raise ValueError("log line is not JSON") from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("event"), str):
            raise ValueError("not a log event")

        def num(key: str) -> float | None:
            return float(raw[key]) if _is_number(raw.get(key)) else None

        def integer(key: str) -> int | None:
            return raw[key] if _is_int(raw.get(key)) else None

        def string(key: str) -> str | None:
            return raw[key] if isinstance(raw.get(key), str) else None

        return cls(
            event=raw["event"], segment_id=integer("segment_id"), stream_ms=integer("stream_ms"), value_ms=num("value_ms"),
            count=integer("count"), detail=string("detail"), mono_ms=num("mono_ms"), wall_ms=num("wall_ms"),
            session_id=string("session_id"), peer_wall_ms=num("peer_wall_ms"), clock_offset_ms=num("clock_offset_ms"),
            client_id=string("client_id"),
        )


def list_log_files(inputs: list[str]) -> list[str]:
    """Mỗi đầu vào là tệp .jsonl hoặc thư mục (lấy mọi *.jsonl ở cấp đó, theo tên). Trả đường dẫn theo thứ tự ổn định."""
    files: list[str] = []
    for item in inputs:
        if os.path.isdir(item):
            files.extend(os.path.join(item, name) for name in sorted(os.listdir(item))
                         if name.lower().endswith(".jsonl") and os.path.isfile(os.path.join(item, name)))
        elif os.path.isfile(item):
            files.append(item)
        else:
            raise FileNotFoundError(item)
    return files


def read_events(paths: list[str]) -> tuple[list[Event], int]:
    """Đọc mọi dòng; dòng hỏng bị bỏ qua và đếm (không dừng). Trả (sự kiện theo thứ tự tệp, số dòng hỏng)."""
    events: list[Event] = []
    bad = 0
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    events.append(Event.from_json_line(line))
                except ValueError:
                    bad += 1
    return events, bad


# ---------------------------------------------------------------------------------------------------- M2: phân vị
def percentile_pair(values: list[float], p95_percent: int) -> dict:
    """nguồn: bench/workflows/score_run/entities.py:percentile_pair. median thường; p95 theo thứ hạng gần nhất
    (phần tử thứ ceil(p*n/100)), không nội suy. n = 0 -> toàn 0."""
    count = len(values)
    if count == 0:
        return {"median": 0.0, "p95": 0.0, "sample_count": 0}
    ordered = sorted(values)
    rank = (p95_percent * count + 99) // 100
    return {"median": float(statistics.median(ordered)), "p95": float(ordered[max(rank, 1) - 1]), "sample_count": count}


# ---------------------------------------------------------------------------------------------------- nhật ký -> câu
@dataclass
class SegmentRecord:
    """nguồn: bench/workflows/score_run/entities.py:SegmentRecord."""

    segment_id: int
    partials: list[Event] = field(default_factory=list)
    final: Event | None = None
    translate_done: Event | None = None
    translation_sent: Event | None = None
    partial_sent: Event | None = None       # message_sent đầu tiên có detail source_partial
    final_sent: Event | None = None         # message_sent đầu tiên có detail source_final


def group_segments(events: list[Event], c: Config) -> dict[int, SegmentRecord]:
    """nguồn: bench/workflows/score_run/entities.py:group_segments (bỏ speech_start: công cụ không dùng)."""
    segments: dict[int, SegmentRecord] = {}
    for event in events:
        if event.segment_id is None:
            continue
        record = segments.setdefault(event.segment_id, SegmentRecord(event.segment_id))
        if event.event == c.ev_partial:
            record.partials.append(event)
        elif event.event == c.ev_final and record.final is None:
            record.final = event
        elif event.event == c.ev_translate_done and record.translate_done is None:
            record.translate_done = event
        elif event.event == c.ev_message_sent and event.detail == c.kind_translation and record.translation_sent is None:
            record.translation_sent = event
        elif event.event == c.ev_message_sent and event.detail == c.kind_partial and record.partial_sent is None:
            record.partial_sent = event
        elif event.event == c.ev_message_sent and event.detail == c.kind_final and record.final_sent is None:
            record.final_sent = event
    return segments


# ---------------------------------------------------------------------------------------------------- mốc trong engine
def parse_decode_ms(detail: str | None, c: Config) -> float | None:
    """nguồn: bench/workflows/score_run/entities.py:parse_decode_ms. Không có detail -> None; sai dạng -> ValueError."""
    if detail is None:
        return None
    match = re.match(c.decode_ms_pattern, detail)
    if match is None:
        raise ValueError("final_emitted.detail is not decode_ms=<x.y>")
    return float(match.group(1))


def engine_latency(segments: dict[int, SegmentRecord], c: Config) -> tuple[dict, int]:
    """nguồn: bench/workflows/score_run/services.py:_latency (M1), bỏ asr_rtf. Trả (số đo, số final_emitted có detail sai dạng).

    Khác bench: detail sai dạng thì bỏ mẫu decode và đếm (bench dừng 422)."""
    first_text, finalize, translation, translate_only, decodes = [], [], [], [], []
    malformed = 0
    for record in segments.values():
        for partial in record.partials:
            if partial.count == c.first_partial_update_index and partial.value_ms is not None:
                first_text.append(partial.value_ms)
                break
        final = record.final
        if final is not None and final.value_ms is not None:
            finalize.append(final.value_ms)
            sent = record.translation_sent
            if sent is not None and sent.mono_ms is not None and final.mono_ms is not None:
                translation.append(sent.mono_ms - final.mono_ms + final.value_ms)
            try:
                decode = parse_decode_ms(final.detail, c)
            except ValueError:
                decode = None
                malformed += 1
            if decode is not None:
                decodes.append(decode)
        if record.translate_done is not None and record.translate_done.value_ms is not None:
            translate_only.append(record.translate_done.value_ms)
    p = c.p95_percent
    return {
        "first_text_ms": percentile_pair(first_text, p), "finalize_ms": percentile_pair(finalize, p),
        "translation_ms": percentile_pair(translation, p), "translate_only_ms": percentile_pair(translate_only, p),
        "finalize_decode_ms": percentile_pair(decodes, p),
    }, malformed


# ---------------------------------------------------------------------------------------------------- mốc giao diện vẽ
def ordered_events(process_events: list[Event], session_events: list[Event]) -> list[Event]:
    """nguồn: bench/workflows/score_run/entities.py:ordered_events. Gộp theo wall_ms; cùng wall_ms: nhật ký tiến trình trước."""
    tagged = [(e.wall_ms if e.wall_ms is not None else float("-inf"), rank, index, e)
              for rank, group in enumerate((process_events, session_events)) for index, e in enumerate(group)]
    tagged.sort(key=lambda item: item[:3])
    return [item[3] for item in tagged]


def ui_render_points(events: list[Event], c: Config, client_id: str, session_id: str) -> list[tuple[int, float]]:
    """nguồn: bench/workflows/score_run/entities.py:ui_render_points. [(count, thời điểm vẽ theo đồng hồ engine)] của
    ĐÚNG giao diện `client_id` trong ĐÚNG phiên. Đổi đồng hồ: peer_wall_ms − clock_offset_ms của clock_offset_estimated
    gần nhất (ghi trước) của cùng client_id; chưa có lượt nào trước thì dùng lượt đầu tiên."""
    first = next((e.clock_offset_ms for e in events if e.event == c.ev_clock_offset and e.client_id == client_id
                  and e.clock_offset_ms is not None), None)
    current = None
    points: list[tuple[int, float]] = []
    for e in events:
        if e.event == c.ev_clock_offset and e.client_id == client_id and e.clock_offset_ms is not None:
            current = e.clock_offset_ms
        elif e.event == c.ev_ui_rendered and e.client_id == client_id and e.session_id == session_id \
                and e.count is not None and e.peer_wall_ms is not None:
            offset = current if current is not None else first
            if offset is None:
                raise LogToolError("giao diện này không có lượt ước lượng độ lệch đồng hồ (clock_offset_estimated)")
            points.append((e.count, e.peer_wall_ms - offset))
    return points


@dataclass(frozen=True)
class RenderIndex:
    """nguồn: bench/workflows/score_run/entities.py:RenderIndex. render(seq) = nhỏ nhất của thời điểm vẽ trên các xác nhận
    có count >= seq (xác nhận dồn)."""

    counts: tuple[int, ...]
    suffix_min: tuple[float, ...]

    @classmethod
    def build(cls, points: list[tuple[int, float]]) -> "RenderIndex":
        ordered = sorted(points)
        best: list[float] = []
        running = float("inf")
        for _, moment in reversed(ordered):
            running = min(running, moment)
            best.append(running)
        best.reverse()
        return cls(tuple(count for count, _ in ordered), tuple(best))

    def at(self, seq: int) -> float | None:
        index = bisect.bisect_left(self.counts, seq)
        return None if index >= len(self.counts) else self.suffix_min[index]


def _moment(event: Event | None) -> float | None:
    """nguồn: bench/workflows/score_run/services.py:_moment. Lúc dứt câu theo đồng hồ hệ thống của engine: wall_ms − value_ms."""
    if event is None or event.wall_ms is None or event.value_ms is None:
        return None
    return event.wall_ms - event.value_ms


def _first_partial_start(record: SegmentRecord, c: Config) -> float | None:
    """nguồn: bench/workflows/score_run/services.py:_first_partial_start."""
    for partial in record.partials:
        if partial.count == c.first_partial_update_index:
            return _moment(partial)
    return None


def ui_latency(merged: list[Event], segments: dict[int, SegmentRecord], c: Config, client_id: str, session_id: str) -> dict:
    """nguồn: bench/workflows/score_run/services.py:_latency_ui. Trả {"first_text_ms", "finalize_ms", "translation_ms",
    "needed", "unacked"}; raise LogToolError khi vẽ trước bản tin quá dung sai hoặc quá nhiều bản tin không xác nhận
    (bench: RunInvalid 422). Không bao giờ trả số khi đồng hồ sai."""
    index = RenderIndex.build(ui_render_points(merged, c, client_id, session_id))
    first_text, finalize, translation = [], [], []
    needed = unacked = 0
    for record in segments.values():
        t_ref = _moment(record.final)
        t_start = _first_partial_start(record, c)
        first_message = record.partial_sent if record.partial_sent is not None else record.final_sent
        for samples, message, base in (
            (first_text, first_message, t_start if t_start is not None else t_ref),
            (finalize, record.final_sent, t_ref),
            (translation, record.translation_sent, t_ref),
        ):
            if message is None or base is None or message.count is None:
                continue
            if message.wall_ms is None:
                raise LogToolError("message_sent không có wall_ms")
            needed += 1
            rendered = index.at(message.count)
            if rendered is None:
                unacked += 1
                continue
            if rendered - message.wall_ms < -c.clock_tolerance_ms:
                raise LogToolError(f"đồng hồ giao diện lệch: bản tin seq {message.count} được vẽ trước lúc engine gửi "
                                   f"quá {c.clock_tolerance_ms:g} ms")
            samples.append(rendered - base)
    if needed and unacked / needed > c.max_unacked_ratio:
        raise LogToolError(f"quá nhiều bản tin không có xác nhận vẽ: {unacked}/{needed} "
                           f"(giới hạn {c.max_unacked_ratio:.0%})")
    p = c.p95_percent
    return {"first_text_ms": percentile_pair(first_text, p), "finalize_ms": percentile_pair(finalize, p),
            "translation_ms": percentile_pair(translation, p), "needed": needed, "unacked": unacked}


# ---------------------------------------------------------------------------------------------------- phiên
def parse_session_detail(detail: str | None, c: Config) -> dict[str, str]:
    """session_start.detail = 'khóa=giá_trị;...'. Chỉ giữ các khóa đã khai báo; bỏ khóa lạ."""
    out: dict[str, str] = {}
    for pair in (detail or "").split(c.detail_pair_sep):
        key, sep, value = pair.partition(c.detail_value_sep)
        if sep and key in c.detail_keys and key not in out:
            out[key] = value
    return out


def compare_to_thresholds(metric: str, stats: dict, thresholds: dict, c: Config) -> dict[str, str]:
    """{'minimum': đạt|không đạt|không đủ mẫu, 'recommended': ...} cho p95 của `metric` (khóa của Bảng 7.2)."""
    table = thresholds[metric + "_p95"]
    out = {}
    for level in LEVELS:
        if stats["sample_count"] < c.min_samples:
            out[level] = VERDICT_FEW
        else:
            out[level] = VERDICT_PASS if stats["p95"] <= table[level] else VERDICT_FAIL
    return out


def analyze(events: list[Event], c: Config, thresholds: dict, only_client: str | None = None) -> list[dict]:
    """Gom theo session_id (sự kiện session_id null là nhật ký tiến trình, dùng để lấy độ lệch đồng hồ) và tính từng phiên."""
    process_events = [e for e in events if e.session_id is None]
    by_session: dict[str, list[Event]] = {}
    for e in events:
        if e.session_id is not None:
            by_session.setdefault(e.session_id, []).append(e)
    reports = []
    for session_id, session_events in by_session.items():
        reports.append(_analyze_session(session_id, session_events, process_events, c, thresholds, only_client))
    reports.sort(key=lambda r: (r["started_wall_ms"] is None, r["started_wall_ms"] or 0, r["session_id"]))
    return reports


def _analyze_session(session_id: str, events: list[Event], process_events: list[Event], c: Config, thresholds: dict,
                     only_client: str | None) -> dict:
    start = next((e for e in events if e.event == c.ev_session_start), None)
    walls = [e.wall_ms for e in events if e.wall_ms is not None]
    started = start.wall_ms if start is not None and start.wall_ms is not None else (min(walls) if walls else None)
    segments = group_segments(events, c)
    engine, malformed = engine_latency(segments, c)
    merged = ordered_events(process_events, events)
    client_ids = sorted({e.client_id for e in events if e.event == c.ev_ui_rendered and e.client_id is not None})
    if only_client is not None:
        client_ids = [x for x in client_ids if x == only_client]
    clients = {}
    for client_id in client_ids:
        try:
            measured = ui_latency(merged, segments, c, client_id, session_id)
        except LogToolError as exc:
            clients[client_id] = {"error": str(exc)}
            continue
        entry = dict(measured)
        entry["thresholds"] = {m: compare_to_thresholds(m, measured[m], thresholds, c) for m in UI_METRICS}
        entry["error"] = None
        clients[client_id] = entry
    return {
        "session_id": session_id,
        "has_session_start": start is not None,
        "started_wall_ms": started,
        "session_detail": parse_session_detail(start.detail if start is not None else None, c),
        "final_segments": sum(1 for r in segments.values() if r.final is not None),
        "translated_segments": sum(1 for r in segments.values() if r.translate_done is not None),
        "engine": engine,
        "engine_thresholds": {"translate_only_ms": compare_to_thresholds("translate_only_ms", engine["translate_only_ms"],
                                                                         thresholds, c)},
        "decode_malformed": malformed,
        "clients": clients,
    }


# ---------------------------------------------------------------------------------------------------- in
LABELS = {"first_text_ms": "chữ tạm đầu tiên", "finalize_ms": "chốt câu gốc", "translation_ms": "bản dịch"}


def _stat(stats: dict) -> str:
    if stats["sample_count"] == 0:
        return "không có mẫu"
    return f"median {stats['median']:.0f} / p95 {stats['p95']:.0f} ms (n={stats['sample_count']})"


def _verdicts(v: dict[str, str]) -> str:
    return f"tối thiểu: {v['minimum']}; khuyến nghị: {v['recommended']}"


def _utc(ms: float | None) -> str:
    if ms is None:
        return "không rõ"
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def format_report(reports: list[dict], bad_lines: int, c: Config) -> str:
    lines: list[str] = []
    if bad_lines:
        lines.append(f"CẢNH BÁO: bỏ qua {bad_lines} dòng nhật ký hỏng (không phải JSON của một sự kiện).")
    if not reports:
        lines.append("Không có phiên nào (không có sự kiện nào mang session_id).")
    for r in reports:
        lines.append("")
        lines.append(f"== Phiên {r['session_id']}  bắt đầu {_utc(r['started_wall_ms'])}")
        if not r["has_session_start"]:
            lines.append("  Không có session_start trong nhật ký của phiên này; công cụ không đoán loại phiên.")
        d = r["session_detail"]
        if d:
            lines.append("  Cấu hình: " + "; ".join(f"{k}={d[k]}" for k in c.detail_keys if k in d)
                         + "  (chiều dịch không ghi riêng trong nhật ký; xem gói asr/mt)")
        lines.append(f"  Câu chốt: {r['final_segments']}; bản dịch xong: {r['translated_segments']}")
        e = r["engine"]
        lines.append("  Trong engine (không tính tới lúc vẽ):")
        lines.append(f"    chốt câu (value_ms):  {_stat(e['finalize_ms'])}")
        lines.append(f"    dịch một câu:         {_stat(e['translate_only_ms'])}   | {_verdicts(r['engine_thresholds']['translate_only_ms'])}")
        lines.append(f"    giải mã khi chốt:     {_stat(e['finalize_decode_ms'])}")
        if r["decode_malformed"]:
            lines.append(f"    CẢNH BÁO: {r['decode_malformed']} final_emitted có detail sai dạng decode_ms=<x.y>, bỏ khỏi mẫu giải mã.")
        if not r["clients"]:
            lines.append("  Không có mốc giao diện (không có ui_rendered): không in ba đại lượng tới lúc vẽ.")
        for client_id, entry in r["clients"].items():
            lines.append(f"  Giao diện {client_id}:")
            if entry["error"]:
                lines.append(f"    LỖI, không in số: {entry['error']}")
                continue
            for metric in UI_METRICS:
                lines.append(f"    {LABELS[metric]:<20} {_stat(entry[metric])}   | {_verdicts(entry['thresholds'][metric])}")
                if entry[metric]["sample_count"] and entry[metric]["sample_count"] <= c.p95_is_max_up_to_samples:
                    lines.append(f"      (n <= {c.p95_is_max_up_to_samples}: p95 chính là giá trị lớn nhất)")
            lines.append(f"    bản tin cần đo: {entry['needed']}; không có xác nhận vẽ: {entry['unacked']}"
                         + (" (đã loại khỏi mẫu)" if entry["unacked"] else ""))
    return "\n".join(lines)


def build_json(reports: list[dict], bad_lines: int, inputs: list[str]) -> dict:
    return {"tool": "latency_from_log", "inputs": [os.path.basename(os.path.normpath(p)) for p in inputs],
            "bad_lines": bad_lines, "sessions": reports}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Tính độ trễ tới lúc giao diện vẽ từ nhật ký engine (chỉ thư viện chuẩn).")
    parser.add_argument("inputs", nargs="+", help="tệp .jsonl hoặc thư mục data\\logs")
    parser.add_argument("--client-id", help="chỉ in giao diện này")
    parser.add_argument("--json", metavar="OUT", help="ghi kết quả máy đọc được (chỉ số đo, không chữ)")
    args = parser.parse_args(argv)
    c = load_config()
    thresholds = load_thresholds()
    try:
        paths = list_log_files(args.inputs)
    except FileNotFoundError as exc:
        print(f"Không tìm thấy: {exc}", file=sys.stderr)
        return EXIT_NO_INPUT
    if not paths:
        print("Không có tệp .jsonl nào trong đầu vào.", file=sys.stderr)
        return EXIT_NO_INPUT
    events, bad = read_events(paths)
    reports = analyze(events, c, thresholds, args.client_id)
    print(f"Đọc {len(paths)} tệp, {len(events)} sự kiện.")
    print(format_report(reports, bad, c))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(build_json(reports, bad, args.inputs), handle, ensure_ascii=False, indent=2)
        print(f"\nĐã ghi {args.json}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
