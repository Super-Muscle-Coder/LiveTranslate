from __future__ import annotations

import json
import os
import time
import tomllib
from pathlib import Path

import numpy as np

from .entities import (
    ENGINE_SILERO_VAD,
    SENTENCE_MARKS,
    PackInvalid,
    PackRuntimeInfo,
    PunctResult,
    RecognizeSpeechConfig,
)

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
# model_type="" bắt sherpa-onnx tự nhận loại mô hình từ metadata. Mặc định của thư viện là 'transducer',
# làm mô hình NeMo hủy cả tiến trình ở C++ (không bắt được). Không bao giờ bỏ đối số này.
AUTO_MODEL_TYPE = ""
# Vai trò tệp của mô hình transducer, nhận biết theo phần tên (stem) trong pack_file_layouts.
TRANSDUCER_ROLES = ("encoder", "decoder", "joiner", "tokens")
# E-031: cửa sổ từ chạy thử một lần khi nạp gói punct (lỗi lần chạy đầu lộ ra lúc begin).
PUNCT_WARMUP_WORDS = ("hello", "world")


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ đơn điệu (quy ước 7)."""

    def now(self) -> float:
        return time.monotonic()


def _sherpa_onnx():
    # Import lười: test không cần mô hình vẫn chạy được, và thiếu thư viện không làm sập việc import module.
    import sherpa_onnx

    return sherpa_onnx


def _role_paths(files_dir: str, required_files: list[str], roles: tuple[str, ...]) -> dict[str, str]:
    paths = {}
    for role in roles:
        match = next((name for name in required_files if Path(name).stem == role), None)
        if match is None:
            raise PackInvalid(f"layout has no {role} file")
        paths[role] = os.path.join(files_dir, match)
    return paths


class SherpaOfflineTransducer:
    """Bộ nhận dạng theo đoạn: decode(mẫu float32 16 kHz) -> chữ thô của mô hình."""

    def __init__(self, recognizer, sample_rate_hz: int):
        self._recognizer = recognizer
        self._sample_rate_hz = sample_rate_hz

    @classmethod
    def load(cls, pack: PackRuntimeInfo, required_files: list[str], num_threads: int,
             config: RecognizeSpeechConfig) -> "SherpaOfflineTransducer":
        paths = _role_paths(pack.files_dir, required_files, TRANSDUCER_ROLES)
        recognizer = _sherpa_onnx().OfflineRecognizer.from_transducer(
            encoder=paths["encoder"],
            decoder=paths["decoder"],
            joiner=paths["joiner"],
            tokens=paths["tokens"],
            num_threads=num_threads,
            sample_rate=config.sample_rate_hz,
            decoding_method=config.decoding_method,
            model_type=AUTO_MODEL_TYPE,
        )
        return cls(recognizer, config.sample_rate_hz)

    def decode(self, samples: np.ndarray) -> str:
        stream = self._recognizer.create_stream()
        stream.accept_waveform(self._sample_rate_hz, samples)
        self._recognizer.decode_stream(stream)
        return stream.result.text


class SileroVad:
    """Bọc VoiceActivityDetector của sherpa-onnx; vị trí là chỉ số mẫu tính từ mẫu đầu tiên được đưa vào."""

    def __init__(self, detector):
        self._detector = detector

    @classmethod
    def create(cls, pack: PackRuntimeInfo, required_files: list[str], config: RecognizeSpeechConfig) -> "SileroVad":
        if pack.engine_type != ENGINE_SILERO_VAD:
            raise PackInvalid("engine_type not supported by this engine")
        model = os.path.join(pack.files_dir, required_files[0])
        sherpa = _sherpa_onnx()
        silero = sherpa.SileroVadModelConfig(
            model=model,
            threshold=config.vad_threshold,
            min_silence_duration=config.vad_min_silence_ms / 1000,
            min_speech_duration=config.vad_min_speech_ms / 1000,
            max_speech_duration=config.vad_max_speech_ms / 1000,
            window_size=config.vad_window_size,
        )
        vad_config = sherpa.VadModelConfig(silero_vad=silero, sample_rate=config.sample_rate_hz, num_threads=config.vad_threads)
        return cls(sherpa.VoiceActivityDetector(vad_config, buffer_size_in_seconds=config.vad_buffer_seconds))

    def accept(self, samples: np.ndarray) -> None:
        self._detector.accept_waveform(samples)

    def is_speech(self) -> bool:
        return bool(self._detector.is_speech_detected())

    def current_start(self) -> int | None:
        start = self._detector.current_segment.start
        return start if start >= 0 else None

    def pop_completed(self) -> list[tuple[int, int]]:
        completed = []
        while not self._detector.empty():
            front = self._detector.front
            completed.append((front.start, front.start + len(front.samples)))
            self._detector.pop()
        return completed

    def flush(self) -> None:
        self._detector.flush()


class OnnxPunctuator:
    """Mô hình dấu câu và chữ hoa (engine_type onnx_token_classifier): phiên onnxruntime (CPU) + tokenizers.

    Nhãn của một từ là nhãn của token cuối từ, dạng '<dấu>|<kiểu chữ>' (config.json của gói). Đầu vào viết thường, token đặc biệt thêm tay.
    Không import torch hay huggingface_hub; tokenizers đọc thẳng tokenizer.json của gói."""

    def __init__(self, session, tokenizer, num_threads: int, id2label: dict | None = None, cls_id: int = 1, sep_id: int = 1):
        self.session = session
        self.tokenizer = tokenizer
        self.num_threads = num_threads
        self._id2label = id2label or {}
        self._cls_id = cls_id
        self._sep_id = sep_id
        self._input_names = [i.name for i in session.get_inputs()] if hasattr(session, "get_inputs") else []
        marks = [self._id2label[i].split("|")[0] for i in range(len(self._id2label))]
        self._cases = [self._id2label[i].split("|")[1] if "|" in self._id2label[i] else "lower" for i in range(len(self._id2label))]
        self._marks = ["" if m == "0" else m for m in marks]
        self._sent_mask = np.array([m in tuple(SENTENCE_MARKS) for m in self._marks], dtype=bool)
        self._sent_columns = {mark: np.array([m == mark for m in self._marks], dtype=bool) for mark in SENTENCE_MARKS}

    @classmethod
    def load(cls, pack: PackRuntimeInfo, required_files: list[str], num_threads: int,
             config: RecognizeSpeechConfig) -> "OnnxPunctuator":
        paths = {}
        for role in ("model", "tokenizer", "config"):
            match = next((name for name in required_files if Path(name).stem == role), None)
            if match is None:
                raise PackInvalid(f"layout has no {role} file")
            paths[role] = os.path.join(pack.files_dir, match)
        import onnxruntime
        import tokenizers

        with open(paths["config"], "rb") as f:
            model_config = json.load(f)
        id2label = {int(k): v for k, v in model_config["id2label"].items()}
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = num_threads
        options.inter_op_num_threads = 1
        session = onnxruntime.InferenceSession(paths["model"], sess_options=options, providers=["CPUExecutionProvider"])
        cls_id = model_config["cls_token_id"]
        return cls(session, tokenizers.Tokenizer.from_file(paths["tokenizer"]), num_threads, id2label, cls_id,
                   model_config.get("sep_token_id", model_config.get("eos_token_id", cls_id)))

    @classmethod
    def load_checked(cls, pack: PackRuntimeInfo, required_files: list[str], num_threads: int,
                     config: RecognizeSpeechConfig) -> "OnnxPunctuator":
        """E-031: nạp rồi chạy thử một lần (mô hình hỏng lộ ra lúc begin, không lúc đang nói)."""
        model = cls.load(pack, required_files, num_threads, config)
        model.predict(PUNCT_WARMUP_WORDS)
        return model

    def predict(self, words: tuple) -> PunctResult:
        """Dấu, xác suất kết câu và kiểu chữ sau mỗi từ của `words` (từ không có token cuối: không dấu, chữ thường, p = 0)."""
        text = " ".join(words)
        encoding = self.tokenizer.encode(text, add_special_tokens=False)
        ids = [self._cls_id] + list(encoding.ids) + [self._sep_id]
        feeds = {"input_ids": np.array([ids], dtype=np.int64)}
        if "attention_mask" in self._input_names:
            feeds["attention_mask"] = np.ones((1, len(ids)), dtype=np.int64)
        logits = self.session.run(None, feeds)[0][0, 1:-1].astype(np.float64)
        shifted = logits - logits.max(-1, keepdims=True)
        prob = np.exp(shifted)
        prob /= prob.sum(-1, keepdims=True)
        predicted = logits.argmax(-1)
        p_sent = prob[:, self._sent_mask].sum(-1)
        best_sent = [max(SENTENCE_MARKS, key=lambda m: float(prob[i, self._sent_columns[m]].sum())) for i in range(len(prob))]
        ends, position = [], 0
        for word in words:
            position += len(word)
            ends.append(position)
            position += 1
        at_end = {}
        for (begin, finish), label, p, best in zip(encoding.offsets, predicted, p_sent, best_sent):
            if finish > begin:
                at_end[finish] = (self._marks[int(label)], self._cases[int(label)], float(p), best)
        marks, p_end, cases, sent_marks = [], [], [], []
        for finish in ends:
            mark, case, p, best = at_end.get(finish, ("", "lower", 0.0, "."))
            marks.append(mark)
            cases.append(case)
            p_end.append(p)
            sent_marks.append(best)
        return PunctResult(tuple(marks), tuple(p_end), tuple(cases), tuple(sent_marks))


def missing_files(files_dir: str, required_files: list[str]) -> list[str]:
    """Tên các tệp bắt buộc chưa có trong thư mục gói (chỉ tên tệp, không đường dẫn đầy đủ)."""
    return [name for name in required_files if not os.path.isfile(os.path.join(files_dir, name))]
