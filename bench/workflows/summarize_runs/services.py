# ===WCA-CHECKPOINT-START===
# workflow: summarize_runs
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-11-20#C-004
# last_updated_at: 2026-11-20T11:40:00+07:00
#
# EXPERIENCES:
#   - id: summarize_runs-EXP-001
#     content: >
#       Bootstrap ghép cặp phải dùng CÙNG mẫu đoạn cho hai cấu hình trong mỗi vòng (rng.choices trên danh sách đoạn chung của
#       từng người nói, rồi tính chỉ số của cả hai bên trên đúng mẫu đó). Với hai cấu hình giống hệt, hiệu số mỗi vòng đúng bằng 0
#       nên khoảng tin cậy là [0, 0]; lấy mẫu riêng hai bên làm khoảng rộng ra và test "giống hệt" đỏ.
#   - id: summarize_runs-EXP-002
#     content: >
#       run_score chỉ mang điểm câu của chrF++ (không có thống kê n-gram), nên chrF++ mức bộ không tính lại được từ clip_scores.
#       Báo cáo và bootstrap dùng trung bình điểm câu (ghi rõ trong dòng cảnh báo). Muốn chrF++ mức bộ cần thêm trường vào run_score.
#   - id: summarize_runs-EXP-003
#     content: >
#       Nguồn mốc độ trễ là thuộc tính của TỪNG CẤU HÌNH (label), không của cả báo cáo: một báo cáo có thể có cấu hình "engine" (bench run) và "giao diện" (bench run-ui). Trộn hai nguồn trong cùng một label là lỗi 400 vì trung vị/p95 gộp lẫn hai đại lượng khác nghĩa; giữa các label thì được phép nhưng báo cáo ghi rõ không so sánh độ trễ.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test của summarize_runs xanh, và cả bộ test bench xanh (cập nhật 20/11/2026, thay số 506/55 của 23/10).
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests\summarize_runs -q; rồi bench\.venv\Scripts\python -m pytest bench\tests -q (Python 3.11.9, Windows, mỗi lệnh một lần chạy).
#     result: >
#       tests/summarize_runs: 67 passed. Cả bộ bench: 861 passed, 11 skipped, 107,71 s.
#     recorded_at: 2026-11-20T11:40:00+07:00
#   - claim: >
#       bench summarize chạy từ Main trên ba thư mục synthetic_run_* (DỮ LIỆU TEST do mã dựng, không phải số đo; một nền, hai cấu hình) với
#       COMET thật, cho findings_report đúng khuôn và báo cáo đủ dòng cảnh báo.
#     how: >
#       Dựng dữ liệu test bằng tests/summarize_runs/su_support.py trong thư mục tạm, rồi
#       bench\.venv\Scripts\python bench\main.py summarize --input <order.json> (bootstrap_rounds 1000).
#     result: >
#       Mã thoát 0; comparison_count 2; hai suggestions (asr -> config-better, bước 3; mt -> config-base, bước 3); báo cáo 61 dòng, mở đầu
#       bằng khối cảnh báo (2 người nói, giả lập 2 nhân của cấu hình nền, nguồn mốc "engine"); khoảng 74 giây.
#     recorded_at: 2026-10-23T18:50:00+07:00
#
# NOTES:
#   - content: >
#       Y1-Y5 của plan B-003 làm đúng như plan. Chỗ plan để mở, đã chọn: (a) Y1 đã được score_run bảo đảm (run_manifest.dataset_id
#       khác bộ dữ liệu -> 422 truyền nguyên); summarize chỉ thêm kiểm hướng dịch giống nhau giữa các lần chạy so sánh (400).
#       (b) Nhóm nền: mọi baseline_run_dirs cùng một label (khác thì 400); một label vừa ở baseline_run_dirs vừa ở run_dirs thì các lần
#       chạy ở run_dirs nhập vào nhóm nền; mỗi thư mục chỉ được nêu một lần (400). (c) Gộp lặp lại (Y2): mỗi chỉ số mỗi lần chạy
#       rồi lấy trung vị các lần; đếm (ký hiệu hỏng, chunk mất) lấy lớn nhất các lần; RAM đỉnh lấy trung vị. Trong bootstrap, mỗi
#       đoạn là trung bình các lần lặp (lỗi là số thực). (d) Bước 3 cho khâu `tuning`: plan nêu chỉ số chính finalize_ms nhưng độ trễ
#       không có dữ liệu theo đoạn để bootstrap, nên chốt chặn bước 3 của tuning dùng WER (khoảng tin cậy WER không chứa 0 thì chọn
#       bên WER tốt hơn); độ trễ chính của tuning ở bước 4 là translation_ms p95 như plan. (e) Hai cấu hình giống hệt theo
#       session_start.detail (khâu 'none') không có đề xuất nhưng vẫn tính vào comparison_count. (f) Bước 5 hòa bộ nhớ thì giữ nền.
#       (g) Số đoạn rơi ngoài mọi đoạn (unassigned_segments) KHÔNG có trong run_score nên không vào báo cáo (score_run chỉ cảnh
#       báo stderr). (h) Đọc trực tiếp từ thư mục lần chạy hai thứ run_score không mang: run_manifest.json (dataset_id,
#       cpu_core_limit, log_events_path) và `detail` của session_start trong nhật ký; không đọc chữ.
#     written_at: 2026-10-23
#   - content: >
#       Y1-Y5 mở rộng theo plan B-004 Q12, làm đúng như plan. Chỗ plan để mở, đã chọn: (a) Bảng độ trễ thêm cột "Nguồn mốc" ở CUỐI (giữ nguyên thứ tự sáu cột cũ); tiêu đề "## Độ trễ (mốc engine|giao diện)" hoặc "(nguồn mốc theo từng cấu hình)" khi lẫn. (b) Mục mới "## Chốt câu: giải mã và chờ VAD": giải mã (trung vị / p95), chờ VAD dứt câu ≈ trung vị chốt câu − trung vị giải mã, ghi rõ là xấp xỉ. (c) unassigned_segments của cấu hình = giá trị lớn nhất các lần lặp (như chunks_dropped), vào khối cảnh báo khi > 0; dòng cũ "chỉ cảnh báo ở stderr" được thay. (d) RunMetaFiles đọc ui_client_id/ui_browser từ run_manifest.json và thiếu khóa là 422 (manifest trước 1.2.0). (e) latency_source trong configs.toml tách thành latency_source_engine / latency_source_ui.
#     written_at: 2026-10-27
#   - content: >
#       ĐÃ BỊ THAY THẾ (đánh dấu 20/11/2026; note cũ giữ nguyên làm lịch sử). Note Y1-Y5 của B-003 mục (g) ("unassigned_segments KHÔNG có
#       trong run_score nên không vào báo cáo; score_run chỉ cảnh báo stderr") bị thay bởi note B-004 Q12 mục (c) ngay trên: unassigned_segments
#       của cấu hình là giá trị lớn nhất các lần lặp và vào khối cảnh báo khi > 0.
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

from dataclasses import dataclass

from .adapters import Clock, ReportFiles, RunMetaFiles, ScoreCaller
from .entities import (
    HIGHER_IS_BETTER,
    QUALITY_METRICS,
    STAGE_NONE,
    Decision,
    GroupSummary,
    Interval,
    OrderInvalid,
    RunMeta,
    RunRecord,
    SummarizeConfig,
    SummaryOrder,
    comparison_stage,
    decide,
    exceeded_thresholds,
    fmt,
    paired_bootstrap,
    summarize_group,
)

PERCENT = 100.0
METRIC_TITLES = {"wer": "Tỷ lệ lỗi từ", "cer": "Tỷ lệ lỗi ký tự", "chrf": "chrF++", "comet": "COMET", "terms": "Thuật ngữ đúng"}
PERCENT_METRICS = ("wer", "cer", "terms")


@dataclass(frozen=True)
class Comparison:
    label: str
    stage: str
    common_clips: int
    intervals: dict[str, Interval]
    decision: Decision | None


@dataclass(frozen=True)
class Findings:
    report_path: str
    comparison_count: int
    decisions: tuple[Decision, ...]


class SummarizeRunsService:
    """Y1-Y5 (plan B-003). Ghi đúng một tệp báo cáo vào output_dir."""

    def __init__(self, config: SummarizeConfig, scorer: ScoreCaller, metas: RunMetaFiles, reports: ReportFiles,
                 clock: Clock) -> None:
        self._c = config
        self._scorer = scorer
        self._metas = metas
        self._reports = reports
        self._clock = clock

    # ------------------------------------------------------------------ điểm vào
    def summarize(self, order: SummaryOrder) -> Findings:
        c = self._c
        self._check_order(order)
        scored: dict[str, tuple[list[RunRecord], list[RunMeta]]] = {}
        baseline_label = None
        for is_baseline, directory in [(True, d) for d in order.baseline_run_dirs] + [(False, d) for d in order.run_dirs]:
            record = self._scorer.score(directory, order.dataset_dir)
            meta = self._metas.read(directory)
            if is_baseline:
                if baseline_label not in (None, record.label):
                    raise OrderInvalid("baseline runs must share one label", record.label)
                baseline_label = record.label
            records, metas = scored.setdefault(record.label, ([], []))
            records.append(record)
            metas.append(meta)
        groups = {label: summarize_group(label, records, metas) for label, (records, metas) in scored.items()}
        for label, (records, _) in scored.items():
            if len({(r.source_lang, r.target_lang) for r in records}) > 1:
                raise OrderInvalid("runs of one label have different directions", label)
        comparisons = self._compare(groups, baseline_label, order.bootstrap_rounds)
        stamp = self._clock.utc_stamp(c.timestamp_format)
        text = self._render(groups, comparisons, baseline_label, scored, order)
        path = self._reports.write(order.output_dir, f"{c.report_prefix}{stamp}{c.report_suffix}", text)
        return Findings(path, len(comparisons), tuple(x.decision for x in comparisons if x.decision is not None))

    # ------------------------------------------------------------------ kiểm lệnh
    def _check_order(self, order: SummaryOrder) -> None:
        if order.bootstrap_rounds < self._c.min_bootstrap_rounds:
            raise OrderInvalid(f"bootstrap_rounds must be >= {self._c.min_bootstrap_rounds}", "bootstrap_rounds")
        everything = list(order.baseline_run_dirs) + list(order.run_dirs)
        if not order.run_dirs and not order.baseline_run_dirs:
            raise OrderInvalid("no run directories given", "run_dirs")
        if len({d.rstrip("/\\") for d in everything}) != len(everything):
            raise OrderInvalid("a run directory is listed twice", "run_dirs")

    # ------------------------------------------------------------------ Y3, Y4
    def _compare(self, groups: dict[str, GroupSummary], baseline_label: str | None, rounds: int) -> list[Comparison]:
        if baseline_label is None:
            return []
        c = self._c
        baseline = groups[baseline_label]
        out = []
        for label, group in groups.items():
            if label == baseline_label:
                continue
            if (group.source_lang, group.target_lang) != (baseline.source_lang, baseline.target_lang):
                raise OrderInvalid("runs with different directions cannot be compared", label)
            intervals = paired_bootstrap(group.clips, baseline.clips, rounds, c.bootstrap_seed, c.ci_lower_percent,
                                         c.ci_upper_percent)
            stage = comparison_stage(group, baseline, c)
            decision = None if stage == STAGE_NONE else decide(stage, group, baseline, intervals, c)
            out.append(Comparison(label, stage, len(set(group.clips) & set(baseline.clips)), intervals, decision))
        return out

    # ------------------------------------------------------------------ Y5: báo cáo
    def _render(self, groups: dict[str, GroupSummary], comparisons: list[Comparison], baseline_label: str | None,
                scored: dict[str, tuple[list[RunRecord], list[RunMeta]]], order: SummaryOrder) -> str:
        lines = ["# Báo cáo so sánh cấu hình", ""]
        lines += self._warnings(groups, scored)
        lines += ["", "## Chất lượng (Bảng 9.1)", "",
                  "| Cấu hình | Số lần chạy | Tỷ lệ lỗi từ | Tỷ lệ lỗi ký tự | chrF++ (TB điểm câu) | COMET | Thuật ngữ đúng |",
                  "|---|---|---|---|---|---|---|"]
        for label, g in groups.items():
            q = g.quality
            lines.append(f"| {self._name(label, baseline_label)} | {len(g.run_ids)} | {self._pct(q['wer'])} | {self._pct(q['cer'])} | "
                         f"{fmt(q['chrf'], 1)} | {fmt(q['comet'], 3)} | {self._pct(q['terms'])} |")
        lines += ["", "Mỗi ô là trung vị của các lần chạy lặp (tổng lỗi chia tổng từ của cả bộ trong từng lần).", ""]
        lines += ["## Độ trễ (" + self._latency_heading(groups) + ")", "",
                  "| Cấu hình | Chữ đầu tiên (trung vị / p95, ms) | Chốt câu gốc | Tới bản dịch | Dịch một câu | Tốc độ nhận dạng (RTF) | Nguồn mốc |",
                  "|---|---|---|---|---|---|---|"]
        for label, g in groups.items():
            lines.append(f"| {self._name(label, baseline_label)} | {self._lat(g.first_text)} | {self._lat(g.finalize)} | "
                         f"{self._lat(g.translation)} | {self._lat(g.translate_only)} | {fmt(g.asr_rtf_median, 3)} | "
                         f"{self._source(g)} |")
        lines += ["", "p95 theo thứ hạng gần nhất trong từng lần chạy, rồi trung vị các lần. \"không có mẫu\" nghĩa là không đo được "
                      "đại lượng đó trong nhật ký. Dịch một câu và RTF luôn theo mốc trong engine.", ""]
        lines += ["## Chốt câu: giải mã và chờ VAD", "",
                  "| Cấu hình | Giải mã (trung vị / p95, ms) | Chờ VAD dứt câu ≈ (ms) |", "|---|---|---|"]
        for label, g in groups.items():
            lines.append(f"| {self._name(label, baseline_label)} | {self._lat(g.finalize_decode)} | {self._vad_wait(g)} |")
        lines += ["", "Chờ VAD ≈ trung vị chốt câu gốc trừ trung vị giải mã: **xấp xỉ** (hiệu của hai trung vị, không phải trung vị của "
                      "hiệu; mốc chốt câu có thể theo giao diện còn giải mã luôn theo engine).", ""]
        lines += ["## Tài nguyên và độ dễ đọc", "",
                  "| Cấu hình | CPU p95 (%) | Bộ nhớ đỉnh (MB) | Độ nhấp nháy | Số lần sửa mỗi câu | Ký hiệu giữ chỗ hỏng | Chunk mất | Tốc độ đọc vượt |",
                  "|---|---|---|---|---|---|---|---|"]
        for label, g in groups.items():
            lines.append(f"| {self._name(label, baseline_label)} | {fmt(g.cpu_p95_percent, 1)} | {fmt(g.rss_peak_mb, 1)} | "
                         f"{fmt(g.flicker_ratio, 3)} | {fmt(g.mean_revisions_per_segment, 2)} | {g.placeholders_broken} | "
                         f"{g.chunks_dropped} | {self._pct(g.reading_speed_over_limit_ratio)} |")
        lines += ["", "Tốc độ đọc vượt chỉ để mô tả, không dùng để kết luận. Ký hiệu hỏng và chunk mất là giá trị lớn nhất của các lần.", ""]
        if comparisons:
            lines += self._comparison_section(comparisons, baseline_label)
        lines += self._threshold_section(groups)
        lines += self._suggestion_section(comparisons)
        return "\n".join(lines) + "\n"

    def _warnings(self, groups: dict[str, GroupSummary], scored: dict[str, tuple[list[RunRecord], list[RunMeta]]]) -> list[str]:
        c = self._c
        speakers = sorted({clip.speaker_id for records, _ in scored.values() for r in records for clip in r.clips
                           if clip.speaker_id not in c.ignored_speaker_ids})
        if not speakers:
            speaker_text = c.unknown_speaker_text
        else:
            speaker_text = f"một người nói ({speakers[0]})" if len(speakers) == 1 else f"{len(speakers)} người nói"
        dataset_ids = sorted({m.dataset_id for _, metas in scored.values() for m in metas})
        out = ["> **Cảnh báo (đọc trước khi dùng số liệu):**",
               f"> - Số người nói trong bộ dữ liệu: {speaker_text}."
               + (" Kết luận chỉ chắc cho giọng này; chưa tổng quát hóa cho người khác." if len(speakers) == 1 else "")]
        engine_labels = [label for label, g in groups.items() if not g.from_ui]
        if engine_labels:
            out.append(f"> - Mốc độ trễ lấy từ **{c.latency_source_engine}** (chặng 1, chưa có mốc giao diện): đây là độ trễ trong engine, "
                       f"chưa tính tới lúc chữ được vẽ lên màn hình."
                       + ("" if len(engine_labels) == len(groups) else " Áp dụng cho: " + ", ".join(f"`{x}`" for x in engine_labels) + "."))
        for label, g in groups.items():
            if g.from_ui:
                out.append(f"> - Cấu hình `{label}`: mốc độ trễ lấy từ **{c.latency_source_ui}** (ui_rendered của một giao diện chỉ phụ "
                           f"đề mở bằng trình duyệt tự động: {g.ui_browser or 'không rõ'}), đồng hồ giao diện đã hiệu chỉnh độ lệch; "
                           f"tính tới lúc khung hình chứa chữ đã hiện. Chạy kiểm chức năng trên máy không yên thì không phải số đo chính thức.")
        if engine_labels and len(engine_labels) != len(groups):
            out.append("> - Các cấu hình dùng nguồn mốc độ trễ khác nhau (engine và giao diện): không so sánh độ trễ giữa chúng.")
        for label, g in groups.items():
            if g.unassigned_segments > 0:
                out.append(f"> - Cấu hình `{label}`: **{g.unassigned_segments} câu chốt không quy được về đoạn nào** (mốc dứt câu nằm "
                           f"ngoài mọi đoạn); các câu này bị bỏ khỏi chất lượng từng đoạn (giá trị lớn nhất của các lần chạy).")
        for label, g in groups.items():
            if g.cpu_core_limit is None:
                out.append(f"> - Cấu hình `{label}`: đo nguyên máy; CPU là phần trăm của cả máy đo.")
            else:
                out.append(f"> - Cấu hình `{label}`: **giả lập {g.cpu_core_limit} nhân** (giới hạn cpu_affinity, không phải máy thật); "
                           f"CPU là phần trăm của máy giả lập {g.cpu_core_limit} nhân.")
        if any(d in c.simulated_dataset_ids for d in dataset_ids):
            out.append("> - Bộ thử khó: ngọng/cà lăm là **mô phỏng** (người nói cố ý), không phải rối loạn thật.")
        out += [f"> - Bộ dữ liệu: {', '.join(dataset_ids)}.",
                "> - chrF++ và COMET tính trên bản dịch của chuỗi xử lý (nhận dạng rồi dịch); điểm dịch trên chữ đúng (cô lập lỗi nhận "
                "dạng) là việc của S-002. chrF++ ở đây là trung bình điểm câu, không phải điểm mức bộ.",
                "> - Công cụ chỉ đề xuất theo bước 3-5 của quy tắc 7.1; bước 1-2 (giấy phép, ngưỡng) do người quyết định.",
                "> - Câu chốt nằm ngoài mọi đoạn bị bỏ qua khi chấm chất lượng; số câu ấy của từng cấu hình có ở cảnh báo riêng khi khác 0."]
        return out

    def _comparison_section(self, comparisons: list[Comparison], baseline_label: str | None) -> list[str]:
        lines = ["## So với cấu hình nền", "",
                 f"Cấu hình nền: `{baseline_label}`. Hiệu số = cấu hình trừ nền; khoảng tin cậy 95% từ bootstrap ghép cặp trên các "
                 "đoạn chung, giữ số đoạn của từng người nói. **Khác thật** khi khoảng không chứa 0.", ""]
        for comp in comparisons:
            lines += [f"### `{comp.label}` (khâu khác biệt: {self._stage_text(comp.stage)}; {comp.common_clips} đoạn chung)", "",
                      "| Chỉ số | Hiệu số | Khoảng tin cậy 95% | Khác thật? |", "|---|---|---|---|"]
            for metric in QUALITY_METRICS:
                iv = comp.intervals[metric]
                scale = PERCENT if metric in PERCENT_METRICS else 1.0
                unit = " điểm %" if metric in PERCENT_METRICS else ""
                digits = 2 if metric in PERCENT_METRICS or metric == "comet" else 2
                if iv.low is None:
                    lines.append(f"| {METRIC_TITLES[metric]} | {fmt(None)} | không đủ mẫu | — |")
                    continue
                better = "" if not iv.excludes_zero else (" (tốt hơn)" if (iv.difference > 0) == HIGHER_IS_BETTER[metric] else " (kém hơn)")
                lines.append(f"| {METRIC_TITLES[metric]} | {fmt(iv.difference * scale, digits)}{unit} | "
                             f"[{fmt(iv.low * scale, digits)}; {fmt(iv.high * scale, digits)}] | "
                             f"{'có' + better if iv.excludes_zero else 'không'} |")
            lines.append("")
        return lines

    def _threshold_section(self, groups: dict[str, GroupSummary]) -> list[str]:
        lines = ["## Ngưỡng Bảng 7.2 bị vượt (để người quyết định, bước 2)", ""]
        for label, g in groups.items():
            exceeded = exceeded_thresholds(g, self._c)
            lines.append(f"- `{label}`: " + ("không vượt ngưỡng nào đo được." if not exceeded else ""))
            lines += [f"  - {item}" for item in exceeded]
        lines += ["", "Ngưỡng của máy mục tiêu; số đo trên máy giả lập hoặc máy mạnh không đại diện (xem cảnh báo).", ""]
        return lines

    def _suggestion_section(self, comparisons: list[Comparison]) -> list[str]:
        lines = ["## Đề xuất (bước 3-5 của quy tắc 7.1)", ""]
        suggestions = [x for x in comparisons if x.decision is not None]
        if not comparisons:
            return lines + ["Không có cấu hình nền, nên không so sánh và không đề xuất.", ""]
        for comp in comparisons:
            if comp.decision is None:
                lines.append(f"- `{comp.label}`: giống cấu hình nền theo `session_start.detail` (không xác định được khâu khác biệt), không đề xuất.")
            else:
                d = comp.decision
                lines.append(f"- Khâu **{d.stage}**: chọn `{d.chosen}` (bước {d.rule_step}). {d.evidence}")
        if not suggestions:
            lines.append("")
        return lines + [""]

    def _source(self, g: GroupSummary) -> str:
        return self._c.latency_source_ui if g.from_ui else self._c.latency_source_engine

    def _latency_heading(self, groups: dict[str, GroupSummary]) -> str:
        sources = {g.from_ui for g in groups.values()}
        if sources == {True}:
            return "mốc " + self._c.latency_source_ui
        if sources == {False}:
            return "mốc " + self._c.latency_source_engine
        return "nguồn mốc theo từng cấu hình"

    @staticmethod
    def _vad_wait(g: GroupSummary) -> str:
        if g.finalize.sample_count == 0 or g.finalize_decode.sample_count == 0:
            return "không có mẫu"
        return fmt(g.finalize.median - g.finalize_decode.median, 0)

    @staticmethod
    def _name(label: str, baseline_label: str | None) -> str:
        return f"{label} (nền)" if label == baseline_label else label

    @staticmethod
    def _pct(value: float | None) -> str:
        return "—" if value is None else fmt(value * PERCENT, 1) + " %"

    @staticmethod
    def _lat(p) -> str:
        return "không có mẫu" if p.sample_count == 0 else f"{fmt(p.median, 0)} / {fmt(p.p95, 0)} (n={p.sample_count})"

    @staticmethod
    def _stage_text(stage: str) -> str:
        return {"asr": "nhận dạng", "mt": "dịch", "tuning": "tinh chỉnh (luồng, chữ tạm)", STAGE_NONE: "không xác định"}[stage]
