from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
TRANSLATION_BEGIN_KEYS = ("session_id", "lane_id", "targets", "tuning", "log_text")
TRANSLATION_REQUEST_KEYS = ("session_id", "lane_id", "segment_id", "text")
TRANSLATION_END_KEYS = ("session_id", "lane_id")
TRANSLATION_TARGET_KEYS = ("target_lang", "hops")
TRANSLATED_SEGMENT_KEYS = ("session_id", "lane_id", "segment_id", "target_lang", "text")
ROUTE_HOP_KEYS = ("hop_direction", "pack")
PACK_RUNTIME_INFO_KEYS = (
    "pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
    "needs_punctuation", "recommended_threads", "files_dir", "glossary_file",
)
DIRECTION_KEYS = ("source_lang", "target_lang")
SESSION_TUNING_KEYS = (
    "asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms",
)
CT2_OPTIONS_KEYS = ("source_prefix_template", "strip_output_prefix_templates")
GLOSSARY_TABLE_KEYS = ("direction", "entries")
GLOSSARY_ENTRY_KEYS = ("source_term", "target_term")

PACK_KINDS = ("vad", "asr", "mt", "punct")
ENGINE_TYPES = ("silero_vad", "sherpa_offline_transducer", "sherpa_streaming", "ct2_seq2seq", "onnx_token_classifier")
COMMIT_MODES = ("streaming", "segment_redecode", "final_only")

KIND_MT = "mt"
ENGINE_CT2_SEQ2SEQ = "ct2_seq2seq"
MAX_HOPS = 2
# Giá trị của translate_model_lock (configs.toml): khóa theo mô hình (mặc định, an toàn) hoặc không khóa (chỉ bật sau Cổng G0).
MODEL_LOCK_PER_MODEL = "per_model"
MODEL_LOCK_NONE = "none"
MODEL_LOCK_VALUES = (MODEL_LOCK_PER_MODEL, MODEL_LOCK_NONE)
# Chỗ giữ chỗ hợp lệ trong mẫu tiền tố của ct2_options.
SOURCE_LANG_FIELD = "{source_lang}"
TARGET_LANG_FIELD = "{target_lang}"
PLACEHOLDER_NUMBER_FIELD = "{n}"
# Dấu kết câu dùng khi chia câu quá dài (T3).
SENTENCE_END_PATTERN = r"(?<=[.!?…])\s+"


class TranslationConflict(Exception):
    """Làn này đã có lần dịch đang chạy, phiên khác đang chạy, hoặc làn không khớp / đã kết thúc."""


class TranslationNotFound(Exception):
    """(session_id, lane_id) không khớp lần dịch hiện có."""


class PackInvalid(Exception):
    """Gói không dùng được cho phiên dịch này; details là lý do ngắn, không chứa đường dẫn đầy đủ."""

    def __init__(self, details: str):
        super().__init__(details)
        self.details = details


@dataclass(frozen=True)
class TranslateTextConfig:
    # Giá trị ranh giới (shared_values.pack_file_layouts).
    pack_file_layouts: dict
    # Giá trị nội bộ (configs.toml).
    session_id_pattern: str
    language_code_pattern: str
    model_cache_max: int
    beam_size: int
    max_decoding_length: int
    end_of_sequence: str
    max_prefix_strips: int
    max_input_tokens: int
    placeholder_template: str
    translate_model_lock: str
    retry_beam_size: int
    retry_min_words: int
    model_load_retries: int
    load_detail_max_chars: int
    detokenise_rules: dict

    @classmethod
    def from_values(cls, layouts: dict, internal: dict) -> "TranslateTextConfig":
        config = cls(pack_file_layouts=layouts, **internal)
        if config.retry_beam_size < 1 or config.retry_min_words < 1:
            raise ValueError("retry_beam_size and retry_min_words must be positive")
        if config.model_load_retries < 0 or config.load_detail_max_chars < 1:
            raise ValueError("model_load_retries must be >= 0 and load_detail_max_chars positive")
        compile_detokenise_rules(config.detokenise_rules, config.language_code_pattern)
        if config.placeholder_template.count(PLACEHOLDER_NUMBER_FIELD) != 1:
            raise ValueError("placeholder_template must contain {n} exactly once")
        if config.beam_size < 1 or config.max_decoding_length < 1 or config.max_input_tokens < 1:
            raise ValueError("beam_size, max_decoding_length and max_input_tokens must be positive")
        if config.translate_model_lock not in MODEL_LOCK_VALUES:
            raise ValueError(f"translate_model_lock must be one of {', '.join(MODEL_LOCK_VALUES)}")
        return config


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str


@dataclass(frozen=True)
class PackRuntimeInfo:
    pack_id: str
    version: str
    kind: str
    engine_type: str
    directions: tuple
    languages: tuple
    commit_mode: str | None
    needs_punctuation: bool
    recommended_threads: int
    files_dir: str
    glossary_file: str | None


@dataclass(frozen=True)
class RouteHop:
    hop_direction: Direction
    pack: PackRuntimeInfo


@dataclass(frozen=True)
class SessionTuning:
    asr_threads: int
    mt_threads: int
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int


@dataclass(frozen=True)
class TranslationTarget:
    target_lang: str
    hops: tuple


@dataclass(frozen=True)
class TranslationBegin:
    session_id: str
    lane_id: int
    targets: tuple
    tuning: SessionTuning
    log_text: bool


@dataclass(frozen=True)
class TranslationRequest:
    session_id: str
    lane_id: int
    segment_id: int
    text: str


@dataclass(frozen=True)
class Ct2Options:
    source_prefix_template: str
    strip_output_prefix_templates: tuple


def make_translated_segment(session_id: str, lane_id: int, segment_id: int, target_lang: str, text: str) -> dict:
    return {"session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "target_lang": target_lang, "text": text}


# ---------------------------------------------------------------- ct2_options

def parse_ct2_options(value) -> Ct2Options:
    """Kiểm hình dạng ct2_options và mẫu (chỉ được có {source_lang}, {target_lang}); sai thì PackInvalid."""
    if not isinstance(value, dict) or set(value) != set(CT2_OPTIONS_KEYS):
        raise PackInvalid("ct2_options has the wrong keys")
    source, strips = value["source_prefix_template"], value["strip_output_prefix_templates"]
    if not isinstance(source, str) or not isinstance(strips, list) or not all(isinstance(s, str) for s in strips):
        raise PackInvalid("ct2_options has the wrong types")
    for template in [source, *strips]:
        leftover = template.replace(SOURCE_LANG_FIELD, "").replace(TARGET_LANG_FIELD, "")
        if "{" in leftover or "}" in leftover:
            raise PackInvalid("ct2_options template uses an unknown field")
    return Ct2Options(source, tuple(strips))


def expand_template(template: str, source_lang: str, target_lang: str) -> str:
    return template.replace(SOURCE_LANG_FIELD, source_lang).replace(TARGET_LANG_FIELD, target_lang)


def strip_output_prefix(text: str, templates: tuple, max_strips: int) -> str:
    """T3: cắt tối đa max_strips tiền tố đầu khớp một trong các mẫu (mỗi lần một tiền tố), rồi bỏ khoảng trắng hai đầu."""
    text = text.strip()
    for _ in range(max_strips):
        for template in templates:
            if template and text.startswith(template):
                text = text[len(template):].lstrip()
                break
        else:
            break
    return text.strip()


# ---------------------------------------------------------------- hậu xử lý (E-020)

RULE_KEYS = ("pattern", "replacement")


def compile_detokenise_rules(table, language_code_pattern: str) -> dict:
    """Bảng luật {mã ngôn ngữ đích: [{pattern, replacement}...]} -> {mã: ((regex, mẫu thay)...)}; sai hình dạng là ValueError."""
    if not isinstance(table, dict):
        raise ValueError("detokenise_rules must be a table keyed by target language")
    language_re = re.compile(language_code_pattern)
    compiled = {}
    for lang, rules in table.items():
        if not language_re.fullmatch(lang) or not isinstance(rules, list):
            raise ValueError("detokenise_rules must map a language code to a list of rules")
        items = []
        for rule in rules:
            if (not isinstance(rule, dict) or set(rule) != set(RULE_KEYS)
                    or not all(isinstance(rule[key], str) for key in RULE_KEYS)):
                raise ValueError("a detokenise rule needs exactly pattern and replacement strings")
            try:
                regex = re.compile(rule["pattern"])
                regex.sub(rule["replacement"], "")
            except re.error as exc:
                raise ValueError(f"invalid detokenise rule: {exc}") from exc
            items.append((regex, rule["replacement"]))
        compiled[lang] = tuple(items)
    return compiled


def detokenise(text: str, rules: tuple) -> str:
    for regex, replacement in rules:
        text = regex.sub(replacement, text)
    return text


def capitalise_like_source(source: str, output: str) -> str:
    """Nguồn mở đầu bằng chữ hoa mà bản dịch mở đầu bằng chữ thường thì viết hoa chữ đầu (Unicode, không phụ thuộc ngôn ngữ)."""
    if source and output and source[0].isupper() and output[0].islower():
        return output[0].upper() + output[1:]
    return output


def _comparable(text: str) -> str:
    folded = " ".join(text.casefold().split())
    start, stop = 0, len(folded)
    while start < stop and (unicodedata.category(folded[start]).startswith("P") or folded[start].isspace()):
        start += 1
    while stop > start and (unicodedata.category(folded[stop - 1]).startswith("P") or folded[stop - 1].isspace()):
        stop -= 1
    return folded[start:stop]


def is_untranslated(source: str, output: str, min_words: int) -> bool:
    """Bản dịch (chuẩn hóa: casefold, gộp khoảng trắng, bỏ dấu câu hai đầu) trùng nguồn và nguồn có ít nhất min_words từ."""
    wanted = _comparable(source)
    return len(source.split()) >= min_words and bool(wanted) and wanted == _comparable(output)


# ---------------------------------------------------------------- thuật ngữ

def parse_glossary_entries(value) -> tuple:
    """Danh sách (source_term, target_term) hợp lệ từ một glossary_table đã parse; mục sai hình dạng bị bỏ."""
    if not isinstance(value, dict) or not isinstance(value.get("entries"), list):
        return ()
    pairs = []
    for item in value["entries"]:
        if (isinstance(item, dict) and set(item) == set(GLOSSARY_ENTRY_KEYS)
                and isinstance(item["source_term"], str) and isinstance(item["target_term"], str)):
            source = item["source_term"].strip()
            if source and item["target_term"].strip():
                pairs.append((source, item["target_term"].strip()))
    return tuple(pairs)


def parse_pack_glossary(value, direction: Direction) -> tuple:
    """Bộ mặc định của gói cho đúng chiều. value là list[glossary_table]; hình dạng sai thì PackInvalid."""
    if not isinstance(value, list):
        raise PackInvalid("pack glossary is not a list")
    entries: tuple = ()
    for table in value:
        if (not isinstance(table, dict) or set(table) != set(GLOSSARY_TABLE_KEYS)
                or not isinstance(table["direction"], dict) or set(table["direction"]) != set(DIRECTION_KEYS)
                or not isinstance(table["entries"], list)):
            raise PackInvalid("pack glossary has the wrong shape")
        table_direction = table["direction"]
        if table_direction["source_lang"] == direction.source_lang and table_direction["target_lang"] == direction.target_lang:
            entries = parse_glossary_entries(table)
    return entries


def merge_terms(defaults: tuple, user: tuple) -> tuple:
    """T5: gộp; trùng source_term (casefold) thì bộ của người dùng thắng."""
    merged = {source.casefold(): (source, target) for source, target in defaults}
    merged.update({source.casefold(): (source, target) for source, target in user})
    return tuple(merged.values())


def placeholder_regex(template: str) -> re.Pattern:
    head, tail = template.split(PLACEHOLDER_NUMBER_FIELD)
    return re.compile(re.escape(head) + r"(\d+)" + re.escape(tail))


def _fold_with_origin(text: str) -> tuple[str, list[int]]:
    """casefold từng ký tự, kèm chỉ số ký tự gốc của từng ký tự đã gấp (casefold có thể đổi độ dài)."""
    folded, origin = [], []
    for index, char in enumerate(text):
        piece = char.casefold()
        folded.append(piece)
        origin.extend([index] * len(piece))
    return "".join(folded), origin


def _is_word_char(char: str) -> bool:
    return char.isalnum()


@dataclass(frozen=True)
class Masked:
    text: str
    targets: tuple  # target_term của ký hiệu thứ n là targets[n - 1]


def mask_terms(text: str, terms: tuple, template: str, start_number: int = 1) -> Masked:
    """T6: thay mỗi lần xuất hiện của thuật ngữ bằng ký hiệu thứ tự.

    Khớp không phân biệt hoa/thường (casefold, chuỗi NFC), chỉ khớp trọn từ, thuật ngữ dài trước, không chồng lấn.
    start_number: số thứ tự của ký hiệu đầu tiên (đường hai chặng: bộ mặc định của chặng đánh số tiếp sau ký hiệu của bộ người dùng).
    """
    if not terms:
        return Masked(text, ())
    normalized = unicodedata.normalize("NFC", text)
    folded, origin = _fold_with_origin(normalized)
    candidates = []
    for order, (source, target) in enumerate(terms):
        needle, _ = _fold_with_origin(unicodedata.normalize("NFC", source))
        if not needle:
            continue
        start = folded.find(needle)
        while start != -1:
            end = start + len(needle)
            first, last = origin[start], origin[end - 1]
            on_char_start = start == 0 or origin[start - 1] != first
            on_char_end = end == len(folded) or origin[end] != last
            before_ok = first == 0 or not _is_word_char(normalized[first - 1])
            after_ok = last + 1 >= len(normalized) or not _is_word_char(normalized[last + 1])
            if on_char_start and on_char_end and before_ok and after_ok:
                candidates.append((-len(needle), first, last + 1, order, target))
            start = folded.find(needle, start + 1)
    candidates.sort()
    chosen = []
    for _, first, stop, _, target in candidates:
        if all(stop <= c_first or first >= c_stop for c_first, c_stop, _ in chosen):
            chosen.append((first, stop, target))
    if not chosen:
        return Masked(text, ())
    chosen.sort()
    pieces, targets, cursor = [], [], 0
    for index, (first, stop, target) in enumerate(chosen, start=start_number):
        pieces.append(normalized[cursor:first])
        pieces.append(template.replace(PLACEHOLDER_NUMBER_FIELD, str(index)))
        targets.append(target)
        cursor = stop
    pieces.append(normalized[cursor:])
    return Masked("".join(pieces), tuple(targets))


def count_broken_placeholders(output: str, count: int, regex: re.Pattern) -> int:
    """T6: mỗi ký hiệu 1..count phải xuất hiện đúng một lần và không có ký hiệu lạ. Trả số ký hiệu hỏng."""
    found = Counter(int(match.group(1)) for match in regex.finditer(output))
    broken = sum(1 for n in range(1, count + 1) if found[n] != 1)
    broken += sum(times for n, times in found.items() if n < 1 or n > count)
    return broken


def count_broken_in_range(output: str, numbers: range, regex: re.Pattern, known: range | None = None) -> int:
    """Như count_broken_placeholders nhưng chỉ xét các số trong `numbers` (mỗi số đúng một lần); số lạ chỉ tính khi có `known`
    (số nằm ngoài `known` là lạ). Dùng ở đường hai chặng, nơi ký hiệu của bộ người dùng và của từng chặng cùng nằm trong một chuỗi."""
    found = Counter(int(match.group(1)) for match in regex.finditer(output))
    broken = sum(1 for n in numbers if found[n] != 1)
    if known is not None:
        broken += sum(times for n, times in found.items() if n not in known)
    return broken


def restore_terms(output: str, targets: tuple, regex: re.Pattern, start_number: int = 1) -> str:
    """Trả ký hiệu start_number.. về target_term; ký hiệu ngoài dải giữ nguyên (thuộc bộ khác ở đường hai chặng)."""
    def replace(match):
        index = int(match.group(1)) - start_number
        return targets[index] if 0 <= index < len(targets) else match.group(0)
    return regex.sub(replace, output)


# ---------------------------------------------------------------- chia câu dài

def split_long(text: str, count_tokens, limit: int) -> list[str]:
    """T3: chia câu dài hơn limit token theo dấu kết câu, rồi theo khoảng trắng, rồi (từ quá dài) theo ký tự."""
    text = text.strip()
    if not text:
        return []
    if count_tokens(text) <= limit:
        return [text]
    sentences = [s for s in re.split(SENTENCE_END_PATTERN, text) if s.strip()]
    if len(sentences) > 1:
        return _pack(sentences, count_tokens, limit)
    words = text.split()
    if len(words) > 1:
        return _pack(words, count_tokens, limit)
    middle = len(text) // 2
    return split_long(text[:middle], count_tokens, limit) + split_long(text[middle:], count_tokens, limit)


def _pack(units: list[str], count_tokens, limit: int) -> list[str]:
    """Ghép các đơn vị liền nhau thành phần ≤ limit; đơn vị tự nó dài hơn limit thì chia tiếp."""
    parts: list[str] = []
    current = ""
    for unit in units:
        joined = f"{current} {unit}" if current else unit
        if current and count_tokens(joined) > limit:
            parts.extend(split_long(current, count_tokens, limit))
            current = unit
        else:
            current = joined
    if current:
        parts.extend(split_long(current, count_tokens, limit))
    return parts
