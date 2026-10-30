from __future__ import annotations

import random
import statistics
from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"

ORDER_KEYS = ("run_dirs", "dataset_dir", "baseline_run_dirs", "bootstrap_rounds", "output_dir")
REPORT_KEYS = ("report_path", "comparison_count", "suggestions")
SUGGESTION_KEYS = ("stage", "suggested_choice", "rule_step", "evidence")

STAGE_ASR = "asr"
STAGE_MT = "mt"
STAGE_TUNING = "tuning"
STAGE_NONE = "none"                    # nội bộ: hai cấu hình giống nhau theo session_start.detail, không có đề xuất

# Chỉ số chất lượng được bootstrap (Y3). `higher_is_better` cho biết chiều tốt hơn.
QUALITY_METRICS = ("wer", "cer", "chrf", "comet", "terms")
HIGHER_IS_BETTER = {"wer": False, "cer": False, "chrf": True, "comet": True, "terms": True}


class SummaryError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ."""

    code = ERR_VALIDATION

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(SummaryError):
    code = ERR_VALIDATION


class RunNotFound(SummaryError):
    code = ERR_NOT_FOUND


class RunInvalid(SummaryError):
    code = ERR_DATASET_INVALID


# ---------------------------------------------------------------------------------------------------- cấu hình
@dataclass(frozen=True)
class Threshold:
    minimum: float
    recommended: float


@dataclass(frozen=True)
class SummarizeConfig:
    min_bootstrap_rounds: int
    bootstrap_seed: int
    ci_lower_percent: float
    ci_upper_percent: float
    tie_ms: float
    report_prefix: str
    report_suffix: str
    timestamp_format: str
    latency_source_engine: str
    latency_source_ui: str
    run_manifest_name: str
    session_start_event: str
    ignored_speaker_ids: tuple[str, ...]
    unknown_speaker_text: str
    simulated_dataset_ids: tuple[str, ...]
    detail_pair_separator: str
    detail_value_separator: str
    asr_key: str
    mt_key: str
    tuning_keys: tuple[str, ...]
    mb_per_gb: int
    thresholds: dict[str, Threshold]
    wer_percent_by_language: dict[str, float]
    order_keys: tuple[str, ...]
    report_keys: tuple[str, ...]
    suggestion_keys: tuple[str, ...]

    @classmethod
    def from_toml(cls, raw: dict) -> "SummarizeConfig":
        thresholds = {k: Threshold(float(v["minimum"]), float(v["recommended"]))
                      for k, v in raw["thresholds"].items() if isinstance(v, dict) and "minimum" in v}
        return cls(
            min_bootstrap_rounds=raw["min_bootstrap_rounds"], bootstrap_seed=raw["bootstrap_seed"],
            ci_lower_percent=float(raw["ci_lower_percent"]), ci_upper_percent=float(raw["ci_upper_percent"]),
            tie_ms=float(raw["tie_ms"]), report_prefix=raw["report_prefix"], report_suffix=raw["report_suffix"],
            timestamp_format=raw["timestamp_format"],
            latency_source_engine=raw["latency_source_engine"], latency_source_ui=raw["latency_source_ui"],
            run_manifest_name=raw["run_manifest_name"], session_start_event=raw["session_start_event"],
            ignored_speaker_ids=tuple(raw["ignored_speaker_ids"]), unknown_speaker_text=raw["unknown_speaker_text"],
            simulated_dataset_ids=tuple(raw["simulated_dataset_ids"]),
            detail_pair_separator=raw["detail_pair_separator"], detail_value_separator=raw["detail_value_separator"],
            asr_key=raw["asr_key"], mt_key=raw["mt_key"], tuning_keys=tuple(raw["tuning_keys"]), mb_per_gb=raw["mb_per_gb"],
            thresholds=thresholds,
            wer_percent_by_language={k: float(v) for k, v in raw["thresholds"]["wer_percent_by_language"].items()},
            order_keys=tuple(raw["shapes"]["order_keys"]), report_keys=tuple(raw["shapes"]["report_keys"]),
            suggestion_keys=tuple(raw["shapes"]["suggestion_keys"]),
        )


@dataclass(frozen=True)
class SummaryOrder:
    run_dirs: tuple[str, ...]
    dataset_dir: str
    baseline_run_dirs: tuple[str, ...]
    bootstrap_rounds: int
    output_dir: str


# ---------------------------------------------------------------------------------------------------- dữ liệu một lần chạy
@dataclass(frozen=True)
class ClipStat:
    clip_id: str
    speaker_id: str
    ref_words: int
    asr_errors: int
    ref_chars: int
    asr_char_errors: int
    chrf: float | None
    comet: float | None
    terms_total: int
    terms_correct: int
    subtitles_generated: int


@dataclass(frozen=True)
class Percentiles:
    median: float
    p95: float
    sample_count: int


@dataclass(frozen=True)
class RunRecord:
    """Phần của run_score mà summarize_runs dùng (trường thừa bị bỏ qua)."""

    run_id: str
    label: str
    source_lang: str
    target_lang: str
    clips: tuple[ClipStat, ...]
    first_text: Percentiles
    finalize: Percentiles
    translation: Percentiles
    translate_only: Percentiles
    asr_rtf_median: float
    cpu_p95_percent: float
    rss_peak_mb: float
    rss_last_mb: float
    flicker_ratio: float
    mean_revisions_per_segment: float
    placeholders_broken: int
    chunks_dropped: int
    reading_speed_over_limit_ratio: float | None
    finalize_decode: Percentiles
    unassigned_segments: int


@dataclass(frozen=True)
class RunMeta:
    """Phần đọc thẳng từ thư mục lần chạy: bộ dữ liệu, giả lập nhân, `detail` của session_start và giao diện đã đo."""

    dataset_id: str
    cpu_core_limit: int | None
    session_detail: str | None
    ui_client_id: str | None
    ui_browser: str | None


# ---------------------------------------------------------------------------------------------------- chỉ số chất lượng
@dataclass(frozen=True)
class ClipMean:
    """Điểm một đoạn, trung bình qua các lần lặp của cùng cấu hình (đếm lỗi cũng là số thực)."""

    clip_id: str
    speaker_id: str
    ref_words: float
    errors: float
    ref_chars: float
    char_errors: float
    chrf: float | None
    comet: float | None
    terms_total: float
    terms_correct: float


def _mean_or_none(values: list[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    return sum(present) / len(present) if present else None


def clip_means(records: list[RunRecord]) -> dict[str, ClipMean]:
    """Gộp các lần lặp của một cấu hình theo từng đoạn (Y2): trung bình các lần có đoạn đó."""
    grouped: dict[str, list[ClipStat]] = {}
    for record in records:
        for clip in record.clips:
            grouped.setdefault(clip.clip_id, []).append(clip)
    out = {}
    for clip_id, stats in grouped.items():
        n = len(stats)
        out[clip_id] = ClipMean(
            clip_id=clip_id, speaker_id=stats[0].speaker_id, ref_words=sum(s.ref_words for s in stats) / n,
            errors=sum(s.asr_errors for s in stats) / n, ref_chars=sum(s.ref_chars for s in stats) / n,
            char_errors=sum(s.asr_char_errors for s in stats) / n, chrf=_mean_or_none([s.chrf for s in stats]),
            comet=_mean_or_none([s.comet for s in stats]), terms_total=sum(s.terms_total for s in stats) / n,
            terms_correct=sum(s.terms_correct for s in stats) / n,
        )
    return out


def quality_metrics(clips: list[ClipMean]) -> dict[str, float | None]:
    """WER/CER = tổng lỗi / tổng từ (ký tự) của CẢ BỘ, không trung bình theo câu; chrF++ và COMET là trung bình các đoạn có điểm;
    tỷ lệ thuật ngữ = tổng đúng / tổng thuật ngữ. Không có mẫu số thì None."""
    words = sum(c.ref_words for c in clips)
    chars = sum(c.ref_chars for c in clips)
    terms = sum(c.terms_total for c in clips)
    return {
        "wer": sum(c.errors for c in clips) / words if words else None,
        "cer": sum(c.char_errors for c in clips) / chars if chars else None,
        "chrf": _mean_or_none([c.chrf for c in clips]),
        "comet": _mean_or_none([c.comet for c in clips]),
        "terms": sum(c.terms_correct for c in clips) / terms if terms else None,
    }


def run_quality(record: RunRecord) -> dict[str, float | None]:
    """Chỉ số chất lượng của MỘT lần chạy (Y2: mỗi lần tính riêng rồi lấy trung vị các lần)."""
    return quality_metrics(list(clip_means([record]).values()))


def median_of(values: list[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    return float(statistics.median(present)) if present else None


# ---------------------------------------------------------------------------------------------------- tổng hợp một cấu hình
@dataclass(frozen=True)
class GroupSummary:
    label: str
    run_ids: tuple[str, ...]
    source_lang: str
    target_lang: str
    quality: dict[str, float | None]
    first_text: Percentiles
    finalize: Percentiles
    translation: Percentiles
    translate_only: Percentiles
    asr_rtf_median: float
    cpu_p95_percent: float
    rss_peak_mb: float
    flicker_ratio: float
    mean_revisions_per_segment: float
    placeholders_broken: int
    chunks_dropped: int
    reading_speed_over_limit_ratio: float | None
    cpu_core_limit: int | None
    session_detail: str | None
    clips: dict[str, ClipMean]
    finalize_decode: Percentiles
    unassigned_segments: int
    from_ui: bool                          # mốc độ trễ lấy từ ui_rendered (mọi lần chạy có ui_client_id)
    ui_browser: str | None


def _percentiles_of(records: list[RunRecord], name: str) -> Percentiles:
    """Y2: p95 trong từng lần chạy, rồi trung vị các lần; trung vị cũng là trung vị của các trung vị."""
    items = [getattr(r, name) for r in records]
    return Percentiles(
        median=float(statistics.median(i.median for i in items)), p95=float(statistics.median(i.p95 for i in items)),
        sample_count=sum(i.sample_count for i in items),
    )


def summarize_group(label: str, records: list[RunRecord], metas: list[RunMeta]) -> GroupSummary:
    sources = {meta.ui_client_id is not None for meta in metas}
    if len(sources) > 1:
        raise OrderInvalid("runs mix latency sources", label)     # Q12: trong một cấu hình, hoặc mọi lần có giao diện, hoặc không lần nào
    browsers = sorted({meta.ui_browser for meta in metas if meta.ui_browser is not None})
    qualities = [run_quality(r) for r in records]
    return GroupSummary(
        label=label, run_ids=tuple(r.run_id for r in records), source_lang=records[0].source_lang,
        target_lang=records[0].target_lang, quality={m: median_of([q[m] for q in qualities]) for m in QUALITY_METRICS},
        first_text=_percentiles_of(records, "first_text"), finalize=_percentiles_of(records, "finalize"),
        translation=_percentiles_of(records, "translation"), translate_only=_percentiles_of(records, "translate_only"),
        asr_rtf_median=float(statistics.median(r.asr_rtf_median for r in records)),
        cpu_p95_percent=float(statistics.median(r.cpu_p95_percent for r in records)),
        rss_peak_mb=float(statistics.median(r.rss_peak_mb for r in records)),
        flicker_ratio=float(statistics.median(r.flicker_ratio for r in records)),
        mean_revisions_per_segment=float(statistics.median(r.mean_revisions_per_segment for r in records)),
        placeholders_broken=max(r.placeholders_broken for r in records), chunks_dropped=max(r.chunks_dropped for r in records),
        reading_speed_over_limit_ratio=median_of([r.reading_speed_over_limit_ratio for r in records]),
        cpu_core_limit=metas[0].cpu_core_limit, session_detail=metas[0].session_detail, clips=clip_means(records),
        finalize_decode=_percentiles_of(records, "finalize_decode"),
        unassigned_segments=max(r.unassigned_segments for r in records), from_ui=sources == {True},
        ui_browser="; ".join(browsers) if browsers else None,
    )


# ---------------------------------------------------------------------------------------------------- Y3: bootstrap ghép cặp
@dataclass(frozen=True)
class Interval:
    difference: float | None       # hiệu số trên toàn bộ các đoạn chung (cấu hình - nền)
    low: float | None
    high: float | None

    @property
    def excludes_zero(self) -> bool:
        return self.low is not None and self.high is not None and (self.low > 0 or self.high < 0)


def percentile_linear(sorted_values: list[float], percent: float) -> float:
    """Phân vị theo nội suy tuyến tính giữa hai thứ hạng gần nhất (dùng cho khoảng tin cậy, không cho p95 của độ trễ)."""
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = (len(sorted_values) - 1) * percent / 100
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)


def paired_bootstrap(config: dict[str, ClipMean], baseline: dict[str, ClipMean], rounds: int, seed: int,
                     ci_lower: float, ci_upper: float) -> dict[str, Interval]:
    """Lấy mẫu lại các đoạn CHUNG, giữ số đoạn của từng người nói, cùng một mẫu cho cả hai bên (ghép cặp)."""
    common = sorted(set(config) & set(baseline))
    if not common:
        return {m: Interval(None, None, None) for m in QUALITY_METRICS}
    by_speaker: dict[str, list[str]] = {}
    for clip_id in common:
        by_speaker.setdefault(config[clip_id].speaker_id, []).append(clip_id)
    strata = [by_speaker[speaker] for speaker in sorted(by_speaker)]
    point_a = quality_metrics([config[c] for c in common])
    point_b = quality_metrics([baseline[c] for c in common])
    rng = random.Random(seed)
    differences: dict[str, list[float]] = {m: [] for m in QUALITY_METRICS}
    for _ in range(rounds):
        sample: list[str] = []
        for stratum in strata:
            sample.extend(rng.choices(stratum, k=len(stratum)))
        a = quality_metrics([config[c] for c in sample])
        b = quality_metrics([baseline[c] for c in sample])
        for metric in QUALITY_METRICS:
            if a[metric] is not None and b[metric] is not None:
                differences[metric].append(a[metric] - b[metric])
    result = {}
    for metric in QUALITY_METRICS:
        values = sorted(differences[metric])
        point = None if point_a[metric] is None or point_b[metric] is None else point_a[metric] - point_b[metric]
        if not values:
            result[metric] = Interval(point, None, None)
        else:
            result[metric] = Interval(point, percentile_linear(values, ci_lower), percentile_linear(values, ci_upper))
    return result


# ---------------------------------------------------------------------------------------------------- Y4: khâu và đề xuất
def parse_session_detail(detail: str | None, pair_sep: str, value_sep: str) -> dict[str, str]:
    pairs: dict[str, str] = {}
    for part in (detail or "").split(pair_sep):
        key, sep, value = part.partition(value_sep)
        if sep and key.strip():
            pairs[key.strip()] = value.strip()
    return pairs


def comparison_stage(config: GroupSummary, baseline: GroupSummary, settings: SummarizeConfig) -> str:
    a = parse_session_detail(config.session_detail, settings.detail_pair_separator, settings.detail_value_separator)
    b = parse_session_detail(baseline.session_detail, settings.detail_pair_separator, settings.detail_value_separator)
    if a.get(settings.asr_key) != b.get(settings.asr_key):
        return STAGE_ASR
    if a.get(settings.mt_key) != b.get(settings.mt_key):
        return STAGE_MT
    if any(a.get(k) != b.get(k) for k in settings.tuning_keys):
        return STAGE_TUNING
    return STAGE_NONE


@dataclass(frozen=True)
class Decision:
    stage: str
    chosen: str
    rule_step: int
    evidence: str


def fmt(value: float | None, digits: int = 1) -> str:
    """Số theo kiểu Việt Nam (dấu phẩy thập phân); None -> '—'."""
    return "—" if value is None else f"{value:.{digits}f}".replace(".", ",")


def decide(stage: str, config: GroupSummary, baseline: GroupSummary, intervals: dict[str, Interval],
           settings: SummarizeConfig) -> Decision:
    """Bước 3-5 của quy tắc 7.1. Bước 1-2 (giấy phép, ngưỡng) không bao giờ do công cụ phân định."""
    primary = "comet" if stage == STAGE_MT else "wer"        # nhận dạng và tinh chỉnh: WER (tinh chỉnh dùng làm chốt chặn chất lượng)
    interval = intervals[primary]
    label_metric = "COMET" if primary == "comet" else "WER"
    scale, unit = (1.0, "") if primary == "comet" else (100.0, " điểm %")
    if interval.excludes_zero:
        better_when_higher = HIGHER_IS_BETTER[primary]
        config_wins = (interval.difference > 0) == better_when_higher
        chosen = config.label if config_wins else baseline.label
        evidence = (f"{label_metric} hiệu số (cấu hình − nền) {fmt(interval.difference * scale, 2)}{unit}, khoảng tin cậy 95% "
                    f"[{fmt(interval.low * scale, 2)}; {fmt(interval.high * scale, 2)}] không chứa 0, nên chọn bên có {label_metric} tốt hơn.")
        return Decision(stage, chosen, 3, evidence)
    latency_name, config_ms, baseline_ms = _latency_pair(stage, config, baseline)
    ci_text = ("không đủ mẫu để có khoảng tin cậy" if interval.low is None else
               f"{label_metric} có khoảng tin cậy 95% [{fmt(interval.low * scale, 2)}; {fmt(interval.high * scale, 2)}] chứa 0")
    gap = config_ms - baseline_ms
    if abs(gap) >= settings.tie_ms:
        chosen = config.label if gap < 0 else baseline.label
        evidence = (f"{ci_text}; {latency_name} p95 {fmt(config_ms)} ms so với {fmt(baseline_ms)} ms (nền), "
                    f"chênh {fmt(abs(gap))} ms ≥ {fmt(settings.tie_ms, 0)} ms, nên chọn bên nhanh hơn.")
        return Decision(stage, chosen, 4, evidence)
    chosen = config.label if config.rss_peak_mb < baseline.rss_peak_mb else baseline.label
    evidence = (f"{ci_text}; {latency_name} p95 chênh {fmt(abs(gap))} ms < {fmt(settings.tie_ms, 0)} ms (hòa); "
                f"bộ nhớ đỉnh {fmt(config.rss_peak_mb)} MB so với {fmt(baseline.rss_peak_mb)} MB (nền), nên chọn bên dùng ít hơn "
                f"(bằng nhau thì giữ cấu hình nền).")
    return Decision(stage, chosen, 5, evidence)


def _latency_pair(stage: str, config: GroupSummary, baseline: GroupSummary) -> tuple[str, float, float]:
    """Độ trễ chính của bước 4: nhận dạng -> chốt câu gốc; dịch -> thời gian dịch một câu; tinh chỉnh -> dứt câu đến bản dịch.
    Thiếu mẫu ở một bên thì coi như không chênh (sang bước 5)."""
    name, field_name = {
        STAGE_ASR: ("finalize_ms", "finalize"), STAGE_MT: ("translate_only_ms", "translate_only"),
        STAGE_TUNING: ("translation_ms", "translation"),
    }[stage]
    a, b = getattr(config, field_name), getattr(baseline, field_name)
    if a.sample_count == 0 or b.sample_count == 0:
        return name, 0.0, 0.0
    return name, a.p95, b.p95


# ---------------------------------------------------------------------------------------------------- ngưỡng Bảng 7.2
def exceeded_thresholds(group: GroupSummary, settings: SummarizeConfig) -> list[str]:
    """Liệt kê ngưỡng Bảng 7.2 bị vượt (chỉ để người quyết định; không dùng để loại)."""
    t = settings.thresholds
    checks = [
        ("Thời gian tới bản dịch p95 (ms)", group.translation.p95, t["translation_ms_p95"], group.translation.sample_count),
        ("Thời gian chốt câu gốc p95 (ms)", group.finalize.p95, t["finalize_ms_p95"], group.finalize.sample_count),
        ("Thời gian tới chữ đầu tiên p95 (ms)", group.first_text.p95, t["first_text_ms_p95"], group.first_text.sample_count),
        ("Thời gian dịch một câu p95 (ms)", group.translate_only.p95, t["translate_only_ms_p95"], group.translate_only.sample_count),
        ("CPU p95 (%)", group.cpu_p95_percent, t["cpu_p95_percent"], 1),
        ("Bộ nhớ đỉnh (MB)", group.rss_peak_mb,
         Threshold(t["rss_peak_gb"].minimum * settings.mb_per_gb, t["rss_peak_gb"].recommended * settings.mb_per_gb), 1),
    ]
    limit = settings.wer_percent_by_language.get(group.source_lang)
    wer = group.quality["wer"]
    if limit is not None and wer is not None:
        checks.append((f"Tỷ lệ lỗi từ {group.source_lang} (%)", wer * 100, Threshold(limit, limit), 1))
    lines = []
    for name, value, threshold, samples in checks:
        if samples == 0:
            continue
        if value > threshold.minimum:
            lines.append(f"{name}: {fmt(value)} vượt mức tối thiểu ({fmt(threshold.minimum, 0)})")
        elif value > threshold.recommended:
            lines.append(f"{name}: {fmt(value)} vượt mức khuyến nghị ({fmt(threshold.recommended, 0)}), trong mức tối thiểu")
    return lines
