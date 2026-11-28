# ===WCA-CHECKPOINT-START===
# workflow: score_longform
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-11-28#B-024b
# last_updated_at: 2026-11-28T09:00:00+07:00
#
# EXPERIENCES:
#   - id: score_longform-EXP-001
#     content: >
#       Điểm giao tiếp `longform-score` (`bench longform-score`, hợp đồng api 2.8.0, kiểu `longform_score_order` vào và
#       `list[longform_score]` ra; thêm ở 2.4.0, đủ các kiểu `longform_*` trong data_schema) chấm một lần chạy phát lại bài nói dài
#       theo answer_key dựng sẵn: phân bố độ dài câu chốt, F1 ranh giới theo mức khoảng lặng (dung sai +-500 ms), F1 dấu câu, độ trễ
#       chốt p50/p95, tỉ lệ cắt vụn. Số đo B-015 là số nền trước A1/A2, không đại diện lời nói tự nhiên (ranh giới là chỗ nối nhân tạo).
#   - id: score_longform-EXP-002
#     content: >
#       VAD cắt cưỡng bức khoảng mỗi 8 s (sự kiện forced_cut): câu dứt bằng forced_cut bắt đầu tại chỗ cắt hoặc speech_start gần nhất
#       trước nó, không phải speech_start cũ. Bản đầu tính sai chỗ này (câu dài 25-31 s), đã sửa kèm test và phép cắn M7.
#   - id: score_longform-EXP-003
#     content: >
#       Rào chặn bộ kiểm tra: dataset_id bắt đầu bằng `v5test-` bị từ chối (ERR_VALIDATION) vì bộ kiểm tra chỉ dùng một lần; tiền tố nằm ở
#       forbidden_dataset_id_prefixes trong configs.toml, mở khi chạy kiểm tra chính thức. Hai phiên B-015 và B-022/B-022b đều không chạm `v5test-*`.
#   - id: score_longform-EXP-004
#     content: >
#       Đáp án L2-ARCTIC không có dấu câu nên F1 dấu câu của en-l2vi bằng 0 là do bộ đáp án, không phải lỗi engine. Các ngưỡng 15 s, 30 từ,
#       1,5 s là tham số của lệnh chấm lấy từ plan, không phải ngưỡng sản phẩm. B-022 và B-022b dùng lệnh này với tham số như B-015v3 trên
#       bộ tiếng Đức, cờ ghép câu tắt/bật; `replay_order` chỉ có một direction mỗi lượt nên B-022 là de-vi, B-022b là de-en.
#   - id: score_longform-EXP-005
#     content: >
#       B-024b (28/11/2026) sửa `_punctuation` theo data_schema 2.4.0 (làm rõ 21/11; trước là UP-001 của B-024): trả None khi chữ chốt của
#       ASR HOẶC đáp án (ghép reference_text) không có dấu nào thuộc punctuation_marks. Đổi kết quả ở đúng một trường hợp: đáp án không dấu
#       + ASR có dấu (bộ en-l2vi), từ danh sách F1 0 sang null; ba trường hợp còn lại giữ nguyên. Có ba test và phép cắn (bỏ nhánh mới thì
#       test đáp án-không-dấu đỏ). Số cũ en-l2vi của B-015, B-015v3, B-019, B-019b không sửa; không khóa v5 nào dùng F1 dấu câu này.
#
# UNSOLVED_PROBLEMS:
#   - id: score_longform-UP-002
#     content: >
#       ru: điểm dứt câu của engine lệch 0,7-2,7 s so với ranh giới gốc ở clip đầu (F1 ranh giới 0,11); chưa tìm nguyên nhân (B-015).
#
# EVIDENCE:
#   - claim: >
#       Tám lần chạy dev (4 bộ v5dev-* x 2) được chấm bằng longform-score; bảng chỉ số và hạn chế ghi trong báo cáo B-015.
#     how: >
#       Đọc results/bench/b015_report.md và điểm thô results/bench/b015_scores_en.json (cùng loại tệp cho vi, ru, en-l2vi).
#     result: >
#       894 passed + 11 skipped mỗi lần chạy x3 (results/bench/b015_tests_3.txt là lần cuối); contract + build_pack 235 passed.
#     recorded_at: 2026-11-21
#   - claim: >
#       Bảy phép cắn M1-M7 của B-015 (dung sai, câu cuối, rào chặn bộ kiểm tra, ...) đều bị test bắt.
#     how: >
#       Sửa tạm một dòng rồi chạy tests/score_longform; kết quả ở results/bench/b015_mutation.txt.
#     result: >
#       Mỗi phép cắn có ít nhất một test đỏ (đọc trực tiếp trong tệp).
#     recorded_at: 2026-11-21
#   - claim: >
#       B-022 (de-vi) và B-022b (de-en) dùng longform-score trên bộ v5chk-de-longform-v3, cờ ghép câu tắt/bật, mỗi bên một lượt; tham số
#       ghép câu không chỉnh. B-022 không chấm đạt/trượt.
#     how: >
#       Đọc results/bench/b022_report.md và results/bench/b022b_report.md; điểm B-022 ở results/bench/b022_scores_de_on.json (và _off);
#       chỉ mục nhật ký results/bench/b022_log_index.json và results/bench/b022b_log_index.json.
#     result: >
#       B-022 (tắt/bật): F1 ranh giới 0,387/0,512, chốt p50/p95 641/1547 và 859/3875 ms. Tải nền lượt bật 20-28 %, nên p95 bật có thể bị
#       phóng đại. Test: 906 passed + 8 skipped x3 (results/bench/b022_tests_clean_3.txt, results/bench/b022b_tests_clean_3.txt).
#     recorded_at: 2026-11-26
#
# NOTES:
#   - content: >
#       Khối này viết ở B-024 (dọn nợ D6) chỉ từ các báo cáo B-015, B-022, B-022b, không chạy lại phép đo. B-015v3 (bộ -v3) không dùng
#       làm nguồn. Mã không đổi ở B-024 (B-024b sửa `_punctuation`, EXP-005). F1 ranh giới và F1 dấu câu của B-022 là mức thời gian +-500 ms, không phải F1 mức chữ.
# ===WCA-CHECKPOINT-END===

from __future__ import annotations

import difflib
import statistics
import unicodedata

from .adapters import AnswerKeyFiles, DatasetFiles, RunLogFiles, RunSource, ScoreFiles
from .entities import (
    AnswerKey, ClipOffset, ClipSegments, Counts, InputInvalid, LogEvent, LongformConfig, MS_PER_SECOND, Order,
    OrderInvalid, RunInfo, Segment,
)


# ---------------------------------------------------------------------------------------------------- phân vị
def rank_value(ordered: list[float], percent: int) -> float:
    """Phần tử thứ ceil(percent * n / 100) của dãy sắp tăng (thứ hạng gần nhất, không nội suy)."""
    rank = (percent * len(ordered) + 99) // 100
    return float(ordered[max(rank, 1) - 1])


def distribution(values: list[float], c: LongformConfig) -> dict:
    if not values:
        return {"median": 0.0, "p90": 0.0, "p99": 0.0, "max": 0.0, "sample_count": 0}
    ordered = sorted(values)
    return {"median": float(statistics.median(ordered)), "p90": rank_value(ordered, c.p90_percent),
            "p99": rank_value(ordered, c.p99_percent), "max": float(ordered[-1]), "sample_count": len(ordered)}


def percentile_pair(values: list[float], p95_percent: int) -> dict:
    if not values:
        return {"median": 0.0, "p95": 0.0, "sample_count": 0}
    ordered = sorted(values)
    return {"median": float(statistics.median(ordered)), "p95": rank_value(ordered, p95_percent), "sample_count": len(ordered)}


def prf(counts: Counts) -> dict:
    precision = counts.tp / (counts.tp + counts.fp) if counts.tp + counts.fp else 0.0
    recall = counts.tp / (counts.tp + counts.fn) if counts.tp + counts.fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "true_positive": counts.tp,
            "false_positive": counts.fp, "false_negative": counts.fn}


# ---------------------------------------------------------------------------------------------------- ranh giới
def match_boundaries(predicted: list[int], reference: list[int], tolerance_ms: int) -> list[tuple[int, int]]:
    """Ghép một-một (chỉ số dự đoán, chỉ số gốc) trong dung sai ±tolerance_ms, ưu tiên cặp gần nhất."""
    pairs = sorted((abs(p - r), pi, ri) for pi, p in enumerate(predicted) for ri, r in enumerate(reference)
                   if abs(p - r) <= tolerance_ms)
    used_p: set[int] = set()
    used_r: set[int] = set()
    matched = []
    for _, pi, ri in pairs:
        if pi not in used_p and ri not in used_r:
            used_p.add(pi)
            used_r.add(ri)
            matched.append((pi, ri))
    return matched


# ---------------------------------------------------------------------------------------------------- dấu câu
def _is_edge_punct(ch: str) -> bool:
    return unicodedata.category(ch)[0] in ("P", "S")


def tokenize(text: str, marks: tuple[str, ...]) -> list[tuple[str, frozenset[str]]]:
    """(từ chuẩn hóa, các dấu trong `marks` đứng ngay sau từ). Từ chỉ gồm dấu thì bị bỏ."""
    tokens = []
    for raw in unicodedata.normalize("NFC", text).split():
        end = len(raw)
        while end > 0 and _is_edge_punct(raw[end - 1]):
            end -= 1
        trailing = raw[end:]
        start = 0
        while start < end and _is_edge_punct(raw[start]):
            start += 1
        word = raw[start:end].casefold()
        if word:
            tokens.append((word, frozenset(ch for ch in trailing if ch in marks)))
    return tokens


def punctuation_counts(reference: str, hypothesis: str, marks: tuple[str, ...]) -> dict[str, Counts]:
    """Gióng hàng từ (difflib) giữa chữ gốc và chữ nhận dạng; chỉ so dấu ở các từ gióng được."""
    ref = tokenize(reference, marks)
    hyp = tokenize(hypothesis, marks)
    counts = {m: Counts() for m in marks}
    matcher = difflib.SequenceMatcher(a=[w for w, _ in ref], b=[w for w, _ in hyp], autojunk=False)
    for tag, i1, i2, j1, _ in matcher.get_opcodes():
        if tag != "equal":
            continue
        for offset in range(i2 - i1):
            ref_marks = ref[i1 + offset][1]
            hyp_marks = hyp[j1 + offset][1]
            for m in marks:
                if m in ref_marks and m in hyp_marks:
                    counts[m].tp += 1
                elif m in hyp_marks:
                    counts[m].fp += 1
                elif m in ref_marks:
                    counts[m].fn += 1
    return counts


class ScoreLongformService:
    """Chấm lời nói dài (plan B-015). Chỉ đọc nhật ký và answer_key; chỉ ghi longform_score.json vào output_dir."""

    def __init__(self, config: LongformConfig, run_source: RunSource, dataset_files: DatasetFiles, log_files: RunLogFiles,
                 answer_files: AnswerKeyFiles, score_files: ScoreFiles) -> None:
        self._c = config
        self._runs = run_source
        self._datasets = dataset_files
        self._logs = log_files
        self._answers = answer_files
        self._out = score_files

    def score(self, order: Order) -> list[dict]:
        c = self._c
        answer = self._answers.read(order.answer_key_path)
        if any(answer.dataset_id.startswith(p) for p in c.forbidden_dataset_id_prefixes):
            raise OrderInvalid("dataset is a one-time test set", "dataset_id")
        dataset_id = self._datasets.dataset_id(order.dataset_dir)
        if dataset_id != answer.dataset_id:
            raise InputInvalid("answer key and dataset differ", "dataset_id")
        results = []
        for run_dir in order.run_dirs:
            info = self._runs.read(run_dir)
            if info.dataset_id != dataset_id:
                raise InputInvalid("run and dataset differ", "dataset_id")
            body = self._score_run(order, info, answer, run_dir)
            self._out.write(order.output_dir, info.run_id, body)
            results.append(body)
        return results

    # ------------------------------------------------------------------------------------------------ một lần chạy
    def _score_run(self, order: Order, info: RunInfo, answer: AnswerKey, run_dir: str) -> dict:
        c = self._c
        events = self._logs.events(run_dir, info.log_events_path)
        clips = self._segments_by_clip(events, info, answer)
        segments = [s for cs in clips for s in cs.segments]

        seconds = [(s.end_ms - s.start_ms) / MS_PER_SECOND for s in segments if s.start_ms is not None]
        words = [float(len(s.text.split())) for s in segments]
        long_seconds = sum(1 for v in seconds if v > order.long_segment_seconds)
        long_words = sum(1 for v in words if v > order.long_segment_words)
        total = len(segments)
        segment_length = {
            "seconds": distribution(seconds, c), "words": distribution(words, c),
            "over_long_seconds_ratio": long_seconds / len(seconds) if seconds else 0.0,
            "over_long_words_ratio": long_words / total if total else 0.0,
        }

        overall = Counts()
        by_gap: dict[int, Counts] = {}
        fragmented = 0
        for cs in clips:
            self._boundaries(cs, order.boundary_tolerance_ms, overall, by_gap)
            fragmented += self._fragmented(cs, order)
        gap_levels = sorted({b.gap_ms for cs in clips for b in cs.clip.boundaries})
        boundary = {"overall": prf(overall),
                    "by_gap_ms": [{"gap_ms": g, "score": prf(by_gap.setdefault(g, Counts()))} for g in gap_levels]}

        return {
            "run_id": info.run_id, "dataset_id": info.dataset_id, "label": info.label, "segments_scored": total,
            "segment_length": segment_length, "boundary": boundary, "punctuation": self._punctuation(clips),
            "finalize_ms": percentile_pair([s.finalize_ms for s in segments if s.finalize_ms is not None], c.p95_percent),
            "fragmented_ratio": fragmented / total if total else 0.0,
        }

    def _segments_by_clip(self, events: list[LogEvent], info: RunInfo, answer: AnswerKey) -> list[ClipSegments]:
        c = self._c
        by_id = {clip.clip_id: clip for clip in answer.clips}
        offsets = {o.clip_id: o for o in info.clip_offsets}
        speech_length = {e.stream_ms: e.value_ms for e in events
                         if e.event == c.event_speech_end and e.stream_ms is not None and e.value_ms}
        starts = sorted(e.stream_ms for e in events if e.event == c.event_speech_start and e.stream_ms is not None)
        # Sau một lần cắt cưỡng bức, câu kế tiếp bắt đầu tại chỗ cắt (VAD không phát speech_start mới).
        cuts = sorted(e.stream_ms for e in events
                      if e.event in (c.event_speech_end, c.event_forced_cut) and e.stream_ms is not None)
        starts = sorted(starts + cuts)
        result = {cid: ClipSegments(by_id[cid]) for cid in offsets if cid in by_id}
        seen: set[int] = set()
        for e in events:
            if e.event != c.event_final or e.segment_id is None or e.segment_id in seen:
                continue
            seen.add(e.segment_id)
            if e.stream_ms is None:
                continue
            if e.text is None:
                raise InputInvalid("final_emitted has no text (log_text off)", "log_text")
            if not e.text.strip():
                continue
            clip_id = self._clip_of(e.stream_ms, info.clip_offsets)
            if clip_id is None or clip_id not in result:
                continue
            offset = offsets[clip_id]
            start = self._start_of(e.stream_ms, speech_length, starts)
            result[clip_id].segments.append(Segment(
                e.segment_id, None if start is None else start - offset.start_stream_ms, e.stream_ms - offset.start_stream_ms,
                e.text.strip(), e.value_ms))
        for cs in result.values():
            cs.segments.sort(key=lambda s: s.end_ms)
        return [result[o.clip_id] for o in info.clip_offsets if o.clip_id in result]

    def _clip_of(self, stream_ms: int, offsets: tuple[ClipOffset, ...]) -> str | None:
        for o in offsets:
            if o.start_stream_ms <= stream_ms <= o.end_stream_ms + self._c.gap_assign_ms:
                return o.clip_id
        return None

    @staticmethod
    def _start_of(end_ms: int, speech_length: dict, starts: list[int]) -> int | None:
        length = speech_length.get(end_ms)
        if length is not None:
            return int(round(end_ms - length))
        earlier = [s for s in starts if s < end_ms]
        return earlier[-1] if earlier else None

    @staticmethod
    def _boundaries(cs: ClipSegments, tolerance_ms: int, overall: Counts, by_gap: dict[int, Counts]) -> None:
        predicted = [s.end_ms for s in cs.segments[:-1]]          # ranh giới giữa các câu; hết đoạn không phải ranh giới
        reference = [b.position_ms for b in cs.clip.boundaries]
        matched = match_boundaries(predicted, reference, tolerance_ms)
        matched_p = {pi for pi, _ in matched}
        matched_r = {ri for _, ri in matched}
        for _, ri in matched:
            overall.tp += 1
            by_gap.setdefault(cs.clip.boundaries[ri].gap_ms, Counts()).tp += 1
        for ri, b in enumerate(cs.clip.boundaries):
            if ri not in matched_r:
                overall.fn += 1
                by_gap.setdefault(b.gap_ms, Counts()).fn += 1
        for pi, p in enumerate(predicted):
            if pi in matched_p:
                continue
            overall.fp += 1
            if reference:       # câu thừa tính cho mức khoảng lặng của ranh giới gốc gần nhất
                nearest = min(range(len(reference)), key=lambda ri: (abs(reference[ri] - p), ri))
                by_gap.setdefault(cs.clip.boundaries[nearest].gap_ms, Counts()).fp += 1

    @staticmethod
    def _fragmented(cs: ClipSegments, order: Order) -> int:
        anchors = [b.position_ms for b in cs.clip.boundaries]
        if cs.clip.utterances:
            anchors.append(cs.clip.utterances[-1].end_ms)
        count = 0
        for s in cs.segments:
            if s.start_ms is None or s.end_ms - s.start_ms >= order.short_segment_ms:
                continue
            if not any(abs(s.end_ms - a) <= order.boundary_tolerance_ms for a in anchors):
                count += 1
        return count

    def _punctuation(self, clips: list[ClipSegments]) -> list[dict] | None:
        marks = self._c.punctuation_marks
        totals = {m: Counts() for m in marks}
        any_mark = False
        any_reference_mark = False
        for cs in clips:
            hypothesis = " ".join(s.text for s in cs.segments)
            if any(ch in marks for ch in hypothesis):
                any_mark = True
            reference = " ".join(u.reference_text for u in cs.clip.utterances)
            if any(ch in marks for ch in reference):
                any_reference_mark = True
            for m, counts in punctuation_counts(reference, hypothesis, marks).items():
                totals[m].add(counts)
        # Hợp đồng data_schema (làm rõ 21/11): null khi chữ chốt của ASR HOẶC đáp án không có dấu câu.
        if not any_mark or not any_reference_mark:
            return None
        return [{"mark": m, "score": prf(totals[m])} for m in marks]
