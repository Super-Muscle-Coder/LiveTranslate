from __future__ import annotations

import bisect
import json
import re
import statistics
import unicodedata
from dataclasses import dataclass, field

ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"

QUERY_KEYS = ("run_dir", "dataset_dir")
PERCENTILE_KEYS = ("median", "p95", "sample_count")
LATENCY_KEYS = ("first_text_ms", "finalize_ms", "translation_ms", "translate_only_ms", "asr_rtf_median",
                "finalize_decode_ms")
RESOURCE_KEYS = ("cpu_p95_percent", "rss_peak_mb", "rss_last_mb")
CLIP_SCORE_KEYS = (
    "clip_id", "speaker_id", "ref_words", "asr_errors", "ref_chars", "asr_char_errors", "chrf_plus_plus", "comet",
    "terms_total", "terms_correct", "subtitles_generated",
)
RUN_SCORE_KEYS = (
    "run_id", "label", "direction", "clip_scores", "latency", "resources", "flicker_ratio",
    "mean_revisions_per_segment", "placeholders_broken", "chunks_dropped", "reading_speed_over_limit_ratio",
    "unassigned_segments",
)
DIRECTION_KEYS = ("source_lang", "target_lang")


class ScoreError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ."""

    code = ERR_DATASET_INVALID

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class RunMissing(ScoreError):
    code = ERR_NOT_FOUND


class RunInvalid(ScoreError):
    code = ERR_DATASET_INVALID


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# ---------------------------------------------------------------------------------------------------- cấu hình
@dataclass(frozen=True)
class NumberWords:
    """Cách đọc số nguyên 0..999999 của một ngôn ngữ; toàn bộ là dữ liệu từ number_words/<mã>.toml."""

    units: tuple[str, ...]
    teens: tuple[str, ...] | None
    ten_word: str
    tens_words: tuple[str, ...] | None
    tens_suffix: str
    special_after_tens: dict[int, str]
    special_after_ten: dict[int, str]
    hundred: str
    thousand: str
    linh_word: str
    zero_hundred_after_thousand: bool
    synonyms: dict[str, str]

    @classmethod
    def from_toml(cls, raw: dict) -> "NumberWords":
        return cls(
            units=tuple(raw["units"]), teens=tuple(raw["teens"]) if "teens" in raw else None,
            ten_word=raw.get("ten_word", ""), tens_words=tuple(raw["tens_words"]) if "tens_words" in raw else None,
            tens_suffix=raw.get("tens_suffix", ""),
            special_after_tens={int(k): v for k, v in raw.get("special_after_tens", {}).items()},
            special_after_ten={int(k): v for k, v in raw.get("special_after_ten", {}).items()},
            hundred=raw["hundred"], thousand=raw["thousand"], linh_word=raw.get("linh_word", ""),
            zero_hundred_after_thousand=bool(raw["zero_hundred_after_thousand"]),
            synonyms=dict(raw.get("synonyms", {})),
        )

    def spell(self, number: int) -> str:
        if number == 0:
            return self.units[0]
        thousands, rest = divmod(number, 1000)
        parts: list[str] = []
        if thousands:
            parts.append(f"{self._below_1000(thousands, False)} {self.thousand}")
        if rest:
            parts.append(self._below_1000(rest, bool(thousands) and self.zero_hundred_after_thousand))
        return " ".join(parts)

    def _below_100(self, number: int) -> str:
        if number < 10:
            return self.units[number]
        if number < 20:
            if self.teens is not None:
                return self.teens[number - 10]
            unit = number - 10
            return self.ten_word if unit == 0 else f"{self.ten_word} {self.special_after_ten.get(unit, self.units[unit])}"
        tens, unit = divmod(number, 10)
        base = self.tens_words[tens] if self.tens_words is not None else f"{self.units[tens]} {self.tens_suffix}"
        return base if unit == 0 else f"{base} {self.special_after_tens.get(unit, self.units[unit])}"

    def _below_1000(self, number: int, zero_hundreds: bool) -> str:
        hundreds, rest = divmod(number, 100)
        parts: list[str] = []
        if hundreds:
            parts.append(f"{self.units[hundreds]} {self.hundred}")
        elif zero_hundreds and rest:
            parts.append(f"{self.units[0]} {self.hundred}")
        if rest:
            if rest < 10 and parts:
                if self.linh_word:
                    parts.append(self.linh_word)
                parts.append(self.units[rest])
            else:
                parts.append(self._below_100(rest))
        return " ".join(parts)


@dataclass(frozen=True)
class ToneRule:
    first: str
    second: tuple[str, ...]


@dataclass(frozen=True)
class EventNames:
    partial: str
    final: str
    speech_start: str
    speech_end: str
    translate_done: str
    message_sent: str
    placeholder_broken: str
    clock_offset_estimated: str
    ui_rendered: str


@dataclass(frozen=True)
class ScoreRunConfig:
    manifest_name: str
    details_max_chars: int
    gap_assign_ms: int
    p95_percent: int
    reading_limits: dict[str, float]
    events: EventNames
    message_kind_translation: str
    message_kind_partial: str
    message_kind_final: str
    decode_ms_pattern: str
    first_partial_update_index: int
    clock_tolerance_ms: float
    max_unacked_ratio: float
    process_log_prefix: str
    process_log_suffix: str
    tone_marks: frozenset[str]
    apostrophes: tuple[str, ...]
    number_pattern: str
    max_spoken_number: int
    tone_rules: tuple[ToneRule, ...]
    number_words: dict[str, NumberWords]
    manifest_keys: tuple[str, ...]
    clip_keys: tuple[str, ...]
    term_keys: tuple[str, ...]
    chrf_word_order: int
    comet_script: str
    comet_batch_size: int
    comet_threads: int
    comet_timeout_s: float

    @classmethod
    def from_toml(cls, raw: dict, number_words: dict[str, dict]) -> "ScoreRunConfig":
        """`raw`: configs.toml; `number_words`: {mã ngôn ngữ: nội dung number_words/<mã>.toml}, Main đã đọc."""
        norm, shapes, fields = raw["normalization"], raw["shapes"], raw["log_fields"]
        return cls(
            manifest_name=raw["manifest_name"], details_max_chars=raw["details_max_chars"],
            gap_assign_ms=raw["gap_assign_ms"], p95_percent=raw["p95_percent"],
            reading_limits={k: float(v) for k, v in raw["reading_limits_chars_per_second"].items()},
            events=EventNames(**raw["events"]),
            message_kind_translation=fields["message_kind_translation"],
            message_kind_partial=fields["message_kind_partial"], message_kind_final=fields["message_kind_final"],
            decode_ms_pattern=fields["decode_ms_pattern"], first_partial_update_index=fields["first_partial_update_index"],
            clock_tolerance_ms=float(raw["ui"]["clock_tolerance_ms"]), max_unacked_ratio=float(raw["ui"]["max_unacked_ratio"]),
            process_log_prefix=raw["ui"]["process_log_prefix"], process_log_suffix=raw["ui"]["process_log_suffix"],
            tone_marks=frozenset(norm["tone_marks"]), apostrophes=tuple(norm["apostrophes"]),
            number_pattern=norm["number_pattern"], max_spoken_number=norm["max_spoken_number"],
            tone_rules=tuple(ToneRule(r["first"], tuple(r["second"])) for r in norm["tone_rules"]),
            number_words={lang: NumberWords.from_toml(data) for lang, data in number_words.items()},
            manifest_keys=tuple(shapes["manifest_keys"]), clip_keys=tuple(shapes["clip_keys"]),
            term_keys=tuple(shapes["term_keys"]),
            chrf_word_order=raw["chrf_word_order"], comet_script=raw["comet"]["script"],
            comet_batch_size=raw["comet"]["batch_size"], comet_threads=raw["comet"]["threads"],
            comet_timeout_s=float(raw["comet"]["timeout_s"]),
        )


# ---------------------------------------------------------------------------------------------------- dữ liệu vào
@dataclass(frozen=True)
class TermRef:
    term: str
    acceptable: tuple[str, ...]


@dataclass(frozen=True)
class DatasetClip:
    clip_id: str
    speaker_id: str
    language: str
    reference_text: str | None
    reference_translation: str | None
    translation_target_lang: str | None
    terms: tuple[TermRef, ...]
    expect_silence: bool


@dataclass(frozen=True)
class DatasetInfo:
    dataset_id: str
    clips: dict[str, DatasetClip]


@dataclass(frozen=True)
class ClipOffset:
    clip_id: str
    start_stream_ms: int
    end_stream_ms: int


@dataclass(frozen=True)
class RunInfo:
    """Phần của run_manifest mà score_run dùng; trường thừa bị bỏ qua (quy tắc của bên tiêu thụ output)."""

    run_id: str
    label: str
    dataset_id: str
    source_lang: str
    target_lang: str
    clip_offsets: tuple[ClipOffset, ...]
    log_events_path: str
    resource_samples_path: str
    chunks_dropped: int
    session_id: str
    ui_client_id: str | None

    @classmethod
    def from_manifest(cls, raw: object) -> "RunInfo":
        try:
            direction = raw["direction"]
            return cls(
                run_id=_str(raw["run_id"]), label=_str(raw["label"]), dataset_id=_str(raw["dataset_id"]),
                source_lang=_str(direction["source_lang"]), target_lang=_str(direction["target_lang"]),
                clip_offsets=tuple(
                    ClipOffset(_str(o["clip_id"]), _int(o["start_stream_ms"]), _int(o["end_stream_ms"]))
                    for o in raw["clip_offsets"]
                ),
                log_events_path=_str(raw["log_events_path"]), resource_samples_path=_str(raw["resource_samples_path"]),
                chunks_dropped=_int(raw["session"]["chunks_dropped"]), session_id=_str(raw["session"]["session_id"]),
                ui_client_id=None if raw["ui_client_id"] is None else _str(raw["ui_client_id"]),
            )
        except (KeyError, TypeError, ValueError):
            raise RunInvalid("run manifest is not valid", "run_manifest") from None


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("not a string")
    return value


def _int(value: object) -> int:
    if not _is_int(value):
        raise ValueError("not an integer")
    return value


@dataclass(frozen=True)
class LogEvent:
    event: str
    stage: str
    segment_id: int | None
    stream_ms: int | None
    value_ms: float | None
    count: int | None
    text: str | None
    detail: str | None
    mono_ms: float | None
    wall_ms: float | None = None
    session_id: str | None = None
    peer_wall_ms: float | None = None
    clock_offset_ms: float | None = None
    client_id: str | None = None

    @classmethod
    def from_json_line(cls, line: str) -> "LogEvent":
        try:
            raw = json.loads(line)
            if not isinstance(raw, dict) or not isinstance(raw.get("event"), str):
                raise ValueError("not a log event")
            return cls(
                event=raw["event"], stage=raw.get("stage") if isinstance(raw.get("stage"), str) else "",
                segment_id=raw["segment_id"] if _is_int(raw.get("segment_id")) else None,
                stream_ms=raw["stream_ms"] if _is_int(raw.get("stream_ms")) else None,
                value_ms=float(raw["value_ms"]) if _is_number(raw.get("value_ms")) else None,
                count=raw["count"] if _is_int(raw.get("count")) else None,
                text=raw["text"] if isinstance(raw.get("text"), str) else None,
                detail=raw["detail"] if isinstance(raw.get("detail"), str) else None,
                mono_ms=float(raw["mono_ms"]) if _is_number(raw.get("mono_ms")) else None,
                wall_ms=float(raw["wall_ms"]) if _is_number(raw.get("wall_ms")) else None,
                session_id=raw["session_id"] if isinstance(raw.get("session_id"), str) else None,
                peer_wall_ms=float(raw["peer_wall_ms"]) if _is_number(raw.get("peer_wall_ms")) else None,
                clock_offset_ms=float(raw["clock_offset_ms"]) if _is_number(raw.get("clock_offset_ms")) else None,
                client_id=raw["client_id"] if isinstance(raw.get("client_id"), str) else None,
            )
        except (ValueError, TypeError) as exc:
            raise ValueError("log line is not a log_event") from exc


@dataclass(frozen=True)
class ResourceRow:
    cpu_percent: float
    rss_mb: float


# ---------------------------------------------------------------------------------------------------- S3: chuẩn hóa chữ
def unify_tone_position(text: str, tone_marks: frozenset[str], rules: tuple[ToneRule, ...]) -> str:
    """Đưa dấu thanh về kiểu mới ở oa, oe, uy: o+dấu+a -> oa+dấu, u+dấu+y -> uy+dấu (hòa -> hoà, thủy -> thuỷ)."""
    decomposed = unicodedata.normalize("NFD", text)
    out: list[str] = []
    i, size = 0, len(decomposed)
    while i < size:
        moved = False
        if i + 2 < size and decomposed[i + 1] in tone_marks:
            for rule in rules:
                if decomposed[i] == rule.first and decomposed[i + 2] in rule.second \
                        and (i + 3 >= size or unicodedata.combining(decomposed[i + 3]) == 0):
                    out.append(decomposed[i] + decomposed[i + 2] + decomposed[i + 1])
                    i += 3
                    moved = True
                    break
        if not moved:
            out.append(decomposed[i])
            i += 1
    return unicodedata.normalize("NFC", "".join(out))


def _strip_punctuation(text: str, apostrophes: tuple[str, ...]) -> str:
    out: list[str] = []
    for index, ch in enumerate(text):
        if not unicodedata.category(ch).startswith("P"):
            out.append(ch)
        elif ch in apostrophes and 0 < index < len(text) - 1 and text[index - 1].isalpha() and text[index + 1].isalpha():
            out.append(apostrophes[0])
        else:
            out.append(" ")
    return "".join(out)


def normalize_text(text: str, language: str, config: ScoreRunConfig) -> str:
    """NFC, viết thường, thống nhất dấu thanh, số -> chữ, bỏ dấu câu (giữ dấu nháy trong từ), gộp khoảng trắng.

    Áp như nhau cho đáp án và kết quả nhận dạng của mọi cấu hình (tài liệu 03 mục 5.3).
    """
    text = unicodedata.normalize("NFC", text).lower()
    text = unify_tone_position(text, config.tone_marks, config.tone_rules)
    words = config.number_words.get(language)
    if words is not None:
        def spell(match: "re.Match[str]") -> str:
            digits = match.group(0)
            if (len(digits) > 1 and digits[0] == "0") or int(digits) > config.max_spoken_number:
                return digits
            return f" {words.spell(int(digits))} "

        text = re.sub(config.number_pattern, spell, text)
    text = _strip_punctuation(text, config.apostrophes)
    tokens = text.split()
    if words is not None and words.synonyms:
        tokens = [words.synonyms.get(token, token) for token in tokens]
    return " ".join(tokens)


# ---------------------------------------------------------------------------------------------------- S1: gán câu vào đoạn
def assign_to_clip(stream_ms: int, offsets: tuple[ClipOffset, ...], gap_assign_ms: int) -> int | None:
    """Chỉ số đoạn có start <= stream_ms <= end + gap_assign_ms, hoặc None."""
    for index, offset in enumerate(offsets):
        if offset.start_stream_ms <= stream_ms <= offset.end_stream_ms + gap_assign_ms:
            return index
    return None


# ---------------------------------------------------------------------------------------------------- M2: phân vị
def percentile_pair(values: list[float], p95_percent: int) -> dict:
    """median thường; p95 theo thứ hạng gần nhất (phần tử thứ ceil(p*n/100)), không nội suy. n = 0 -> toàn 0."""
    count = len(values)
    if count == 0:
        return {"median": 0.0, "p95": 0.0, "sample_count": 0}
    ordered = sorted(values)
    rank = (p95_percent * count + 99) // 100
    return {"median": float(statistics.median(ordered)), "p95": float(ordered[max(rank, 1) - 1]), "sample_count": count}


# ---------------------------------------------------------------------------------------------------- nhật ký -> câu
@dataclass
class SegmentRecord:
    segment_id: int
    partials: list[LogEvent] = field(default_factory=list)
    final: LogEvent | None = None
    translate_done: LogEvent | None = None
    translation_sent: LogEvent | None = None
    partial_sent: LogEvent | None = None       # message_sent đầu tiên có detail source_partial
    final_sent: LogEvent | None = None         # message_sent đầu tiên có detail source_final
    speech_start_ms: int | None = None


def group_segments(events: list[LogEvent], names: EventNames, translation_kind: str, partial_kind: str | None = None,
                   final_kind: str | None = None) -> dict[int, SegmentRecord]:
    """Gom sự kiện theo segment_id: chữ tạm theo thứ tự tệp, câu chốt, bản dịch xong, bản tin rời engine (bản dịch, chữ tạm
    đầu, câu gốc chốt đầu; hai loại sau chỉ khi người gọi đưa `partial_kind`, `final_kind`)."""
    segments: dict[int, SegmentRecord] = {}
    for event in events:
        if event.segment_id is None:
            continue
        record = segments.setdefault(event.segment_id, SegmentRecord(event.segment_id))
        if event.event == names.partial:
            record.partials.append(event)
        elif event.event == names.final and record.final is None:
            record.final = event
        elif event.event == names.translate_done and record.translate_done is None:
            record.translate_done = event
        elif event.event == names.message_sent and event.detail == translation_kind and record.translation_sent is None:
            record.translation_sent = event
        elif event.event == names.message_sent and partial_kind is not None and event.detail == partial_kind \
                and record.partial_sent is None:
            record.partial_sent = event
        elif event.event == names.message_sent and final_kind is not None and event.detail == final_kind \
                and record.final_sent is None:
            record.final_sent = event
        elif event.event == names.speech_start and record.speech_start_ms is None:
            record.speech_start_ms = event.stream_ms
    return segments


def segment_stream_ms(record: SegmentRecord) -> int | None:
    """Vị trí dùng để gán câu vào đoạn: dứt câu (câu chốt) nếu có, ngược lại bắt đầu của chữ tạm đầu tiên."""
    if record.final is not None and record.final.stream_ms is not None:
        return record.final.stream_ms
    starts = [p.stream_ms for p in record.partials if p.stream_ms is not None]
    return min(starts) if starts else None


def has_visible_text(record: SegmentRecord) -> bool:
    texts = [p.text for p in record.partials] + [record.final.text if record.final is not None else None]
    return any(text is not None and text.strip() for text in texts)


# ---------------------------------------------------------------------------------------------------- M4: nhấp nháy
def _common_prefix_length(previous: list[str], following: list[str]) -> int:
    length = 0
    for a, b in zip(previous, following):
        if a != b:
            break
        length += 1
    return length


def revisions_of(record: SegmentRecord) -> tuple[int, int]:
    """(số từ bị xóa/sửa, số lần chuyển có ít nhất một từ bị xóa/sửa) từ dãy chữ tạm theo `count` rồi chữ chốt."""
    shown = [p.text for p in sorted(record.partials, key=lambda p: (p.count is None, p.count or 0)) if p.text is not None]
    if record.final is not None and record.final.text is not None:
        shown.append(record.final.text)
    removed_words = 0
    changed_steps = 0
    for previous, following in zip(shown, shown[1:]):
        before, after = previous.split(), following.split()
        removed = len(before) - _common_prefix_length(before, after)
        removed_words += removed
        changed_steps += 1 if removed > 0 else 0
    return removed_words, changed_steps


# ---------------------------------------------------------------------------------------------------- kết quả theo đoạn
@dataclass(frozen=True)
class ClipScore:
    clip_id: str
    speaker_id: str
    ref_words: int
    asr_errors: int
    ref_chars: int
    asr_char_errors: int
    chrf_plus_plus: float | None
    comet: float | None
    terms_total: int
    terms_correct: int
    subtitles_generated: int


@dataclass(frozen=True)
class RunScore:
    run_id: str
    label: str
    source_lang: str
    target_lang: str
    clip_scores: tuple[ClipScore, ...]
    latency: dict
    resources: dict
    flicker_ratio: float
    mean_revisions_per_segment: float
    placeholders_broken: int
    chunks_dropped: int
    reading_speed_over_limit_ratio: float | None
    unassigned_segments: int = 0


# ---------------------------------------------------------------------------------------------------- Q10: decode_ms
def parse_decode_ms(detail: str | None, pattern: str) -> float | None:
    """`detail` của final_emitted: không có thì None; có mà không đúng dạng của hợp đồng thì ValueError (nhật ký trái hợp đồng)."""
    if detail is None:
        return None
    match = re.match(pattern, detail)
    if match is None:
        raise ValueError("final_emitted.detail is not decode_ms=<x.y>")
    return float(match.group(1))


# ---------------------------------------------------------------------------------------------------- bảng U: mốc giao diện vẽ
def ordered_events(process_events: list[LogEvent], session_events: list[LogEvent]) -> list[LogEvent]:
    """Gộp hai nhật ký theo wall_ms (đồng hồ hệ thống của engine). Cùng wall_ms: nhật ký tiến trình trước (lượt hỏi giờ đến trước)."""
    tagged = [(e.wall_ms if e.wall_ms is not None else float("-inf"), rank, index, e)
              for rank, group in enumerate((process_events, session_events)) for index, e in enumerate(group)]
    tagged.sort(key=lambda item: item[:3])
    return [item[3] for item in tagged]


def ui_render_points(events: list[LogEvent], names: EventNames, client_id: str, session_id: str) -> list[tuple[int, float]]:
    """[(count, thời điểm vẽ theo đồng hồ engine)] của các ui_rendered của ĐÚNG giao diện `client_id` trong ĐÚNG phiên.

    Đồng hồ giao diện đổi về đồng hồ engine bằng peer_wall_ms − clock_offset_ms (clock_offset_ms = giao diện trừ engine) với
    độ lệch của clock_offset_estimated gần nhất của cùng client_id ghi trước đó; chưa có lượt nào trước thì dùng lượt đầu tiên.
    """
    first = next((e.clock_offset_ms for e in events if e.event == names.clock_offset_estimated and e.client_id == client_id
                  and e.clock_offset_ms is not None), None)
    current = None
    points: list[tuple[int, float]] = []
    for e in events:
        if e.event == names.clock_offset_estimated and e.client_id == client_id and e.clock_offset_ms is not None:
            current = e.clock_offset_ms
        elif e.event == names.ui_rendered and e.client_id == client_id and e.session_id == session_id \
                and e.count is not None and e.peer_wall_ms is not None:
            offset = current if current is not None else first
            if offset is None:
                raise RunInvalid("UI client has no clock offset estimate", "clock_offset")
            points.append((e.count, e.peer_wall_ms - offset))
    return points


@dataclass(frozen=True)
class RenderIndex:
    """render(seq) = nhỏ nhất của thời điểm vẽ trên các xác nhận có count >= seq (xác nhận dồn)."""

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
