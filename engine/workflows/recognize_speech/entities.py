from __future__ import annotations

import bisect
import re
import unicodedata
from collections import deque
from dataclasses import dataclass

import numpy as np

BYTES_PER_SAMPLE = {"int16_le": 2}

# Khóa đúng như object_keys của hợp đồng (data_schema).
AUDIO_CHUNK_KEYS = ("session_id", "seq", "stream_ms", "pcm")
RECOGNITION_BEGIN_KEYS = ("session_id", "lane_id", "language", "vad_pack", "asr_pack", "punct_pack", "tuning", "log_text")
RECOGNITION_END_KEYS = ("session_id", "lane_id")
LANE_GATE_KEYS = ("session_id", "active_lane_id")
PACK_RUNTIME_INFO_KEYS = (
    "pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
    "needs_punctuation", "recommended_threads", "files_dir", "glossary_file",
)
DIRECTION_KEYS = ("source_lang", "target_lang")
SESSION_TUNING_KEYS = (
    "asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms",
)
PARTIAL_SEGMENT_KEYS = (
    "session_id", "lane_id", "segment_id", "language", "text", "stable_prefix_chars", "start_stream_ms", "update_index",
)
FINAL_SEGMENT_KEYS = (
    "session_id", "lane_id", "segment_id", "language", "text", "start_stream_ms", "end_stream_ms", "forced_cut",
)
RECOGNITION_FAILURE_KEYS = ("session_id", "detail", "stream_ms")

PACK_KINDS = ("vad", "asr", "mt", "punct")
ENGINE_TYPES = ("silero_vad", "sherpa_offline_transducer", "sherpa_streaming", "ct2_seq2seq", "onnx_token_classifier")
COMMIT_MODES = ("streaming", "segment_redecode", "final_only")

KIND_VAD = "vad"
KIND_ASR = "asr"
KIND_PUNCT = "punct"
ENGINE_ONNX_TOKEN_CLASSIFIER = "onnx_token_classifier"
ENGINE_SILERO_VAD = "silero_vad"
# Loại mô hình nhận dạng mà engine này có adapter (thêm loại mới = thêm adapter).
SUPPORTED_ASR_ENGINES = ("sherpa_offline_transducer",)
MODE_STREAMING = "streaming"
MODE_SEGMENT_REDECODE = "segment_redecode"
MODE_FINAL_ONLY = "final_only"


class RecognitionConflict(Exception):
    """Làn này đã có lần nhận dạng (đang chạy hoặc đã lỗi, chưa end_recognition), phiên khác đang chạy, hoặc không nhận được khối."""


class RecognitionNotFound(Exception):
    """(session_id, lane_id) không khớp lần nhận dạng hiện có."""


class PackInvalid(Exception):
    """Gói không dùng được cho lần nhận dạng này; details là lý do ngắn, không chứa đường dẫn đầy đủ."""

    def __init__(self, details: str):
        super().__init__(details)
        self.details = details


@dataclass(frozen=True)
class RecognizeSpeechConfig:
    # Giá trị ranh giới (shared_values.audio_pcm_format, pack_file_layouts).
    sample_rate_hz: int
    channels: int
    sample_format: str
    chunk_ms: int
    pack_file_layouts: dict
    # Giá trị nội bộ (configs.toml).
    session_id_pattern: str
    model_cache_max: int
    punct_model_cache_max: int
    audio_queue_max_chunks: int
    accept_block_timeout_ms: int
    queue_poll_ms: int
    audio_buffer_ms: int
    vad_threshold: float
    vad_min_speech_ms: int
    vad_min_silence_ms: int
    vad_max_speech_ms: int
    vad_window_size: int
    vad_threads: int
    vad_buffer_seconds: int
    partial_interval_factor: float
    min_decode_ms: int
    max_segment_ms: int
    forced_cut_search_ms: int
    forced_cut_frame_ms: int
    sentence_final_marks: tuple
    end_join_timeout_ms: int
    decoding_method: str
    pause_settle_silence_ms: int
    # E-034 (D19): bộ đệm trước của làn đóng cổng, ms (0 = tắt).
    pre_roll_ms: int
    # E-027 (ghép câu theo nghĩa, S-024b): tham số của sổ từ.
    assembly_min_lookahead_words: int
    assembly_pause_confirm_prob: float
    assembly_pause_max_ms: int
    assembly_max_ledger_words: int
    assembly_window_words: int
    assembly_forced_cut_confirm: bool
    assembly_min_meaning_words: int
    # E-027: giới hạn độ dài detail của pack_load_failed (khớp max_detail_chars của event_log).
    load_detail_max_chars: int

    @classmethod
    def from_values(cls, boundary: dict, layouts: dict, internal: dict) -> "RecognizeSpeechConfig":
        values = {**internal, **{k: boundary[k] for k in ("sample_rate_hz", "channels", "sample_format", "chunk_ms")}}
        values["pack_file_layouts"] = layouts
        values["sentence_final_marks"] = tuple(values["sentence_final_marks"])
        config = cls(**values)
        if config.channels != 1:
            raise ValueError("recognize_speech only accepts one channel")
        if config.sample_format not in BYTES_PER_SAMPLE:
            raise ValueError(f"unsupported sample_format: {config.sample_format}")
        if config.chunk_ms <= 0 or config.sample_rate_hz * config.chunk_ms % 1000:
            raise ValueError("chunk_ms must give a whole number of samples")
        if config.assembly_min_lookahead_words < 0 or config.assembly_max_ledger_words < 1 or config.assembly_window_words < 1:
            raise ValueError("assembly parameters must be K >= 0, N >= 1, W >= 1")
        if config.pre_roll_ms < 0:
            raise ValueError("pre_roll_ms must be >= 0")
        if config.assembly_min_meaning_words < 0:
            raise ValueError("assembly_min_meaning_words must be >= 0")
        if not 0.0 < config.assembly_pause_confirm_prob <= 1.0 or config.assembly_pause_max_ms < 0 or config.load_detail_max_chars < 1:
            raise ValueError("assembly_pause_confirm_prob must be in (0, 1]; assembly_pause_max_ms >= 0; load_detail_max_chars >= 1")
        return config

    @property
    def samples_per_ms(self) -> int:
        return self.sample_rate_hz // 1000

    @property
    def samples_per_chunk(self) -> int:
        return self.sample_rate_hz * self.chunk_ms // 1000

    @property
    def chunk_bytes(self) -> int:
        return self.samples_per_chunk * self.channels * BYTES_PER_SAMPLE[self.sample_format]

    def ms_to_samples(self, ms: float) -> int:
        return int(ms * self.sample_rate_hz / 1000)

    def samples_to_ms(self, samples: int) -> int:
        return samples * 1000 // self.sample_rate_hz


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
class SessionTuning:
    asr_threads: int
    mt_threads: int
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int


@dataclass(frozen=True)
class RecognitionBegin:
    session_id: str
    lane_id: int
    language: str
    vad_pack: PackRuntimeInfo
    asr_pack: PackRuntimeInfo
    punct_pack: PackRuntimeInfo | None
    tuning: SessionTuning
    log_text: bool


@dataclass(frozen=True)
class LaneGate:
    session_id: str
    active_lane_id: int | None


def make_partial(session_id: str, lane_id: int, segment_id: int, language: str, text: str, stable_prefix_chars: int,
                 start_stream_ms: int, update_index: int) -> dict:
    return {
        "session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "language": language, "text": text,
        "stable_prefix_chars": stable_prefix_chars, "start_stream_ms": start_stream_ms, "update_index": update_index,
    }


def make_final(session_id: str, lane_id: int, segment_id: int, language: str, text: str, start_stream_ms: int,
               end_stream_ms: int, forced_cut: bool) -> dict:
    return {
        "session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "language": language, "text": text,
        "start_stream_ms": start_stream_ms, "end_stream_ms": end_stream_ms, "forced_cut": forced_cut,
    }


def make_failure(session_id: str, detail: str | None, stream_ms: int | None) -> dict:
    return {"session_id": session_id, "detail": detail, "stream_ms": stream_ms}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def normalize_text(text: str, needs_punctuation: bool, final_marks: tuple, *, close_sentence: bool) -> str:
    """R10: bỏ khoảng trắng thừa; nếu gói cần dấu câu thì viết thường, hoa chữ cái đầu, thêm dấu kết câu."""
    words = " ".join(text.split())
    if not needs_punctuation or not words:
        return words
    lowered = words.lower()
    for index, char in enumerate(lowered):
        if char.isalpha():
            lowered = lowered[:index] + char.upper() + lowered[index + 1:]
            break
    if close_sentence and lowered[-1] not in final_marks:
        lowered += "."
    return lowered


def stable_prefix_length(previous: str | None, current: str) -> int:
    """R7: tiền tố chung của hai chữ tạm liên tiếp, lùi về ranh giới khoảng trắng (không cắt giữa tiếng)."""
    if not previous:
        return 0
    common = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        common += 1
    on_boundary = (common == len(current) or current[common] == " ") and (common == len(previous) or previous[common] == " ")
    if on_boundary:
        return common
    return max(current.rfind(" ", 0, common), 0)


def common_prefix_length(previous: str, current: str) -> int:
    common = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        common += 1
    return common


def find_cut_point(samples: np.ndarray, window_start: int, frame_samples: int) -> int:
    """R9: vị trí mẫu tuyệt đối đầu khung năng lượng thấp nhất (khung đầu tiên nếu bằng nhau)."""
    frames = len(samples) // frame_samples
    if frames <= 0:
        return window_start
    energy = (samples[: frames * frame_samples].astype(np.float64) ** 2).reshape(frames, frame_samples).sum(axis=1)
    return window_start + int(np.argmin(energy)) * frame_samples


class SampleBuffer:
    """Bộ đệm âm thanh theo mẫu tuyệt đối (R5) kèm thời điểm tới của từng khối (để đo độ trễ)."""

    def __init__(self, max_samples: int):
        self._max = max_samples
        self._pieces: deque = deque()
        self._starts: list[int] = []
        self._arrivals: deque = deque()
        self._total = 0

    @property
    def total(self) -> int:
        return self._total

    def append(self, samples: np.ndarray, arrival: float) -> None:
        if len(samples) == 0:
            return
        self._pieces.append((self._total, samples))
        self._arrivals.append((self._total, arrival))
        self._total += len(samples)
        while len(self._pieces) > 1 and self._pieces[0][0] + len(self._pieces[0][1]) <= self._total - self._max:
            self._pieces.popleft()
            self._arrivals.popleft()

    def get(self, start: int, end: int) -> np.ndarray:
        parts = []
        for piece_start, piece in self._pieces:
            piece_end = piece_start + len(piece)
            if piece_end <= start or piece_start >= end:
                continue
            parts.append(piece[max(start - piece_start, 0): min(end, piece_end) - piece_start])
        if not parts:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(parts)

    def arrival_of(self, position: int) -> float | None:
        """Thời điểm tới của khối chứa mẫu `position` (mẫu quá cuối thì lấy khối cuối)."""
        if not self._arrivals:
            return None
        starts = [s for s, _ in self._arrivals]
        index = bisect.bisect_right(starts, position) - 1
        return self._arrivals[max(index, 0)][1]


# ===================== E-027: sổ từ và ghép câu theo nghĩa (S-024b) =====================
# Logic thuần: không đồng hồ, không mô hình thật, không nhật ký. Mô hình dấu câu được TIÊM vào (predict); thời gian là mili-giây trên đồng hồ dòng.

SENTENCE_MARKS = ".?!"
CAP_MARKS = ".?!,"
REASON_MODEL = "model"
REASON_PAUSE = "pause"
REASON_CAP = "cap"
REASON_FLUSH = "flush"
CASE_CAP = "Cap"
CASE_UPPER = "UPPER"
CASE_LOWER = "lower"
_WORD_JOIN = re.compile(r"[‐-―\-/_]")


def _strip_marks_word(token: str) -> str:
    token = unicodedata.normalize("NFC", token).lower().replace("’", "'")
    out = []
    for ch in token:
        category = unicodedata.category(ch)
        if category.startswith("P") or category.startswith("S"):
            if ch == "'":
                out.append(ch)
            continue
        out.append(ch)
    return "".join(out).strip("'")


def ledger_words(text: str) -> list[str]:
    """Chữ ASR -> các từ của sổ: bỏ dấu câu và chữ hoa, như nhau cho mọi ngôn ngữ (dấu '-' và '/' tách từ). Giống norm_words của S-024."""
    words = []
    for token in text.split():
        for piece in _WORD_JOIN.split(token):
            word = _strip_marks_word(piece)
            if word:
                words.append(word)
    return words


@dataclass(frozen=True)
class PunctResult:
    """Kết quả một lần chạy mô hình dấu câu trên cửa sổ từ: mỗi danh sách một phần tử cho mỗi từ của cửa sổ."""

    marks: tuple        # dấu sau từ: '' hoặc một trong . , ? ! - :
    p_end: tuple        # tổng xác suất của các nhãn . ? ! tại token cuối của từ
    cases: tuple        # 'lower' | 'Cap' | 'UPPER'
    sent_marks: tuple   # dấu kết câu có xác suất lớn nhất (. ? !) của từ


@dataclass(frozen=True)
class AssemblyParams:
    min_lookahead: int    # K
    confirm_prob: float   # theta
    pause_max_ms: int     # Y_max
    max_words: int        # N
    window_words: int     # W
    forced_cut_confirm: bool = False   # V2: phép kiểm có mô hình xác nhận cũng chạy khi đoạn ASR dứt vì cắt cưỡng bức (không có nhánh Y_max)
    min_meaning_words: int = 0         # V4: M, câu có ít hơn M từ thì quy tắc nghĩa không chốt (0 = tắt)


@dataclass
class LedgerWord:
    word: str
    seg: int              # khóa của đoạn ASR đã sinh ra từ này
    local: int            # chỉ số trong đoạn ASR
    ref: object = None    # đối tượng đoạn ASR (để quy đổi thời gian); phần thuần không dùng


@dataclass(frozen=True)
class Commit:
    entries: tuple        # LedgerWord
    marks: tuple          # dấu của mô hình sau từng từ ('' nếu không có / ngoài cửa sổ)
    cases: tuple
    end_mark: str         # dấu kết câu chọn cho từ cuối ('' = không đổi dấu của mô hình)
    reason: str
    t: float
    lookahead: int        # số từ nằm sau từ cuối của câu trong sổ lúc chốt
    forced_cut: bool

    @property
    def segments(self) -> int:
        return len({e.seg for e in self.entries})

    @property
    def words(self) -> list:
        return [e.word for e in self.entries]

    @property
    def final_mark(self) -> str:
        """Dấu đứng sau từ cuối của câu như sẽ hiển thị ('' = không có)."""
        mark = self.end_mark or (self.marks[-1] if self.marks else "")
        return mark[-1] if mark and mark[-1] in CAP_MARKS else ""

    def text(self) -> str:
        return render_sentence(self.words, self.marks, self.cases, self.end_mark)


def render_sentence(words, marks, cases, end_mark: str) -> str:
    """Ghép chữ có dấu và chữ hoa của mô hình; chữ cái đầu câu luôn hoa; end_mark (nếu có) thay dấu của từ cuối."""
    parts = []
    last = len(words) - 1
    for i, word in enumerate(words):
        case = cases[i] if i < len(cases) else CASE_LOWER
        text = word.upper() if case == CASE_UPPER else (word[:1].upper() + word[1:] if case == CASE_CAP else word)
        mark = marks[i] if i < len(marks) else ""
        if i == last and end_mark:
            mark = end_mark
        parts.append(text + mark)
    text = " ".join(parts)
    for index, char in enumerate(text):
        if char.isalpha():
            return text[:index] + char.upper() + text[index + 1:]
    return text


def interpolate_position(start: int, end: int, word_lengths: list, index: int, *, upper: bool) -> int:
    """ƯỚC LƯỢNG vị trí (mẫu) đầu hoặc cuối từ `index` của một đoạn ASR [start, end]: nội suy theo số ký tự (từ cách nhau 1 ký tự)."""
    if not word_lengths or end <= start:
        return max(end, start) if upper else start
    index = min(max(index, 0), len(word_lengths) - 1)
    before = sum(word_lengths[:index]) + index
    total = sum(word_lengths) + len(word_lengths) - 1
    chars = before + (word_lengths[index] if upper else 0)
    return start + int((end - start) * chars / max(total, 1))


class SentenceAssembler:
    """Sổ từ của một làn và bốn quy tắc chốt câu của S-024b (nguồn chữ S, xét theo thứ tự):

    1. nghĩa  : một từ đã có >= K từ phía sau mang . ? ! -> chốt từ đầu sổ tới từ đó (lặp cho mọi dấu như vậy);
    2. lặng   : khi VAD báo hết tiếng, chạy mô hình trên cuối sổ: p_end của từ cuối >= theta -> chốt hết; không thì đợi từ mới;
                quá Y_max (tính từ cuối âm thanh có tiếng) không có từ mới -> chốt hết;
    3. độ dài : sổ > N từ -> cắt ở dấu , . ? ! đã ổn định gần cuối nhất, không có thì ở từ ổn định cuối cùng (forced_cut);
    4. xả     : flush -> chốt hết.
    Từ mới huỷ phép kiểm lặng và hẹn Y_max. Mọi phương thức trả danh sách Commit (có thể rỗng) theo thứ tự thời gian.
    """

    def __init__(self, params: AssemblyParams, predict):
        self._p = params
        self._predict = predict          # predict(words: tuple[str, ...]) -> PunctResult
        self.ledger: list = []
        self._consumed: dict = {}
        self._check_t = None
        self._ymax_t = None
        self._res = None
        self._res_words = None
        self._res_base = 0

    # ---- nguồn chữ ----

    def add_partial(self, t: float, seg: int, stable_words: list, ref=None) -> list:
        """Chữ tạm: thêm các từ đã ổn định mà sổ chưa có (không bao giờ sửa hay bớt từ đã vào sổ)."""
        out = self.advance(t)
        present = sum(1 for e in self.ledger if e.seg == seg)
        known = self._consumed.get(seg, 0) + present
        if len(stable_words) > known:
            for local in range(known, len(stable_words)):
                self.ledger.append(LedgerWord(stable_words[local], seg, local, ref))
            self._new_word()
            out += self._run_model_and_rules(t)
        return out

    def add_final(self, t: float, seg: int, words: list, ref=None, *, closed_by_vad: bool = False,
                  silence_start_t: float | None = None, check_t: float | None = None, closed_by_forced_cut: bool = False) -> list:
        """Câu ASR đã chốt: các từ của đoạn còn trong sổ được thay bằng chữ chốt (theo chỉ số), từ thiếu được thêm, từ thừa bị bỏ.
        closed_by_vad: đoạn dứt vì VAD hết tiếng -> hẹn phép kiểm lặng (check_t, mặc định t) và Y_max (silence_start_t + Y_max)."""
        out = self.advance(t)
        consumed = self._consumed.get(seg, 0)
        mine = [e for e in self.ledger if e.seg == seg]
        keep = []
        for k, entry in enumerate(mine):
            local = consumed + k
            if local < len(words):
                entry.word, entry.local, entry.ref = words[local], local, ref
                keep.append(entry)
        if len(keep) != len(mine):
            drop = {id(e) for e in mine} - {id(e) for e in keep}
            self.ledger[:] = [e for e in self.ledger if id(e) not in drop]
        added = 0
        for local in range(consumed + len(keep), len(words)):
            self.ledger.append(LedgerWord(words[local], seg, local, ref))
            added += 1
        if words:
            if added:
                self._new_word()
            out += self._run_model_and_rules(t)
        if closed_by_vad and self.ledger:
            start = t if silence_start_t is None else silence_start_t
            self._check_t = max(check_t if check_t is not None else start, t)
            self._ymax_t = max(start + self._p.pause_max_ms, t)
            out += self.advance(t)
        elif closed_by_forced_cut and self._p.forced_cut_confirm and self.ledger:
            # V2: người nói vẫn đang nói -> chỉ phép kiểm có mô hình xác nhận, KHÔNG hẹn Y_max
            self._check_t = t
            self._ymax_t = None
            out += self.advance(t)
        return out

    def known(self, seg: int) -> int:
        """Số từ của đoạn ASR `seg` đã vào sổ (còn trong sổ hoặc đã chốt)."""
        return self._consumed.get(seg, 0) + sum(1 for e in self.ledger if e.seg == seg)

    def advance(self, t: float) -> list:
        """Cho phép kiểm lặng và Y_max đã đến hạn (<= t) chạy."""
        out = []
        while True:
            tc, ty = self._check_t, self._ymax_t
            due_c = tc is not None and tc <= t
            due_y = ty is not None and ty <= t
            if not (due_c or due_y):
                return out
            if due_c and (not due_y or tc <= ty):
                self._check_t = None
                if not self.ledger:
                    self._ymax_t = None
                    continue
                result, _ = self._run_on_window()
                if result.p_end[-1] >= self._p.confirm_prob:
                    out.append(self._commit(len(self.ledger), tc, REASON_PAUSE, confirm=True))
                    self._ymax_t = None
            else:
                self._ymax_t = None
                if self.ledger:
                    self._run_on_window()
                    out.append(self._commit(len(self.ledger), ty, REASON_PAUSE, confirm=False))

    def flush(self, t: float) -> list:
        """Xả: chốt hết sổ (đóng làn, kết thúc nhận dạng)."""
        out = self.advance(t)
        self._check_t = self._ymax_t = None
        if self.ledger:
            self._run_on_window()
            out.append(self._commit(len(self.ledger), t, REASON_FLUSH, confirm=False))
        return out

    # ---- nội bộ ----

    def _new_word(self) -> None:
        self._check_t = None
        self._ymax_t = None

    def _run_on_window(self):
        window = self.ledger[-self._p.window_words:]
        words = tuple(e.word for e in window)
        if self._res is None or self._res_words != words:
            self._res = self._predict(words)
            self._res_words = words
        self._res_base = len(self.ledger) - len(window)
        return self._res, self._res_base

    def _commit(self, n: int, t: float, reason: str, *, confirm: bool, forced: bool = False, lookahead: int = 0) -> Commit:
        n = min(n, len(self.ledger))
        res = self._res
        chunk = self.ledger[:n]
        marks, cases = [], []
        for i in range(n):
            mi = i - self._res_base
            known = res is not None and 0 <= mi < len(res.marks)
            marks.append(res.marks[mi] if known else "")
            cases.append(res.cases[mi] if known else CASE_LOWER)
        end_mark = ""
        last_mi = n - 1 - self._res_base
        if confirm and res is not None and 0 <= last_mi < len(res.marks) and (not marks[-1] or marks[-1][-1] not in SENTENCE_MARKS):
            end_mark = res.sent_marks[last_mi]
        del self.ledger[:n]
        self._res_base -= n
        for e in chunk:
            self._consumed[e.seg] = self._consumed.get(e.seg, 0) + 1
        return Commit(tuple(chunk), tuple(marks), tuple(cases), end_mark, reason, t, lookahead, forced)

    def _run_model_and_rules(self, t: float) -> list:
        out = []
        if not self.ledger:
            return out
        result, base = self._run_on_window()
        window_len = len(result.marks)
        limit = window_len - 1 - self._p.min_lookahead
        ends = [base + i for i in range(0, min(window_len, limit + 1)) if result.marks[i] and result.marks[i][-1] in SENTENCE_MARKS]
        previous = -1
        for end in ends:
            n = end - previous
            if self._p.min_meaning_words and n < self._p.min_meaning_words:
                continue  # V4: câu quá ngắn cho quy tắc nghĩa; các từ ở lại sổ và nhập vào câu sau (lặng, V2, độ dài, xả vẫn chốt)
            out.append(self._commit(n, t, REASON_MODEL, confirm=False, lookahead=len(self.ledger) - n))
            previous = end
        while len(self.ledger) > self._p.max_words:
            limit_l = len(self.ledger) - 1 - self._p.min_lookahead
            if limit_l < 0:
                break
            cut, forced = None, False
            for idx in range(limit_l, -1, -1):
                mi = idx - self._res_base
                if 0 <= mi < window_len and result.marks[mi] and result.marks[mi][-1] in CAP_MARKS:
                    cut = idx
                    break
            if cut is None:
                cut, forced = limit_l, True
            out.append(self._commit(cut + 1, t, REASON_CAP, confirm=False, forced=forced, lookahead=len(self.ledger) - (cut + 1)))
        return out
