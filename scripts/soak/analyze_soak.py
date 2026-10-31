# ===WCA-CHECKPOINT-START===
# workflow: soak (ngoài layer, scripts/)
# clause: không thuộc hợp đồng (công cụ ngoài ba layer)
# component: analyze_soak
# last_updated_by: coding-agent@2026-10-31#010
# last_updated_at: 2026-10-31T00:00:00+07:00
#
# EXPERIENCES:
#   - id: soak-EXP-001
#     content: >
#       Hàm tính (phân vị, gom câu, độ trễ translation_ms) chép từ scripts/log_tools/latency_from_log.py, nguồn gốc là
#       bench/workflows/score_run; không import vì hai công cụ độc lập. Mỗi hàm chép có dòng "nguồn:".
#   - id: soak-EXP-002
#     content: >
#       Mẫu tài nguyên (resource_samples) chỉ có wall_ms, không có stream_ms. Mốc 0 của dòng âm thanh trên đồng hồ tường
#       được ước lượng bằng trung vị của (wall_ms - value_ms - stream_ms) trên các final_emitted (khoảng 4-5 s sau
#       session_start vì engine nạp mô hình trước). Gán mẫu vào lần lặp bằng mốc này, không bằng giờ tường thô.
#   - id: soak-EXP-003
#     content: >
#       Ranh giới lần lặp lấy từ clip_offsets của run_manifest (thứ bậc thật bench đã phát) nếu có; soak_layout.json là
#       dự phòng và để đối chiếu độ lệch. So ngưỡng bằng số nguyên (last*100 <= first*phần_trăm) để ca sát 1,20 không bị
#       sai số dấu phẩy động.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       40 test xanh 3 lần; năm phép cắn (mốc đầu = lần lặp 2, không bỏ 120 s đầu, median thay p95 ở R2, lấy cả phần test,
#       gán lần lặp theo giờ tường) đều làm đúng các test liên quan đỏ.
#     how: >
#       py -3.11 -m unittest discover -s scripts\soak\tests (3 lần); phép cắn trên bản chép ngoài kho (scratchpad).
#     result: >
#       Ran 40 tests, OK x3; phép cắn đỏ 2, 3, 1, 2, 4 test.
#     recorded_at: 2026-10-31T00:00:00+07:00
#   - claim: >
#       Đường chạy đủ: dựng 20 đoạn, validate-dataset ok, bench run mã thoát 0, analyze_soak in đủ mục, hai lần lặp cùng 10 câu chốt.
#     how: >
#       Các lệnh trong results/soak/s007_dryrun.md.
#     result: >
#       R1 và R4 đạt; R2, R3 không đủ dữ liệu (lượt thử ngắn hơn 120 s khởi động, đúng thiết kế).
#     recorded_at: 2026-10-31T00:00:00+07:00
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""So đầu phiên với cuối phiên của một lần chạy `bench run` dài (B-005), theo "Quy tắc chốt trước" của plan session010.
Chỉ thư viện chuẩn.

    py -3.11 scripts\\soak\\analyze_soak.py --run-dir <thư mục lần chạy> --layout <soak_layout.json> [--bench-exit-code N]
        [--json OUT]

Công cụ không đọc và không in chữ nhận dạng, bản dịch hay chữ tham chiếu: chỉ số đo.
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import statistics
import sys
import tomllib
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "configs.toml")
EXIT_OK, EXIT_NO_INPUT = 0, 2


class SoakError(Exception):
    """Đầu vào thiếu hoặc sai hình dạng."""


def load_config(path: str = CONFIG_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


# ---------------------------------------------------------------------------------------------------- sự kiện
def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


@dataclass(frozen=True)
class Event:
    """Chỉ các trường cần. Cố ý không có `text`."""

    event: str
    segment_id: int | None
    stream_ms: int | None
    value_ms: float | None
    detail: str | None
    mono_ms: float | None
    wall_ms: float | None
    session_id: str | None

    @classmethod
    def from_json_line(cls, line: str) -> "Event":
        """nguồn: scripts/log_tools/latency_from_log.py:Event.from_json_line (bỏ các trường giao diện)."""
        try:
            raw = json.loads(line)
        except ValueError as exc:
            raise ValueError("log line is not JSON") from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("event"), str):
            raise ValueError("not a log event")

        def num(key: str) -> float | None:
            return float(raw[key]) if _is_number(raw.get(key)) else None

        seg, stream = raw.get("segment_id"), raw.get("stream_ms")
        return cls(event=raw["event"], segment_id=seg if isinstance(seg, int) and not isinstance(seg, bool) else None,
                   stream_ms=stream if isinstance(stream, int) and not isinstance(stream, bool) else None,
                   value_ms=num("value_ms"), detail=raw["detail"] if isinstance(raw.get("detail"), str) else None,
                   mono_ms=num("mono_ms"), wall_ms=num("wall_ms"),
                   session_id=raw["session_id"] if isinstance(raw.get("session_id"), str) else None)


def read_events(path: str, session_id: str | None = None) -> tuple[list[Event], int]:
    events, bad = [], 0
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                event = Event.from_json_line(line)
            except ValueError:
                bad += 1
                continue
            if session_id is not None and event.session_id not in (None, session_id):
                continue
            events.append(event)
    return events, bad


@dataclass(frozen=True)
class Sample:
    wall_ms: float
    cpu_percent: float
    rss_mb: float


def read_samples(path: str) -> list[Sample]:
    out = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                out.append(Sample(float(raw["wall_ms"]), float(raw["cpu_percent"]), float(raw["rss_mb"])))
            except (ValueError, KeyError, TypeError):
                continue
    return out


# ---------------------------------------------------------------------------------------------------- thống kê
def percentile_pair(values: list[float], p95_percent: int) -> dict:
    """nguồn: scripts/log_tools/latency_from_log.py:percentile_pair (gốc bench score_run). p95 theo thứ hạng gần nhất."""
    count = len(values)
    if count == 0:
        return {"median": None, "p95": None, "sample_count": 0}
    ordered = sorted(values)
    rank = (p95_percent * count + 99) // 100
    return {"median": float(statistics.median(ordered)), "p95": float(ordered[max(rank, 1) - 1]), "sample_count": count}


def slope_per_hour(points: list[tuple[float, float]]) -> float | None:
    """Hồi quy tuyến tính bình phương tối thiểu của (giờ, giá trị). Dưới hai điểm hoặc cùng một thời điểm -> None."""
    if len(points) < 2:
        return None
    mean_x = sum(x for x, _ in points) / len(points)
    mean_y = sum(y for _, y in points) / len(points)
    var = sum((x - mean_x) ** 2 for x, _ in points)
    if var == 0:
        return None
    return sum((x - mean_x) * (y - mean_y) for x, y in points) / var


@dataclass
class SegmentRecord:
    """nguồn: scripts/log_tools/latency_from_log.py:SegmentRecord (rút gọn)."""

    final: Event | None = None
    translate_done: Event | None = None
    translation_sent: Event | None = None


def group_segments(events: list[Event], cfg: dict) -> dict[int, SegmentRecord]:
    """nguồn: scripts/log_tools/latency_from_log.py:group_segments (rút gọn: chỉ final, translate_done, bản dịch gửi)."""
    f = cfg["files"]
    segments: dict[int, SegmentRecord] = {}
    for e in events:
        if e.segment_id is None:
            continue
        rec = segments.setdefault(e.segment_id, SegmentRecord())
        if e.event == f["final_event"] and rec.final is None:
            rec.final = e
        elif e.event == f["translate_done_event"] and rec.translate_done is None:
            rec.translate_done = e
        elif e.event == f["message_sent_event"] and e.detail == f["translation_kind"] and rec.translation_sent is None:
            rec.translation_sent = e
    return segments


@dataclass(frozen=True)
class SegmentPoint:
    """Một câu chốt: lúc chốt trên dòng âm thanh (stream_ms của final_emitted) và ba số đo (None nếu thiếu mốc)."""

    stream_ms: int
    finalize_ms: float | None
    translation_ms: float | None
    translate_only_ms: float | None


def segment_points(segments: dict[int, SegmentRecord]) -> list[SegmentPoint]:
    """finalize_ms = final_emitted.value_ms; translation_ms = từ dứt câu tới message_sent bản dịch (mốc engine):
    sent.mono − final.mono + final.value (nguồn: latency_from_log.engine_latency); translate_only = translate_done.value_ms."""
    out = []
    for rec in segments.values():
        final = rec.final
        if final is None or final.stream_ms is None:
            continue
        finalize = final.value_ms
        translation = None
        sent = rec.translation_sent
        if finalize is not None and sent is not None and sent.mono_ms is not None and final.mono_ms is not None:
            translation = sent.mono_ms - final.mono_ms + finalize
        only = rec.translate_done.value_ms if rec.translate_done is not None else None
        out.append(SegmentPoint(final.stream_ms, finalize, translation, only))
    out.sort(key=lambda p: p.stream_ms)
    return out


# ---------------------------------------------------------------------------------------------------- lần lặp
def layout_bounds(layout: dict) -> tuple[list[int], list[int]]:
    """(starts, ends) theo stream_ms của từng lần lặp, tính từ soak_layout.json: lần lặp 1 bắt đầu ở lead_silence_ms,
    mỗi đoạn chiếm duration_ms, giữa hai đoạn gap_ms. ends = lúc hết đoạn cuối của lần lặp."""
    lead, gap = layout["lead_silence_ms"], layout["gap_ms"]
    starts, ends = [], []
    cursor = lead
    for it in layout["iterations"]:
        starts.append(cursor)
        for clip in it["clips"]:
            cursor += clip["duration_ms"]
            end = cursor
            cursor += gap
        ends.append(end)
    return starts, ends


def manifest_bounds(layout: dict, clip_offsets: list[dict]) -> tuple[list[int], list[int]] | None:
    """Ranh giới lấy từ clip_offsets của run_manifest (đoạn đầu và đoạn cuối của từng lần lặp). None nếu thiếu đoạn nào."""
    by_id = {c["clip_id"]: c for c in clip_offsets}
    starts, ends = [], []
    for it in layout["iterations"]:
        first, last = by_id.get(it["clips"][0]["clip_id"]), by_id.get(it["clips"][-1]["clip_id"])
        if first is None or last is None:
            return None
        starts.append(first["start_stream_ms"])
        ends.append(last["end_stream_ms"])
    return starts, ends


def iteration_of(stream_ms: float, starts: list[int]) -> int:
    """Lần lặp (1..N) chứa mốc stream_ms: lần lặp k phủ [starts[k-1], starts[k]); trước starts[0] tính vào lần lặp 1.
    Theo dòng âm thanh, không theo giờ tường."""
    return max(bisect.bisect_right(starts, stream_ms), 1)


def stream_anchor(events: list[Event], cfg: dict) -> float | None:
    """Mốc 0 của dòng âm thanh trên đồng hồ tường: trung vị của (wall_ms − value_ms − stream_ms) trên final_emitted
    (dứt câu theo đồng hồ tường trừ vị trí dứt câu trên dòng). Dự phòng: wall_ms của session_start."""
    f = cfg["files"]
    offsets = [e.wall_ms - e.value_ms - e.stream_ms for e in events
               if e.event == f["final_event"] and e.wall_ms is not None and e.value_ms is not None and e.stream_ms is not None]
    if offsets:
        return float(statistics.median(offsets))
    start = next((e.wall_ms for e in events if e.event == f["session_start_event"] and e.wall_ms is not None), None)
    return start


# ---------------------------------------------------------------------------------------------------- phán quyết
def judge_exit(bench_exit_code: int | None, ended_reason: str | None, error_code: str | None, error_events: int,
               cfg: dict) -> str:
    """R1: mã thoát bench run = 0, phiên kết thúc bình thường (source_ended), 0 sự kiện lỗi."""
    L = cfg["labels"]
    if bench_exit_code is None or ended_reason is None:
        return L["insufficient"]
    ok = bench_exit_code == 0 and ended_reason == "source_ended" and error_code is None and error_events == 0
    return L["pass"] if ok else L["fail"]


def judge_ratio(first: float | None, last: float | None, max_percent: int, cfg: dict) -> str:
    """last <= max_percent% của first, so bằng số nguyên (không sai số dấu phẩy động ở ca sát ngưỡng)."""
    L = cfg["labels"]
    if first is None or last is None:
        return L["insufficient"]
    return L["pass"] if last * 100 <= first * max_percent else L["fail"]


def judge_latency(first: dict, last: dict, cfg: dict) -> dict:
    """R2: p95 finalize_ms và p95 translation_ms cuối <= 120% đầu. Trả {"finalize_ms", "translation_ms", "overall"}."""
    L, pct = cfg["labels"], cfg["verdict"]["latency_max_percent"]
    parts = {m: judge_ratio(first[m]["p95"], last[m]["p95"], pct, cfg) for m in ("finalize_ms", "translation_ms")}
    values = list(parts.values())
    parts["overall"] = L["fail"] if L["fail"] in values else (L["insufficient"] if L["insufficient"] in values else L["pass"])
    return parts


def judge_memory(first_median: float | None, last_median: float | None, cfg: dict) -> str:
    return judge_ratio(first_median, last_median, cfg["verdict"]["rss_max_percent"], cfg)


def judge_chunks(chunks_dropped: int | None, cfg: dict) -> str:
    L = cfg["labels"]
    if chunks_dropped is None:
        return L["insufficient"]
    return L["pass"] if chunks_dropped == 0 else L["fail"]


def overall(labels: list[str], cfg: dict) -> str:
    L = cfg["labels"]
    if L["fail"] in labels:
        return L["fail"]
    return L["insufficient"] if L["insufficient"] in labels else L["pass"]


# ---------------------------------------------------------------------------------------------------- phân tích
def _metric_stats(points: list[SegmentPoint], p: int) -> dict:
    return {"finalize_ms": percentile_pair([x.finalize_ms for x in points if x.finalize_ms is not None], p),
            "translation_ms": percentile_pair([x.translation_ms for x in points if x.translation_ms is not None], p),
            "translate_only_ms": percentile_pair([x.translate_only_ms for x in points if x.translate_only_ms is not None], p)}


def analyze(manifest: dict, layout: dict, events: list[Event], samples: list[Sample], cfg: dict,
            bench_exit_code: int | None = None) -> dict:
    v = cfg["verdict"]
    p = v["p95_percent"]
    warmup_ms = v["warmup_audio_s"] * 1000
    session = manifest.get("session") or {}
    n_layout = len(layout["iterations"])

    layout_starts, layout_ends = layout_bounds(layout)
    starts, ends, bounds_source = layout_starts, layout_ends, "layout"
    mb = manifest_bounds(layout, manifest.get("clip_offsets") or [])
    drift = None
    if mb is not None:
        starts, ends, bounds_source = mb[0], mb[1], "clip_offsets"
        drift = max(abs(a - b) for a, b in zip(mb[0], layout_starts)) if mb[0] else 0

    anchor = stream_anchor(events, cfg)
    points = segment_points(group_segments(events, cfg))
    by_iter: dict[int, list[SegmentPoint]] = {k: [] for k in range(1, n_layout + 1)}
    for point in points:
        by_iter[min(iteration_of(point.stream_ms, starts), n_layout)].append(point)

    sample_rows = []   # (thời điểm trên dòng âm thanh, mẫu)
    if anchor is not None:
        sample_rows = [(s.wall_ms - anchor, s) for s in samples]
    samples_by_iter: dict[int, list[Sample]] = {k: [] for k in range(1, n_layout + 1)}
    for t, s in sample_rows:
        samples_by_iter[min(iteration_of(t, starts), n_layout)].append(s)

    audio_ms = session.get("audio_duration_ms")
    complete = [k for k in range(1, n_layout + 1) if audio_ms is None or audio_ms >= ends[k - 1]]
    last_k = max(complete) if complete else 0

    per_iteration = []
    for k in range(1, n_layout + 1):
        st = _metric_stats(by_iter[k], p)
        ss = samples_by_iter[k]
        per_iteration.append({
            "k": k, "final_segments": len(by_iter[k]), "translated": st["translation_ms"]["sample_count"],
            "finalize_ms": st["finalize_ms"], "translation_ms": st["translation_ms"], "translate_only_ms": st["translate_only_ms"],
            "rss_mb_median": float(statistics.median([s.rss_mb for s in ss])) if ss else None,
            "cpu_percent_p95": percentile_pair([s.cpu_percent for s in ss], p)["p95"] if ss else None,
            "samples": len(ss), "complete": k in complete,
        })

    # Mốc đầu: lần lặp 1 bỏ 120 s âm thanh đầu. Mốc cuối: lần lặp đủ cuối cùng.
    first_points = [x for x in by_iter[1] if x.stream_ms >= warmup_ms]
    first_samples = [s for t, s in sample_rows if t >= warmup_ms and iteration_of(t, starts) == 1]
    first_stats = _metric_stats(first_points, p)
    first_rss = float(statistics.median([s.rss_mb for s in first_samples])) if first_samples else None
    have_last = last_k >= 2
    last_stats = _metric_stats(by_iter[last_k], p) if have_last else _metric_stats([], p)
    last_rss = per_iteration[last_k - 1]["rss_mb_median"] if have_last else None

    r2 = judge_latency(first_stats, last_stats, cfg)
    r3 = judge_memory(first_rss, last_rss, cfg)
    error_events = sum(1 for e in events if e.event == cfg["files"]["session_error_event"])
    r1 = judge_exit(bench_exit_code, session.get("ended_reason"), session.get("error_code"), error_events, cfg)
    chunks = session.get("chunks_dropped")
    r4 = judge_chunks(chunks, cfg)
    total = overall([r1, r2["overall"], r3, r4], cfg)

    # độ nhạy: R2 lấy lần lặp 2 làm mốc đầu (không bỏ khởi động)
    sensitivity = None
    if last_k >= 3:
        base2 = _metric_stats(by_iter[2], p)
        sensitivity = judge_latency(base2, last_stats, cfg)

    after_warmup = [(t / 3600_000, s.rss_mb) for t, s in sample_rows if t >= warmup_ms]
    gap_limit = v["sample_gap_limit_s"] * 1000
    walls = sorted(s.wall_ms for s in samples)
    gaps = sum(1 for a, b in zip(walls, walls[1:]) if b - a > gap_limit)
    first_n = per_iteration[0]["final_segments"]
    deviating = [it["k"] for it in per_iteration[1:] if it["complete"] and first_n
                 and abs(it["final_segments"] - first_n) * 100 > first_n * v["segment_count_deviation_percent"]]
    cpu_p95 = percentile_pair([s.cpu_percent for s in samples], p)["p95"]
    peak = max((s.rss_mb for s in samples), default=None)

    return {
        "note": cfg["labels"]["machine_note"], "run_id": manifest.get("run_id"), "repeats": n_layout, "last_iteration": last_k,
        "bounds_source": bounds_source, "bounds_drift_ms": drift, "anchor_found": anchor is not None,
        "per_iteration": per_iteration,
        "baseline": {"final_segments": len(first_points), "samples": len(first_samples), "rss_mb_median": first_rss, **first_stats},
        "last": {"iteration": last_k, **last_stats, "rss_mb_median": last_rss},
        "whole_session": {
            "bench_exit_code": bench_exit_code, "ended_reason": session.get("ended_reason"), "error_code": session.get("error_code"),
            "error_events": error_events, "chunks_dropped": chunks, "audio_duration_ms": audio_ms,
            "rss_mb_peak": peak, "rss_slope_mb_per_hour": slope_per_hour(after_warmup), "sample_gaps_over_limit": gaps,
            "cpu_percent_p95": cpu_p95, "samples": len(samples),
        },
        "verdict": {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "overall": total, "R2_sensitivity_iteration2": sensitivity},
        "extra": {
            "rss_peak_vs_limit": None if peak is None else ("trong giới hạn" if peak <= v["rss_peak_limit_mb"] else "vượt giới hạn"),
            "rss_peak_limit_mb": v["rss_peak_limit_mb"],
            "cpu_p95_vs_limit": None if cpu_p95 is None else ("trong giới hạn" if cpu_p95 <= v["cpu_p95_limit_percent"] else "vượt giới hạn"),
            "cpu_p95_limit_percent": v["cpu_p95_limit_percent"],
            "iterations_with_segment_count_deviation": deviating,
        },
    }


def analyze_run_dir(run_dir: str, layout_path: str, cfg: dict, bench_exit_code: int | None = None) -> dict:
    manifest_path = os.path.join(run_dir, cfg["files"]["run_manifest"])
    try:
        with open(manifest_path, encoding="utf-8") as handle:
            manifest = json.load(handle)
        with open(layout_path, encoding="utf-8") as handle:
            layout = json.load(handle)
        events, _ = read_events(os.path.join(run_dir, manifest["log_events_path"]), (manifest.get("session") or {}).get("session_id"))
        samples = read_samples(os.path.join(run_dir, manifest["resource_samples_path"]))
    except (OSError, KeyError, ValueError) as exc:
        raise SoakError(f"không đọc được lần chạy hoặc layout: {exc}") from exc
    return analyze(manifest, layout, events, samples, cfg, bench_exit_code)


# ---------------------------------------------------------------------------------------------------- in
def _st(stats: dict | None) -> str:
    if not stats or stats["sample_count"] == 0:
        return "không có mẫu"
    return f"median {stats['median']:.0f} / p95 {stats['p95']:.0f} ms (n={stats['sample_count']})"


def _f(value: float | None, fmt: str = "{:.1f}") -> str:
    return "không có" if value is None else fmt.format(value)


def format_report(r: dict) -> str:
    lines = [f"Lần chạy {r['run_id']}: {r['repeats']} lần lặp, lần lặp đủ cuối = {r['last_iteration']}",
             f"Nhãn: {r['note']}",
             f"Ranh giới lần lặp: {r['bounds_source']}" + ("" if r["bounds_drift_ms"] is None
                                                            else f" (lệch so với layout tối đa {r['bounds_drift_ms']} ms)"),
             "", "Theo từng lần lặp:"]
    if not r["anchor_found"]:
        lines.append("  CẢNH BÁO: không tìm được mốc 0 của dòng âm thanh; không gán được mẫu tài nguyên.")
    for it in r["per_iteration"]:
        lines.append(f"  [{it['k']:>2}]{'' if it['complete'] else ' (chưa đủ)'} câu chốt {it['final_segments']}, dịch {it['translated']}; "
                     f"chốt câu {_st(it['finalize_ms'])}; dịch từ dứt câu {_st(it['translation_ms'])}; "
                     f"dịch một câu {_st(it['translate_only_ms'])}; rss median {_f(it['rss_mb_median'])} MB; "
                     f"CPU p95 {_f(it['cpu_percent_p95'])}% (mẫu {it['samples']})")
    b, last = r["baseline"], r["last"]
    lines += ["", f"Mốc đầu (lần lặp 1, bỏ khởi động): câu {b['final_segments']}, mẫu {b['samples']}; chốt câu {_st(b['finalize_ms'])}; "
                  f"dịch {_st(b['translation_ms'])}; rss median {_f(b['rss_mb_median'])} MB",
              f"Mốc cuối (lần lặp {last['iteration']}): chốt câu {_st(last['finalize_ms'])}; dịch {_st(last['translation_ms'])}; "
              f"rss median {_f(last['rss_mb_median'])} MB"]
    w = r["whole_session"]
    lines += ["", "Toàn phiên:",
              f"  mã thoát bench run: {w['bench_exit_code'] if w['bench_exit_code'] is not None else 'không được cung cấp'}; "
              f"kết thúc: {w['ended_reason']}; mã lỗi: {w['error_code']}; sự kiện lỗi: {w['error_events']}",
              f"  chunks_dropped: {w['chunks_dropped']}; thời lượng âm thanh: {w['audio_duration_ms']} ms",
              f"  đỉnh rss: {_f(w['rss_mb_peak'])} MB; độ dốc rss: {_f(w['rss_slope_mb_per_hour'])} MB/giờ (sau khởi động); "
              f"khoảng trống lấy mẫu > giới hạn: {w['sample_gaps_over_limit']}; CPU p95: {_f(w['cpu_percent_p95'])}%"]
    v = r["verdict"]
    lines += ["", "Phán quyết:",
              f"  R1 không lỗi dừng: {v['R1']}",
              f"  R2 độ trễ (p95 cuối <= 120% đầu): {v['R2']['overall']} (chốt câu: {v['R2']['finalize_ms']}; dịch: {v['R2']['translation_ms']})",
              f"  R3 bộ nhớ (median rss cuối <= 110% đầu): {v['R3']}",
              f"  R4 không mất âm thanh: {v['R4']}",
              f"  TỔNG: {v['overall']}  [{r['note']}]", "", "Báo kèm (không phải tiêu chí):"]
    s = v["R2_sensitivity_iteration2"]
    lines.append("  R2 khi lấy lần lặp 2 làm mốc đầu: " + ("không đủ lần lặp" if s is None else
                 f"{s['overall']} (chốt câu: {s['finalize_ms']}; dịch: {s['translation_ms']})"))
    e = r["extra"]
    lines.append(f"  đỉnh rss so với {e['rss_peak_limit_mb']} MB: {e['rss_peak_vs_limit'] or 'không có'}")
    lines.append(f"  CPU p95 so với {e['cpu_p95_limit_percent']}%: {e['cpu_p95_vs_limit'] or 'không có'}")
    dev = e["iterations_with_segment_count_deviation"]
    lines.append("  lần lặp có số câu chốt lệch quá 10% so với lần lặp 1: " + (", ".join(map(str, dev)) if dev else "không có"))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="So đầu phiên với cuối phiên của lần chạy bench dài (chỉ thư viện chuẩn).")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--layout", required=True)
    parser.add_argument("--bench-exit-code", type=int, help="mã thoát của `bench run` (R1); thiếu thì R1 là 'không đủ dữ liệu'")
    parser.add_argument("--json", metavar="OUT")
    args = parser.parse_args(argv)
    try:
        report = analyze_run_dir(args.run_dir, args.layout, load_config(), args.bench_exit_code)
    except SoakError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return EXIT_NO_INPUT
    print(format_report(report))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        print(f"\nĐã ghi {args.json}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
