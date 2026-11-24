from __future__ import annotations

import re
import sys
import traceback

from .adapters import OnnxPunctuator, SileroVad, SherpaOfflineTransducer, SystemClock
from .entities import (
    AUDIO_CHUNK_KEYS,
    COMMIT_MODES,
    DIRECTION_KEYS,
    ENGINE_TYPES,
    LANE_GATE_KEYS,
    PACK_KINDS,
    PACK_RUNTIME_INFO_KEYS,
    RECOGNITION_BEGIN_KEYS,
    RECOGNITION_END_KEYS,
    SESSION_TUNING_KEYS,
    Direction,
    LaneGate,
    PackInvalid,
    PackRuntimeInfo,
    RecognitionBegin,
    RecognitionConflict,
    RecognitionNotFound,
    RecognizeSpeechConfig,
    SessionTuning,
)
from .services import RecognizeSpeechService

ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_PACK_INVALID = "ERR_PACK_INVALID"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _exact_keys(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


class RecognizeSpeechRouter:
    """Khuôn Routers của plan E-004: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân)."""

    def __init__(self, config: RecognizeSpeechConfig, event_log, partial_sink, final_sink, failure_sink, *,
                 model_factory=None, vad_factory=None, clock=None, punct_factory=None):
        self._config = config
        self._session_pattern = re.compile(config.session_id_pattern)
        self._service = RecognizeSpeechService(
            config, event_log, partial_sink, final_sink, failure_sink,
            model_factory or SherpaOfflineTransducer.load, vad_factory or SileroVad.create, clock or SystemClock(),
            punct_factory or OnnxPunctuator.load_checked,
        )

    # segment_id (hợp đồng 2.0.0, làm rõ 05/11): duy nhất trong cả phiên, mọi làn chung MỘT bộ đếm do workflow này giữ cho cả phiên.

    # address: "begin_recognition"
    def begin_recognition(self, payload: dict) -> tuple[int, dict | None]:
        request = self._parse_begin(payload)
        try:
            self._service.begin(request)
        except RecognitionConflict as exc:
            return _error(409, ERR_CONFLICT, "a recognition is already active", str(exc))
        except PackInvalid as exc:
            return _error(422, ERR_PACK_INVALID, "pack cannot be used for recognition", exc.details)
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    # address: "accept_audio_chunk"
    def accept_audio(self, payload: dict) -> tuple[int, dict | None]:
        session_id, seq, stream_ms, pcm = self._parse_chunk(payload)
        try:
            self._service.accept(session_id, seq, stream_ms, pcm)
        except RecognitionConflict as exc:
            return _error(409, ERR_CONFLICT, "audio chunk not accepted", str(exc))
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    # address: "end_recognition"
    def end_recognition(self, payload: dict) -> tuple[int, dict | None]:
        _exact_keys(payload, RECOGNITION_END_KEYS, "recognition_end")
        if not isinstance(payload["session_id"], str):
            raise ValueError("session_id must be a string")
        lane_id = self._lane_id(payload["lane_id"])
        try:
            self._service.end(payload["session_id"], lane_id)
        except RecognitionNotFound as exc:
            return _error(404, ERR_NOT_FOUND, "no such recognition", str(exc))
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    # address: "set_lane_gate"
    def set_lane_gate(self, payload: dict) -> tuple[int, dict | None]:
        _exact_keys(payload, LANE_GATE_KEYS, "lane_gate")
        session_id = self._session_id(payload["session_id"])
        active = payload["active_lane_id"]
        gate = LaneGate(session_id, None if active is None else self._lane_id(active))
        try:
            self._service.set_gate(gate)
        except RecognitionNotFound as exc:
            return _error(404, ERR_NOT_FOUND, "no such session or lane", str(exc))
        except RecognitionConflict as exc:
            return _error(409, ERR_CONFLICT, "lane gate not accepted", str(exc))
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)

    @staticmethod
    def _lane_id(value) -> int:
        if not _is_int(value) or value < 1:
            raise ValueError("lane_id must be an integer >= 1")
        return value

    def _session_id(self, value) -> str:
        if not isinstance(value, str) or not self._session_pattern.fullmatch(value):
            raise ValueError("session_id does not match formats.id")
        return value

    def _parse_chunk(self, payload: dict) -> tuple[str, int, int, bytes]:
        _exact_keys(payload, AUDIO_CHUNK_KEYS, "audio_chunk")
        session_id = self._session_id(payload["session_id"])
        seq, stream_ms, pcm = payload["seq"], payload["stream_ms"], payload["pcm"]
        if not _is_int(seq) or seq < 0:
            raise ValueError("seq must be an integer >= 0")
        if not _is_int(stream_ms) or stream_ms < 0:
            raise ValueError("stream_ms must be an integer >= 0")
        if not isinstance(pcm, bytes) or len(pcm) != self._config.chunk_bytes:
            raise ValueError(f"pcm must be bytes of length {self._config.chunk_bytes}")
        return session_id, seq, stream_ms, pcm

    def _parse_begin(self, payload: dict) -> RecognitionBegin:
        _exact_keys(payload, RECOGNITION_BEGIN_KEYS, "recognition_begin")
        session_id = self._session_id(payload["session_id"])
        lane_id = self._lane_id(payload["lane_id"])
        if not isinstance(payload["language"], str) or not payload["language"]:
            raise ValueError("language must be a non-empty string")
        if not isinstance(payload["log_text"], bool):
            raise ValueError("log_text must be a boolean")
        return RecognitionBegin(
            session_id=session_id,
            lane_id=lane_id,
            language=payload["language"],
            vad_pack=self._parse_pack(payload["vad_pack"], "vad_pack"),
            asr_pack=self._parse_pack(payload["asr_pack"], "asr_pack"),
            punct_pack=None if payload["punct_pack"] is None else self._parse_pack(payload["punct_pack"], "punct_pack"),
            tuning=self._parse_tuning(payload["tuning"]),
            log_text=payload["log_text"],
        )

    @staticmethod
    def _parse_tuning(value) -> SessionTuning:
        _exact_keys(value, SESSION_TUNING_KEYS, "tuning")
        for key in ("asr_threads", "mt_threads", "partial_interval_min_ms", "partial_interval_max_ms"):
            if not _is_int(value[key]):
                raise ValueError(f"tuning.{key} must be an integer")
        if not isinstance(value["partials_enabled"], bool):
            raise ValueError("tuning.partials_enabled must be a boolean")
        return SessionTuning(**value)

    @staticmethod
    def _parse_pack(value, what: str) -> PackRuntimeInfo:
        _exact_keys(value, PACK_RUNTIME_INFO_KEYS, what)
        for key in ("pack_id", "version", "files_dir"):
            if not isinstance(value[key], str):
                raise ValueError(f"{what}.{key} must be a string")
        if value["kind"] not in PACK_KINDS:
            raise ValueError(f"{what}.kind is not a pack_kind")
        if value["engine_type"] not in ENGINE_TYPES:
            raise ValueError(f"{what}.engine_type is not an engine_type")
        if value["commit_mode"] is not None and value["commit_mode"] not in COMMIT_MODES:
            raise ValueError(f"{what}.commit_mode is not a commit_mode")
        if not isinstance(value["needs_punctuation"], bool):
            raise ValueError(f"{what}.needs_punctuation must be a boolean")
        if not _is_int(value["recommended_threads"]):
            raise ValueError(f"{what}.recommended_threads must be an integer")
        if value["glossary_file"] is not None and not isinstance(value["glossary_file"], str):
            raise ValueError(f"{what}.glossary_file must be a string or null")
        if not _is_str_list(value["languages"]):
            raise ValueError(f"{what}.languages must be a list of strings")
        directions = value["directions"]
        if not isinstance(directions, list):
            raise ValueError(f"{what}.directions must be a list")
        for item in directions:
            _exact_keys(item, DIRECTION_KEYS, f"{what}.directions item")
            if not (isinstance(item["source_lang"], str) and isinstance(item["target_lang"], str)):
                raise ValueError(f"{what}.directions item languages must be strings")
        return PackRuntimeInfo(
            pack_id=value["pack_id"], version=value["version"], kind=value["kind"], engine_type=value["engine_type"],
            directions=tuple(Direction(**d) for d in directions), languages=tuple(value["languages"]),
            commit_mode=value["commit_mode"], needs_punctuation=value["needs_punctuation"],
            recommended_threads=value["recommended_threads"], files_dir=value["files_dir"],
            glossary_file=value["glossary_file"],
        )
