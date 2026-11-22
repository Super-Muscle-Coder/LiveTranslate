"""Bản giả và dụng cụ chung cho test recognize_speech: không cần mô hình thật."""
from __future__ import annotations

import threading
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from workflows.recognize_speech.adapters import read_workflow_configs
from workflows.recognize_speech.entities import RecognizeSpeechConfig
from workflows.recognize_speech.routers import RecognizeSpeechRouter

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_ID = "s20261020T095300-a1b2"
SPM = 16  # mẫu mỗi mili-giây
CHUNK_SAMPLES = 480
CHUNK_MS = 30


def shared_toml() -> dict:
    with open(ENGINE_DIR / "configs" / "shared_values.toml", "rb") as f:
        return tomllib.load(f)


def make_config(**overrides) -> RecognizeSpeechConfig:
    shared = shared_toml()
    internal = {**read_workflow_configs(), **overrides}
    return RecognizeSpeechConfig.from_values(shared["audio_pcm_format"], shared["pack_file_layouts"], internal)


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class FakeEventLog:
    def __init__(self):
        self.events: list[dict] = []
        self._lock = threading.Lock()

    def emit(self, stage, event, **fields):
        with self._lock:
            self.events.append({"stage": stage, "event": event, **fields})

    def of(self, event: str) -> list[dict]:
        with self._lock:
            return [e for e in self.events if e["event"] == event]


class FakeModel:
    """Mô hình giả: chữ theo độ dài đoạn, đếm lần gọi, ghi luồng gọi, có thể chậm/ném lỗi/chặn."""

    def __init__(self, clock: FakeClock | None = None, delay_s: float = 0.0, text_fn=None, fail_on_call: int | None = None,
                 gate: threading.Event | None = None):
        self.clock = clock
        self.delay_s = delay_s
        self.text_fn = text_fn or (lambda seconds, n: " ".join(["TIẾNG"] * max(1, int(seconds))))
        self.fail_on_call = fail_on_call
        self.gate = gate
        self.calls: list[tuple[str, int]] = []
        self.lengths: list[int] = []
        self._lock = threading.Lock()

    def decode(self, samples: np.ndarray) -> str:
        if self.gate is not None:
            self.gate.wait(5)
        with self._lock:
            self.calls.append((threading.current_thread().name, len(samples)))
            self.lengths.append(len(samples))
            n = len(self.calls)
        if self.clock is not None and self.delay_s:
            self.clock.advance(self.delay_s)
        if self.fail_on_call is not None and n == self.fail_on_call:
            raise RuntimeError("decode exploded")
        return self.text_fn(len(samples) / 16000, n)


class FakePunct:
    """Mô hình dấu câu giả, tất định: `ends` = {từ: (dấu, p_end)} (từ không có trong bảng: không dấu, p_end 0); `upper` = tập từ có chữ hoa; ghi lại mọi lần gọi."""

    def __init__(self, ends: dict | None = None, upper=(), delay_s: float = 0.0, clock=None, fail_on_call: int | None = None):
        self.ends = dict(ends or {})
        self.upper = set(upper)
        self.delay_s = delay_s
        self.clock = clock
        self.fail_on_call = fail_on_call
        self.calls: list[tuple] = []
        self._lock = threading.Lock()

    def predict(self, words):
        with self._lock:
            self.calls.append(tuple(words))
            n = len(self.calls)
        if self.clock is not None and self.delay_s:
            self.clock.advance(self.delay_s)
        if self.fail_on_call is not None and n == self.fail_on_call:
            raise RuntimeError("punct exploded")
        from workflows.recognize_speech.entities import PunctResult  # import lười: giữ rs_support chạy được trên cây 4.0.x (tạo golden)

        marks = tuple(self.ends.get(w, ("", 0.0))[0] for w in words)
        p_end = tuple(self.ends.get(w, ("", 0.0))[1] for w in words)
        cases = tuple("Cap" if w in self.upper else "lower" for w in words)
        sent = tuple(m if m and m in ".?!" else "." for m in marks)
        return PunctResult(marks, p_end, cases, sent)


class FakeVad:
    """VAD giả theo kịch bản: nói từ a đến b (ms). Báo 'đang nói' sau onset_ms, báo xong sau silence_ms im lặng."""

    def __init__(self, script: list[tuple[int, int]], onset_ms: int = 300, silence_ms: int = 450):
        self.script = list(script)
        self.onset_ms = onset_ms
        self.silence_ms = silence_ms
        self.fed = 0
        self._state = ["idle"] * len(script)
        self._pending: list[tuple[int, int]] = []
        self.flushed = False
        self.gate = None
        self.fail_on_accept = False

    @property
    def fed_ms(self) -> float:
        return self.fed / SPM

    def accept(self, samples: np.ndarray) -> None:
        if self.fail_on_accept:
            raise RuntimeError("vad exploded")
        if self.gate is not None:
            self.gate.wait(5)
        self.fed += len(samples)
        for i, (a, b) in enumerate(self.script):
            if self._state[i] == "idle" and self.fed_ms >= a + self.onset_ms:
                self._state[i] = "speaking"
            if self._state[i] == "speaking" and self.fed_ms >= b + self.silence_ms:
                self._state[i] = "done"
                self._pending.append((a * SPM, b * SPM))

    def is_speech(self) -> bool:
        return "speaking" in self._state

    def current_start(self) -> int | None:
        for i, state in enumerate(self._state):
            if state == "speaking":
                return self.script[i][0] * SPM
        return None

    def pop_completed(self) -> list[tuple[int, int]]:
        out, self._pending = self._pending, []
        return out

    def flush(self) -> None:
        self.flushed = True
        for i, state in enumerate(self._state):
            if state == "speaking":
                a, b = self.script[i]
                self._state[i] = "done"
                self._pending.append((a * SPM, min(b * SPM, self.fed)))


def make_pack_dirs(root: Path) -> tuple[Path, Path]:
    """Hai thư mục gói với đủ tệp bắt buộc theo pack_file_layouts (nội dung giả)."""
    layouts = shared_toml()["pack_file_layouts"]
    vad_dir, asr_dir = root / "vad_pack", root / "asr_pack"
    for directory, engine_type in ((vad_dir, "silero_vad"), (asr_dir, "sherpa_offline_transducer")):
        directory.mkdir(parents=True, exist_ok=True)
        for name in layouts[engine_type]["required_files"]:
            (directory / name).write_bytes(b"x")
    return vad_dir, asr_dir


def pack_info(files_dir, *, kind, engine_type, commit_mode=None, needs_punctuation=False, languages=("vi",),
              pack_id="pack", version="1") -> dict:
    return {
        "pack_id": pack_id, "version": version, "kind": kind, "engine_type": engine_type,
        "directions": [], "languages": list(languages), "commit_mode": commit_mode,
        "needs_punctuation": needs_punctuation, "recommended_threads": 2, "files_dir": str(files_dir),
        "glossary_file": None,
    }


def make_punct_dir(root: Path, files: tuple[str, ...] | None = None) -> Path:
    """Thư mục gói dấu câu với đủ tệp bắt buộc của onnx_token_classifier (nội dung giả); files để bớt/thêm tệp."""
    directory = root / "punct_pack"
    directory.mkdir(parents=True, exist_ok=True)
    for name in files if files is not None else shared_toml()["pack_file_layouts"]["onnx_token_classifier"]["required_files"]:
        (directory / name).write_bytes(b"x")
    return directory


def begin_payload(root: Path, *, language="vi", needs_punctuation=False, commit_mode="segment_redecode",
                  partials=True, pmin=300, pmax=800, log_text=False, asr_threads=2, session_id=SESSION_ID, lane_id=1,
                  punct=None) -> dict:
    """punct: None -> punct_pack null; dict -> ghi đè trường của pack_runtime_info của gói punct (languages mặc định (language,))."""
    vad_dir, asr_dir = make_pack_dirs(root)
    return {
        "session_id": session_id,
        "lane_id": lane_id,
        "language": language,
        "vad_pack": pack_info(vad_dir, kind="vad", engine_type="silero_vad", pack_id="vad"),
        "asr_pack": pack_info(asr_dir, kind="asr", engine_type="sherpa_offline_transducer", commit_mode=commit_mode,
                              needs_punctuation=needs_punctuation, languages=(language, "xx")),
        "punct_pack": None if punct is None else {**pack_info(make_punct_dir(root), kind="punct", engine_type="onnx_token_classifier",
                                                              languages=(language,), pack_id="punct"), **punct},
        "tuning": {"asr_threads": asr_threads, "mt_threads": 1, "partials_enabled": partials,
                   "partial_interval_min_ms": pmin, "partial_interval_max_ms": pmax},
        "log_text": log_text,
    }


def tone(n_chunks: int, amp: int = 3000) -> np.ndarray:
    t = np.arange(n_chunks * CHUNK_SAMPLES)
    return (amp * np.sin(t * 0.3)).astype(np.int16)


def chunk_payload(seq: int, samples: np.ndarray | None = None, session_id: str = SESSION_ID) -> dict:
    pcm = (samples if samples is not None else np.zeros(CHUNK_SAMPLES, np.int16)).astype("<i2").tobytes()
    return {"session_id": session_id, "seq": seq, "stream_ms": seq * CHUNK_MS, "pcm": pcm}


@dataclass
class Harness:
    tmp_path: Path
    script: list = field(default_factory=list)
    model: FakeModel | None = None
    cfg: dict = field(default_factory=dict)
    onset_ms: int = 300
    silence_ms: int = 450
    punct_model: object = None

    def __post_init__(self):
        self.clock = FakeClock()
        self.log = FakeEventLog()
        self.partials: list[dict] = []
        self.finals: list[dict] = []
        self.failures: list[dict] = []
        self.model = self.model or FakeModel(self.clock)
        if self.model.clock is None:
            self.model.clock = self.clock
        self.vad = FakeVad(self.script, self.onset_ms, self.silence_ms)
        self.model_loads: list[tuple] = []
        self.vad_creations: list[tuple] = []
        self.punct_loads: list[tuple] = []
        self.punct_error: Exception | None = None
        self.punct_model = self.punct_model or FakePunct()
        self.config = make_config(**{"accept_block_timeout_ms": 5000, **self.cfg})
        self.router = RecognizeSpeechRouter(
            self.config, self.log, self.partials.append, self.finals.append, self.failures.append,
            model_factory=self._model_factory, vad_factory=self._vad_factory, clock=self.clock,
            punct_factory=self._punct_factory,
        )

    def _model_factory(self, pack, required_files, num_threads, config):
        self.model_loads.append((pack.pack_id, list(required_files), num_threads))
        return self.model

    def _punct_factory(self, pack, required_files, num_threads, config):
        self.punct_loads.append((pack.pack_id, list(required_files), num_threads))
        if self.punct_error is not None:
            raise self.punct_error
        return self.punct_model

    def _vad_factory(self, pack, required_files, config):
        self.vad_creations.append((pack.pack_id, list(required_files)))
        return self.vad

    def begin(self, **kwargs):
        return self.router.begin_recognition(begin_payload(self.tmp_path, **kwargs))

    def feed(self, samples: np.ndarray, first_seq: int = 0, per_chunk=None) -> int:
        """Đưa mẫu thành khối 30 ms bắt đầu từ first_seq; trả về seq kế tiếp."""
        n = len(samples) // CHUNK_SAMPLES
        for i in range(n):
            code, body = self.router.accept_audio(chunk_payload(first_seq + i, samples[i * CHUNK_SAMPLES:(i + 1) * CHUNK_SAMPLES]))
            assert (code, body) == (200, None), (code, body)
            if per_chunk:
                per_chunk(first_seq + i)
        return first_seq + n

    def end(self, lane_id=1):
        return self.router.end_recognition({"session_id": SESSION_ID, "lane_id": lane_id})

    def cleanup(self):
        try:
            self.end()
        except Exception:
            pass


def wait_for(condition, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.005)
    return condition()


def audio(total_ms: int, tones: list[tuple[int, int]] = (), amp: int = 3000, quiet_chunks: tuple[int, ...] = ()) -> np.ndarray:
    """Âm thanh thử: tổng total_ms (làm tròn lên khối 30 ms), tiếng (sin) trong các khoảng tones, còn lại im lặng.
    quiet_chunks: chỉ số khối bị ép im lặng hoàn toàn (khung năng lượng thấp nhất)."""
    n_chunks = -(-total_ms // CHUNK_MS)
    samples = np.zeros(n_chunks * CHUNK_SAMPLES, np.int16)
    wave = (amp * np.sin(np.arange(len(samples)) * 0.3)).astype(np.int16)
    for a, b in tones:
        samples[a * SPM: b * SPM] = wave[a * SPM: b * SPM]
    for index in quiet_chunks:
        samples[index * CHUNK_SAMPLES:(index + 1) * CHUNK_SAMPLES] = 0
    return samples
