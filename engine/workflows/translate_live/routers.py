from __future__ import annotations

import math
import re
import sys
import traceback

from .adapters import Pipeline, PortFailure, ResultFile, SessionIdSource, SystemClock
from .entities import (
    ADVICE_CODES,
    AUDIO_SOURCE_KEYS,
    CAPTURE_NOTICE_KEYS,
    DIRECTION_KEYS,
    FILE_SESSION_REQUEST_KEYS,
    FINAL_SEGMENT_KEYS,
    LANE_REQUEST_KEYS,
    LANE_SWITCH_REQUEST_KEYS,
    WEB_REPLAY_ORDER_KEYS,
    MACHINE_PROFILE_KEYS,
    MEASUREMENT_KEYS,
    NOTICE_CODES,
    PARTIAL_SEGMENT_KEYS,
    CALIBRATION_REQUEST_KEYS,
    RECOGNITION_FAILURE_KEYS,
    SESSION_REF_KEYS,
    SESSION_REQUEST_KEYS,
    SESSION_TUNING_KEYS,
    MIN_MT_THREADS,
    TEXT_TRANSLATION_ORDER_KEYS,
    TextTranslationOrder,
    SOURCE_FILE,
    SOURCE_MICROPHONE,
    TIER_NAMES,
    TIER_SOURCES,
    AudioSource,
    ClipInvalid,
    LaneNotFound,
    LaneNotReady,
    LaneRequest,
    ClipMissing,
    Direction,
    MachineProfile,
    NotReady,
    RouteInvalid,
    SessionConflict,
    SessionNotFound,
    SessionStartRequest,
    SessionTuning,
    TranslateLiveConfig,
    UiNotConnected,
)
from .services import TranslateLiveService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_READY = "ERR_NOT_READY"
ERR_PACK_MISSING = "ERR_PACK_MISSING"
ERR_PACK_INVALID = "ERR_PACK_INVALID"
ERR_INTERNAL = "ERR_INTERNAL"
START_LABELS = (404, 409, 422, 424)
FILE_LABELS = (404, 422, 424)
CALIBRATION_LABELS = (404, 409, 422)
TEXT_LABELS = (404, 422)
SWITCH_LABELS = (409,)  # recognize_speech từ chối cổng (làn lỗi hoặc đang đóng)


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _exact_keys(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


class OrderParser:
    """Kiểm hình dạng các đơn bắt đầu phiên (session_request, file_session_request, web_replay_order). Router kế thừa; Main dùng
    parse_web_replay_order để kiểm đơn replay-web TRƯỚC khi mở máy chủ."""

    def __init__(self, config: TranslateLiveConfig) -> None:
        self._config = config
        self._language_re = re.compile(config.language_code_pattern)

    @staticmethod
    def _ranged(value, what: str, low: int, high: int) -> None:
        if not _is_int(value) or not low <= value <= high:
            raise ValueError(f"{what} must be an integer between {low} and {high}")

    def _parse_lanes(self, value) -> tuple:
        """session_request.lanes: 1..max_lanes làn, source_lang đôi một khác nhau, target_langs không rỗng và không trùng."""
        if not isinstance(value, list) or not 1 <= len(value) <= self._config.max_lanes:
            raise ValueError(f"lanes must be a list of 1 to {self._config.max_lanes} lane_request")
        lanes = []
        for item in value:
            _exact_keys(item, LANE_REQUEST_KEYS, "lane_request")
            if not isinstance(item["source_lang"], str) or not self._language_re.fullmatch(item["source_lang"]):
                raise ValueError("lane.source_lang is not a language code")
            targets = item["target_langs"]
            if not isinstance(targets, list) or not targets:
                raise ValueError("lane.target_langs must be a non-empty list")
            if any(not isinstance(t, str) or not self._language_re.fullmatch(t) for t in targets):
                raise ValueError("lane.target_langs has a value that is not a language code")
            if len(set(targets)) != len(targets):
                raise ValueError("lane.target_langs must not repeat a language")
            lanes.append(LaneRequest(item["source_lang"], tuple(targets)))
        if len({lane.source_lang for lane in lanes}) != len(lanes):
            raise ValueError("lanes must have pairwise different source_lang")
        return tuple(lanes)

    def _parse_direction(self, value) -> Direction:
        _exact_keys(value, DIRECTION_KEYS, "direction")
        for key in DIRECTION_KEYS:
            if not isinstance(value[key], str) or not self._language_re.fullmatch(value[key]):
                raise ValueError(f"direction.{key} is not a language code")
        return Direction(value["source_lang"], value["target_lang"])

    @staticmethod
    def _parse_source(value) -> AudioSource:
        _exact_keys(value, AUDIO_SOURCE_KEYS, "source")
        for key in ("device_name", "host_api", "file_path"):
            if value[key] is not None and not isinstance(value[key], str):
                raise ValueError(f"source.{key} must be a string or null")
        factor = value["realtime_factor"]
        if not _is_number(factor):
            raise ValueError("source.realtime_factor must be a number")
        if value["kind"] == SOURCE_MICROPHONE:
            if value["file_path"] is not None or factor != 1.0:
                raise ValueError("a microphone source needs file_path null and realtime_factor 1.0")
        elif value["kind"] == SOURCE_FILE:
            if not value["file_path"]:
                raise ValueError("a file source needs a non-empty file_path")
            if value["device_name"] is not None or value["host_api"] is not None:
                raise ValueError("a file source needs device_name and host_api null")
            if not math.isfinite(factor) or factor <= 0:
                raise ValueError("a file source needs a finite realtime_factor > 0")
        else:
            raise ValueError("source.kind must be 'microphone' or 'file'")
        return AudioSource(**value)

    @staticmethod
    def _parse_tuning(value) -> SessionTuning:
        _exact_keys(value, SESSION_TUNING_KEYS, "tuning")
        for key in ("asr_threads", "mt_threads", "partial_interval_min_ms", "partial_interval_max_ms"):
            if not _is_int(value[key]):
                raise ValueError(f"tuning.{key} must be an integer")
        if not isinstance(value["partials_enabled"], bool):
            raise ValueError("tuning.partials_enabled must be a boolean")
        return SessionTuning(**value)

    def _parse_session_request(self, payload, keys: tuple) -> SessionStartRequest:
        _exact_keys(payload, keys, "session request")
        if not isinstance(payload["log_text"], bool):
            raise ValueError("log_text must be a boolean")
        tuning = self._parse_tuning(payload["tuning"]) if "tuning" in keys else None
        if "lanes" in keys:
            lanes = self._parse_lanes(payload["lanes"])
        else:  # file_session_request giữ direction (hợp đồng 2.0.0): engine dựng một làn từ đó
            direction = self._parse_direction(payload["direction"])
            lanes = (LaneRequest(direction.source_lang, (direction.target_lang,)),)
        return SessionStartRequest(source=self._parse_source(payload["source"]), lanes=lanes, log_text=payload["log_text"], tuning=tuning)

    def _parse_web_replay_order(self, payload) -> tuple:
        """-> (SessionStartRequest, ui_wait_ms, ui_linger_ms). ValueError nếu sai hình dạng, kiểu hay miền."""
        _exact_keys(payload, WEB_REPLAY_ORDER_KEYS, "web_replay_order")
        request = self._parse_session_request(payload["session"], FILE_SESSION_REQUEST_KEYS)
        if request.source.kind != SOURCE_FILE:
            raise ValueError("source.kind must be 'file' for a file session")
        config = self._config
        self._ranged(payload["ui_wait_ms"], "ui_wait_ms", config.ui_wait_ms_min, config.ui_wait_ms_max)
        self._ranged(payload["ui_linger_ms"], "ui_linger_ms", config.ui_linger_ms_min, config.ui_linger_ms_max)
        return request, payload["ui_wait_ms"], payload["ui_linger_ms"]


def parse_web_replay_order(config: TranslateLiveConfig, payload) -> tuple:
    """Kiểm đơn replay-web ngoài Router (Main gọi trước khi dựng máy chủ). Cùng luật với run_web_file_session."""
    return OrderParser(config)._parse_web_replay_order(payload)


class TranslateLiveRouter(OrderParser):
    """Khuôn Routers của plan E-006: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân).

    ports (PipelinePorts hoặc đối tượng cùng thuộc tính) do Main trao: các lối vào Routers của workflow khác.
    """

    def __init__(self, config: TranslateLiveConfig, event_log, ports, *, clock=None, id_source=None, clips=None, results=None) -> None:
        super().__init__(config)
        self._results = results or ResultFile()
        self._session_re = re.compile(config.session_id_pattern)
        clock = clock or SystemClock()
        self._service = TranslateLiveService(
            config, event_log, Pipeline(ports), clock, id_source or SessionIdSource(clock), clips, self._results,
        )

    # address: "GET /session/current"
    def get_session_state(self) -> tuple[int, dict]:
        return 200, self._service.get_state()

    # address: "POST /session/start"
    def start_session(self, payload: dict) -> tuple[int, dict]:
        try:
            request = self._parse_session_request(payload, SESSION_REQUEST_KEYS)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.start(request)
        except NotReady:
            return _error(503, ERR_NOT_READY, "no machine profile; assess the machine first")
        except SessionConflict as exc:
            return _error(409, ERR_CONFLICT, "a session is already active", str(exc))
        except Exception as exc:
            return self._failure(exc, START_LABELS)

    # address: "POST /session/stop"
    def stop_session(self, payload: dict) -> tuple[int, dict]:
        try:
            _exact_keys(payload, SESSION_REF_KEYS, "session_ref")
            if not isinstance(payload["session_id"], str) or not self._session_re.fullmatch(payload["session_id"]):
                raise ValueError("session_id does not match formats.id")
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.stop(payload["session_id"])
        except SessionNotFound as exc:
            return _error(404, ERR_NOT_FOUND, "no such session", str(exc))
        except Exception as exc:
            return self._failure(exc, ())

    # address: "POST /session/lane"
    def set_active_lane(self, payload: dict) -> tuple[int, dict]:
        try:
            _exact_keys(payload, LANE_SWITCH_REQUEST_KEYS, "lane_switch_request")
            self._session_id(payload["session_id"])
            lane_id = payload["lane_id"]
            if lane_id is not None and (not _is_int(lane_id) or lane_id < 1):
                raise ValueError("lane_id must be an integer >= 1 or null")
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.set_active_lane(payload["session_id"], lane_id)
        except (SessionNotFound, LaneNotFound) as exc:
            return _error(404, ERR_NOT_FOUND, "no such session or lane", str(exc))
        except (SessionConflict, LaneNotReady) as exc:
            return _error(409, ERR_CONFLICT, "the lane cannot be selected now", str(exc))
        except Exception as exc:
            return self._failure(exc, SWITCH_LABELS)

    # address: "engine replay"
    def run_file_session(self, payload: dict) -> tuple[int, dict]:
        try:
            request = self._parse_session_request(payload, FILE_SESSION_REQUEST_KEYS)
            if request.source.kind != SOURCE_FILE:
                raise ValueError("source.kind must be 'file' for a file session")
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.run_file(request)
        except SessionConflict as exc:
            raise ValueError("a session is already active") from exc
        except Exception as exc:
            return self._failure(exc, FILE_LABELS)

    # address: "engine replay-web"
    def run_web_file_session(self, payload: dict) -> tuple[int, dict]:
        try:
            request, ui_wait_ms, ui_linger_ms = self._parse_web_replay_order(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.run_web_file(request, ui_wait_ms, ui_linger_ms)
        except SessionConflict as exc:
            raise ValueError("a session is already active") from exc
        except UiNotConnected as exc:
            return _error(503, ERR_NOT_READY, "no UI connected", str(exc))
        except Exception as exc:
            return self._failure(exc, FILE_LABELS)

    # address: "engine translate-text"
    def run_text_translation(self, payload: dict) -> tuple[int, dict]:
        try:
            order = self._parse_text_order(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        try:
            return 200, self._service.run_text(order)
        except Exception as exc:
            return self._failure(exc, TEXT_LABELS)

    def _parse_text_order(self, payload) -> TextTranslationOrder:
        _exact_keys(payload, TEXT_TRANSLATION_ORDER_KEYS, "text_translation_order")
        direction = self._parse_direction(payload["direction"])
        if direction.source_lang == direction.target_lang:
            raise ValueError("direction needs two different languages to translate text")
        threads = payload["mt_threads"]
        if not _is_int(threads) or threads < MIN_MT_THREADS:
            raise ValueError(f"mt_threads must be an integer >= {MIN_MT_THREADS}")
        sentences = payload["sentences"]
        if not isinstance(sentences, list) or not sentences:
            raise ValueError("sentences must be a non-empty list")
        if any(not isinstance(s, str) or not s.strip() for s in sentences):
            raise ValueError("every sentence must be a non-blank string")
        problem = self._results.problem_with(payload["output_path"])
        if problem is not None:
            raise ValueError(problem)
        return TextTranslationOrder(direction, threads, tuple(sentences), payload["output_path"])

    # address: "get_packs_in_use"
    def get_packs_in_use(self) -> tuple[int, dict]:
        return 200, self._service.get_packs_in_use()

    # address: "run_calibration"
    def run_calibration(self, payload: dict) -> tuple[int, dict]:
        try:
            _exact_keys(payload, CALIBRATION_REQUEST_KEYS, "calibration_request")
            tuning = self._parse_tuning(payload["tuning"])
        except ValueError as exc:
            raise ValueError(f"invalid calibration_request: {exc}") from exc
        try:
            return 200, self._service.run_calibration(tuning)
        except SessionConflict as exc:
            return _error(409, ERR_CONFLICT, "a session or a calibration is already active", str(exc))
        except ClipMissing as exc:
            return _error(404, ERR_PACK_MISSING, "calibration clip is missing", str(exc))
        except ClipInvalid as exc:
            return _error(422, ERR_PACK_INVALID, "calibration clip is not usable", str(exc))
        except Exception as exc:
            return self._failure(exc, CALIBRATION_LABELS)

    # address: "apply_machine_profile"
    def apply_profile(self, payload: dict) -> tuple[int, None]:
        try:
            profile = self._parse_profile(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, str(exc))
        self._service.apply_profile(profile)
        return 200, None

    # address: "on_partial_segment"
    def on_partial_segment(self, payload: dict) -> tuple[int, None]:
        _exact_keys(payload, PARTIAL_SEGMENT_KEYS, "partial_segment")
        self._segment_common(payload)
        if not _is_int(payload["stable_prefix_chars"]) or payload["stable_prefix_chars"] < 0:
            raise ValueError("stable_prefix_chars must be an integer >= 0")
        self._stream_ms(payload["start_stream_ms"], "start_stream_ms")
        if not _is_int(payload["update_index"]) or payload["update_index"] < 1:
            raise ValueError("update_index must be an integer >= 1")
        return self._accepted(self._service.on_partial(payload))

    # address: "on_final_segment"
    def on_final_segment(self, payload: dict) -> tuple[int, None]:
        _exact_keys(payload, FINAL_SEGMENT_KEYS, "final_segment")
        self._segment_common(payload)
        self._stream_ms(payload["start_stream_ms"], "start_stream_ms")
        self._stream_ms(payload["end_stream_ms"], "end_stream_ms")
        if not isinstance(payload["forced_cut"], bool):
            raise ValueError("forced_cut must be a boolean")
        return self._accepted(self._service.on_final(payload))

    # address: "on_capture_notice"
    def on_capture_notice(self, payload: dict) -> tuple[int, None]:
        _exact_keys(payload, CAPTURE_NOTICE_KEYS, "capture_notice")
        self._session_id(payload["session_id"])
        if payload["code"] not in NOTICE_CODES:
            raise ValueError("code is not a notice_code")
        if payload["detail"] is not None and not isinstance(payload["detail"], str):
            raise ValueError("detail must be a string or null")
        self._stream_ms(payload["stream_ms"], "stream_ms")
        return self._accepted(self._service.on_capture_notice(payload))

    # address: "on_recognition_failure"
    def on_recognition_failure(self, payload: dict) -> tuple[int, None]:
        _exact_keys(payload, RECOGNITION_FAILURE_KEYS, "recognition_failure")
        self._session_id(payload["session_id"])
        if payload["detail"] is not None and not isinstance(payload["detail"], str):
            raise ValueError("detail must be a string or null")
        if payload["stream_ms"] is not None:
            self._stream_ms(payload["stream_ms"], "stream_ms")
        return self._accepted(self._service.on_recognition_failure(payload))

    # ---- kết quả ----
    @staticmethod
    def _accepted(accepted: bool) -> tuple[int, None]:
        if accepted:
            return 200, None
        return _error(409, ERR_CONFLICT, "event not accepted", "no active session for this event")

    @staticmethod
    def _failure(exc: Exception, allowed: tuple) -> tuple[int, dict]:
        if isinstance(exc, PortFailure) and exc.label in allowed:
            return exc.label, exc.body
        if isinstance(exc, PortFailure):
            return _error(500, ERR_INTERNAL, "internal error", f"port returned {exc.label}")
        traceback.print_exc(file=sys.stderr)
        details = "pack_route" if isinstance(exc, RouteInvalid) else type(exc).__name__
        return _error(500, ERR_INTERNAL, "internal error", details)

    # ---- kiểm hình dạng ----
    def _session_id(self, value) -> None:
        if not isinstance(value, str) or not self._session_re.fullmatch(value):
            raise ValueError("session_id does not match formats.id")

    def _segment_common(self, payload: dict) -> None:
        self._session_id(payload["session_id"])
        if not _is_int(payload["lane_id"]) or payload["lane_id"] < 1:
            raise ValueError("lane_id must be an integer >= 1")
        if not _is_int(payload["segment_id"]) or payload["segment_id"] < 1:
            raise ValueError("segment_id must be an integer >= 1")
        if not isinstance(payload["language"], str) or not self._language_re.fullmatch(payload["language"]):
            raise ValueError("language is not a language code")
        if not isinstance(payload["text"], str):
            raise ValueError("text must be a string")

    @staticmethod
    def _stream_ms(value, what: str) -> None:
        if not _is_int(value) or value < 0:
            raise ValueError(f"{what} must be an integer >= 0")

    def _parse_profile(self, payload) -> MachineProfile:
        _exact_keys(payload, MACHINE_PROFILE_KEYS, "machine_profile")
        if payload["tier"] not in TIER_NAMES:
            raise ValueError("tier is not a tier_name")
        if payload["tier_source"] not in TIER_SOURCES:
            raise ValueError("tier_source must be 'calibration' or 'manual'")
        measurements = payload["measurements"]
        if measurements is not None:
            _exact_keys(measurements, MEASUREMENT_KEYS, "measurements")
            if not _is_number(measurements["asr_rtf"]) or not all(_is_int(measurements[k]) for k in ("finalize_ms", "translate_ms")):
                raise ValueError("measurements has wrong types")
        advice = payload["advice"]
        if not isinstance(advice, list) or any(code not in ADVICE_CODES for code in advice):
            raise ValueError("advice must be a list of advice_code")
        if not _is_int(payload["calibrated_wall_ms"]):
            raise ValueError("calibrated_wall_ms must be an integer")
        if not isinstance(payload["pack_fingerprint"], str):
            raise ValueError("pack_fingerprint must be a string")
        return MachineProfile(
            tier=payload["tier"], tier_source=payload["tier_source"], tuning=self._parse_tuning(payload["tuning"]),
            measurements=None if measurements is None else dict(measurements), advice=tuple(advice),
            calibrated_wall_ms=payload["calibrated_wall_ms"], pack_fingerprint=payload["pack_fingerprint"],
        )
