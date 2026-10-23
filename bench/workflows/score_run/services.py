# ===WCA-CHECKPOINT-START===
# workflow: score_run
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-10-23#003
# last_updated_at: 2026-10-23T19:00:00+07:00
#
# EXPERIENCES:
#   - id: score_run-EXP-001
#     content: >
#       COMET (unbabel-comet 2.2.7) cần numpy 1.26.4, transformers 4.57.6 và setuptools < 81 (torchmetrics 0.10.3 và chính comet
#       import pkg_resources); xung đột với ghim của bench\.venv nên chạy trong venv riêng bench\comet\.venv qua tiến trình con
#       (comet/score_comet.py, tệp JSON vào/ra). Bộ tách từ được gọi theo tên "xlm-roberta-large": tải vào thư mục thật
#       <comet_dir>\xlm-roberta-large (không dùng bộ nhớ đệm HF, vì liên kết tượng trưng làm tokenizer nhanh nạp thiếu tệp) và
#       đặt thư mục làm việc của tiến trình con là <comet_dir> để tên đó trỏ vào thư mục cục bộ; chạy offline.
#   - id: score_run-EXP-002
#     content: >
#       run_score chỉ có điểm câu (chrf_plus_plus) chứ không có thống kê n-gram, nên chrF++ mức bộ (corpus) không tính lại được
#       từ clip_scores; summarize_runs dùng trung bình điểm câu cho chrF++ (ghi rõ trong báo cáo).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test của score_run (không cần mô hình) xanh, ổn định qua ba lần chạy liên tiếp cùng cả bộ test bench (gồm B-001, B-002).
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests -q (ba lần liên tiếp).
#     result: >
#       506 passed, 8 skipped (1 e2e, 6 models, 1 comet) cả ba lần, 23/10/2026; riêng tests/score_run: 93 passed, 1 skipped.
#     recorded_at: 2026-10-23T18:55:00+07:00
#   - claim: >
#       COMET thật (wmt22-comet-da, commit 2760a223ac957f30acfb18c8aa649b01cf1d75f2; bộ tách từ xlm-roberta-large commit
#       c23d21b0620b635a76227c604d44e43a9f0ee389) chạy được trên CPU qua tiến trình con của bench\comet\.venv, điểm trong [0, 1]
#       và câu giống tham chiếu cao hơn câu sai nghĩa. Ba câu do agent viết (không lấy từ D-1).
#     how: >
#       set LT_COMET_DIR=E:\LiveTranslate_models\comet rồi bench\.venv\Scripts\python -m pytest
#       bench\tests\score_run\test_sr_adapters.py -m comet -q -s (Windows 11, CPU, unbabel-comet 2.2.7, torch 2.14.1+cpu).
#     result: >
#       1 passed trong 27 s. Điểm: 0,9153 (dịch đúng nghĩa, khác chữ so với tham chiếu), 0,4098 (câu sai nghĩa), 0,9708 (vi, gần như
#       trùng tham chiếu).
#     recorded_at: 2026-10-23T18:56:00+07:00
#   - claim: >
#       Mười sáu phép cắn mã (chín của plan và bảy thêm) đều bị test bắt.
#     how: >
#       Sửa tạm một dòng, chạy test của workflow liên quan với -x, khôi phục từ bản sao (script ngoài kho).
#     result: >
#       (1) WER trung bình theo câu, (2) p95 nội suy, (3) bootstrap không ghép cặp, (4) bỏ thống nhất dấu thanh, (5) bỏ "một người nói",
#       (6) translation_ms thiếu final.value_ms, (7) cpu_percent chia số CPU logic, (8) bỏ kiểm từ vựng build_pack, (9) bỏ khoảng lặng sau
#       đoạn cuối, (10) cửa sổ gán bỏ khoảng lặng sau, (11) bootstrap không phân tầng người nói, (12) bước 4 của khâu dịch dùng finalize,
#       (14) bỏ tie_ms, (15) chrF++ khi chỉ phụ đề, (16) gán câu bằng stream_ms bắt đầu: đều đỏ. (13) lần cập nhật đầu của chữ tạm lúc đầu
#       sống sót, đã thêm test (chữ tạm chỉ có count 2) rồi đỏ.
#     recorded_at: 2026-10-23T18:45:00+07:00
#
# NOTES:
#   - content: >
#       S1-S6, M1-M6 của plan B-003 làm đúng như plan. Chỗ plan để mở, đã chọn: (a) mỗi segment_id gán vào đoạn theo stream_ms
#       của câu chốt, nếu chưa có câu chốt thì theo stream_ms (bắt đầu) nhỏ nhất của chữ tạm; subtitles_generated đếm theo cách
#       gán này. (b) Câu rơi ngoài mọi cửa sổ đoạn bị bỏ khỏi clip_scores và cảnh báo một dòng ra stderr (run_score không có trường
#       để mang con số này sang báo cáo; cần trường mới nếu muốn có trong báo cáo, xem "Cần từ Orchestrator"). (c) Đoạn có
#       reference_text null (bộ im lặng): ref_words = ref_chars = 0 và không có lỗi nhận dạng (không tính vào WER); subtitles_generated
#       vẫn đếm. (d) chrf_plus_plus/comet chỉ tính khi đoạn có reference_translation, translation_target_lang bằng target_lang
#       của lần chạy và source_lang khác target_lang; còn lại null (chế độ chỉ phụ đề không có bản dịch để chấm). (e) Độ trễ,
#       nhấp nháy, tốc độ đọc tính trên mọi câu của nhật ký (kể cả câu rơi ngoài đoạn); tốc độ đọc dùng ngôn ngữ nguồn của lần chạy
#       và độ dài chữ câu chốt; bắt đầu câu lấy từ chữ tạm đầu tiên, nếu không có thì speech_start. (f) log_text tắt = chữ tạm hoặc
#       chữ chốt có text null. (g) ui_rendered trong nhật ký -> ValueError (chặng 1 chưa hỗ trợ). (h) COMET thiếu thư mục mô hình ->
#       404 ERR_NOT_FOUND (comet_model_dir), chỉ khi có ít nhất một đoạn cần chấm.
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import re
import unicodedata

from .adapters import ChrfScorer, CometScorer, DatasetFiles, ErrorCounter, Notifier, RunLogFiles, RunSource
from .entities import (
    ClipScore,
    DatasetClip,
    DatasetInfo,
    RunInfo,
    RunInvalid,
    RunScore,
    ScoreRunConfig,
    SegmentRecord,
    assign_to_clip,
    group_segments,
    has_visible_text,
    normalize_text,
    percentile_pair,
    revisions_of,
    segment_stream_ms,
)

MS_PER_SECOND = 1000


class ScoreRunService:
    """S1-S6, M1-M6 (plan B-003). Chỉ đọc; không ghi gì ra đĩa."""

    def __init__(self, config: ScoreRunConfig, run_source: RunSource, dataset_files: DatasetFiles, log_files: RunLogFiles,
                 errors: ErrorCounter, chrf: ChrfScorer, comet: CometScorer, notifier: Notifier) -> None:
        self._c = config
        self._runs = run_source
        self._datasets = dataset_files
        self._logs = log_files
        self._errors = errors
        self._chrf = chrf
        self._comet = comet
        self._notify = notifier

    # ------------------------------------------------------------------ điểm vào
    def score(self, run_dir: str, dataset_dir: str) -> RunScore:
        c = self._c
        run = self._runs.read(run_dir)
        dataset = self._datasets.read(dataset_dir)
        self._check_consistency(run, dataset)
        events = self._logs.events(run_dir, run.log_events_path)
        samples = self._logs.samples(run_dir, run.resource_samples_path)
        if any(e.event == c.events.ui_rendered for e in events):
            raise ValueError("ui_rendered events are not supported yet (B-004 defines UI-based latency)")
        if any(e.event in (c.events.partial, c.events.final) and e.text is None for e in events):
            raise RunInvalid("run has no text (log_text was off)", "text")
        segments = group_segments(events, c.events, c.message_kind_translation)
        by_clip, unassigned = self._assign(run, segments)
        if unassigned:
            self._notify.note(f"warning: {run.run_id}: {unassigned} segment(s) with text fall outside every clip window "
                              f"and are ignored in clip_scores")
        clip_scores = self._score_clips(run, dataset, by_clip)
        flicker_ratio, mean_revisions = self._flicker(segments)
        return RunScore(
            run_id=run.run_id, label=run.label, source_lang=run.source_lang, target_lang=run.target_lang,
            clip_scores=tuple(clip_scores), latency=self._latency(events, segments), resources=self._resources(samples),
            flicker_ratio=flicker_ratio, mean_revisions_per_segment=mean_revisions,
            placeholders_broken=sum((e.count if e.count is not None else 1) for e in events
                                    if e.event == c.events.placeholder_broken),
            chunks_dropped=run.chunks_dropped, reading_speed_over_limit_ratio=self._reading_speed(run, segments),
        )

    # ------------------------------------------------------------------ M6
    def _check_consistency(self, run: RunInfo, dataset: DatasetInfo) -> None:
        if run.dataset_id != dataset.dataset_id:
            raise RunInvalid("run was made on another dataset", "dataset_id")
        for offset in run.clip_offsets:
            if offset.clip_id not in dataset.clips:
                raise RunInvalid("run names a clip that is not in the dataset", offset.clip_id[:self._c.details_max_chars])

    # ------------------------------------------------------------------ S1
    def _assign(self, run: RunInfo, segments: dict[int, SegmentRecord]) -> tuple[dict[int, list[SegmentRecord]], int]:
        by_clip: dict[int, list[SegmentRecord]] = {}
        unassigned = 0
        for segment_id in sorted(segments):
            record = segments[segment_id]
            position = segment_stream_ms(record)
            index = None if position is None else assign_to_clip(position, run.clip_offsets, self._c.gap_assign_ms)
            if index is None:
                unassigned += 1 if has_visible_text(record) else 0
            else:
                by_clip.setdefault(index, []).append(record)
        return by_clip, unassigned

    # ------------------------------------------------------------------ S3-S6
    def _score_clips(self, run: RunInfo, dataset: DatasetInfo, by_clip: dict[int, list[SegmentRecord]]) -> list[ClipScore]:
        rows = []
        comet_items: list[dict] = []
        comet_rows: list[int] = []
        for index, offset in enumerate(run.clip_offsets):
            clip = dataset.clips[offset.clip_id]
            records = by_clip.get(index, [])
            source_text = " ".join(r.final.text for r in records if r.final is not None and r.final.text)
            translation = " ".join(r.translate_done.text for r in records if r.translate_done is not None and r.translate_done.text)
            ref_words, errors, ref_chars, char_errors = self._recognition_errors(clip, source_text)
            chrf = None
            if self._has_translation_reference(run, clip):
                chrf = self._chrf.sentence(translation, clip.reference_translation)
                comet_items.append({"src": clip.reference_text if clip.reference_text is not None else source_text,
                                    "mt": translation, "ref": clip.reference_translation})
                comet_rows.append(index)
            terms_correct = self._terms_correct(clip, translation)
            rows.append({
                "clip_id": clip.clip_id, "speaker_id": clip.speaker_id, "ref_words": ref_words, "asr_errors": errors,
                "ref_chars": ref_chars, "asr_char_errors": char_errors, "chrf_plus_plus": chrf, "comet": None,
                "terms_total": len(clip.terms), "terms_correct": terms_correct,
                "subtitles_generated": sum(1 for r in records if has_visible_text(r)),
            })
        if comet_items:
            for row_index, score in zip(comet_rows, self._comet.scores(comet_items)):
                rows[row_index]["comet"] = score
        return [ClipScore(**row) for row in rows]

    def _recognition_errors(self, clip: DatasetClip, source_text: str) -> tuple[int, int, int, int]:
        if clip.reference_text is None:
            return 0, 0, 0, 0
        reference = normalize_text(clip.reference_text, clip.language, self._c)
        hypothesis = normalize_text(source_text, clip.language, self._c)
        ref_tokens, hyp_tokens = reference.split(), hypothesis.split()
        ref_chars, hyp_chars = "".join(ref_tokens), "".join(hyp_tokens)
        return (len(ref_tokens), self._errors.word_errors(ref_tokens, hyp_tokens),
                len(ref_chars), self._errors.char_errors(ref_chars, hyp_chars))

    @staticmethod
    def _has_translation_reference(run: RunInfo, clip: DatasetClip) -> bool:
        return (clip.reference_translation is not None and run.source_lang != run.target_lang
                and clip.translation_target_lang == run.target_lang)

    @staticmethod
    def _terms_correct(clip: DatasetClip, translation: str) -> int:
        folded = unicodedata.normalize("NFC", translation).casefold()
        return sum(1 for term in clip.terms
                   if any(unicodedata.normalize("NFC", x).casefold() in folded for x in term.acceptable))

    # ------------------------------------------------------------------ M1
    def _latency(self, events: list, segments: dict[int, SegmentRecord]) -> dict:
        c = self._c
        first_text, finalize, translation, translate_only, rtf = [], [], [], [], []
        speech_end_ms = {}
        for event in events:
            if event.event == c.events.speech_end and event.stream_ms is not None and event.value_ms:
                speech_end_ms.setdefault(event.stream_ms, event.value_ms)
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
                decode = self._decode_ms(final.detail)
                length = speech_end_ms.get(final.stream_ms) if final.stream_ms is not None else None
                if decode is not None and length:
                    rtf.append(decode / length)
            if record.translate_done is not None and record.translate_done.value_ms is not None:
                translate_only.append(record.translate_done.value_ms)
        p = c.p95_percent
        return {
            "first_text_ms": percentile_pair(first_text, p), "finalize_ms": percentile_pair(finalize, p),
            "translation_ms": percentile_pair(translation, p), "translate_only_ms": percentile_pair(translate_only, p),
            "asr_rtf_median": percentile_pair(rtf, p)["median"],
        }

    def _decode_ms(self, detail: str | None) -> float | None:
        if not detail:
            return None
        prefix = self._c.decode_ms_prefix
        match = re.search(re.escape(prefix) + r"(-?\d+(?:\.\d+)?)", detail)
        return float(match.group(1)) if match else None

    # ------------------------------------------------------------------ M3
    def _resources(self, samples: list) -> dict:
        if not samples:
            return {"cpu_p95_percent": 0.0, "rss_peak_mb": 0.0, "rss_last_mb": 0.0}
        return {
            "cpu_p95_percent": percentile_pair([s.cpu_percent for s in samples], self._c.p95_percent)["p95"],
            "rss_peak_mb": max(s.rss_mb for s in samples), "rss_last_mb": samples[-1].rss_mb,
        }

    # ------------------------------------------------------------------ M4
    def _flicker(self, segments: dict[int, SegmentRecord]) -> tuple[float, float]:
        removed_total = 0
        final_words = 0
        steps_per_segment = []
        for record in segments.values():
            removed, steps = revisions_of(record)
            removed_total += removed
            if record.final is not None and record.final.text:
                final_words += len(record.final.text.split())
            if any(p.text is not None for p in record.partials):
                steps_per_segment.append(steps)
        ratio = removed_total / final_words if final_words else 0.0
        mean = sum(steps_per_segment) / len(steps_per_segment) if steps_per_segment else 0.0
        return ratio, mean

    # ------------------------------------------------------------------ M5
    def _reading_speed(self, run: RunInfo, segments: dict[int, SegmentRecord]) -> float | None:
        limit = self._c.reading_limits.get(run.source_lang)
        if limit is None:
            return None
        counted = over = 0
        for record in segments.values():
            final = record.final
            if final is None or not final.text or final.stream_ms is None:
                continue
            start = record.partials[0].stream_ms if record.partials else record.speech_start_ms
            if start is None or final.stream_ms <= start:
                continue
            counted += 1
            if len(final.text.strip()) / ((final.stream_ms - start) / MS_PER_SECOND) > limit:
                over += 1
        return over / counted if counted else None
