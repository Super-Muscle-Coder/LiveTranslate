from __future__ import annotations

from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
DIRECTION_KEYS = ("source_lang", "target_lang")
AUDIO_SOURCE_KEYS = ("kind", "device_name", "host_api", "file_path", "realtime_factor")
SESSION_TUNING_KEYS = ("asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms")
SESSION_REQUEST_KEYS = ("source", "lanes", "log_text")
LANE_REQUEST_KEYS = ("source_lang", "target_langs")
LANE_INFO_KEYS = ("lane_id", "source_lang", "target_langs", "pivot_used", "ready")
LANE_GATE_KEYS = ("session_id", "active_lane_id")
LANE_SWITCH_REQUEST_KEYS = ("session_id", "lane_id")
LANE_SWITCH_RESULT_KEYS = ("active_lane_id",)
FILE_SESSION_REQUEST_KEYS = ("source", "direction", "log_text", "tuning")
SESSION_REF_KEYS = ("session_id",)
# E-018 (hợp đồng 2.1.0): engine translate-text.
TEXT_TRANSLATION_ORDER_KEYS = ("direction", "mt_threads", "sentences", "output_path")
TEXT_TRANSLATION_ITEM_KEYS = ("index", "source", "translation", "translate_ms")
TEXT_TRANSLATION_RESULT_KEYS = ("items", "engine_version", "pack_ids", "load_ms")
TEXT_TRANSLATION_SUMMARY_KEYS = ("output_path", "sentence_count", "engine_version", "pack_ids", "load_ms")
TEXT_TUNING_KEYS = ("asr_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms")
# Sàn của mt_threads: translate_text dùng max(1, mt_threads) khi nạp mô hình; phiên thật không có miền nào khác.
MIN_MT_THREADS = 1
WEB_REPLAY_ORDER_KEYS = ("session", "ui_wait_ms", "ui_linger_ms")
SUBSCRIBER_WAIT_KEYS = ("timeout_ms",)
SUBSCRIBER_INFO_KEYS = ("client_id", "clock_offset_ms")
PACKS_IN_USE_KEYS = ("pack_ids",)
CALIBRATION_REQUEST_KEYS = ("tuning",)
MACHINE_PROFILE_KEYS = ("tier", "tier_source", "tuning", "measurements", "advice", "calibrated_wall_ms", "pack_fingerprint")
MEASUREMENT_KEYS = ("asr_rtf", "finalize_ms", "translate_ms")
PARTIAL_SEGMENT_KEYS = ("session_id", "lane_id", "segment_id", "language", "text", "stable_prefix_chars", "start_stream_ms", "update_index")
FINAL_SEGMENT_KEYS = ("session_id", "lane_id", "segment_id", "language", "text", "start_stream_ms", "end_stream_ms", "forced_cut")
RECOGNITION_FAILURE_KEYS = ("session_id", "detail", "stream_ms")
CAPTURE_NOTICE_KEYS = ("session_id", "code", "detail", "stream_ms")
CAPTURE_REPORT_KEYS = ("session_id", "chunks_total", "chunks_dropped", "native_sample_rate")
TRANSLATED_SEGMENT_KEYS = ("session_id", "lane_id", "segment_id", "target_lang", "text")
# Làn của hiệu chuẩn (không phải phiên) và của phiên tệp dựng từ direction; phiên thật đánh lane_id theo thứ tự lanes (1, 2, ...).
SINGLE_LANE_ID = 1
PACK_ROUTE_KEYS = ("direction", "pivot_used", "vad_pack", "asr_pack", "punct_pack", "mt_hops")
ROUTE_HOP_KEYS = ("hop_direction", "pack")
PACK_RUNTIME_INFO_KEYS = (
    "pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode", "needs_punctuation",
    "recommended_threads", "files_dir", "glossary_file",
)
SESSION_STARTED_KEYS = ("session_id", "lanes", "active_lane_id", "partials_enabled", "tier", "log_path", "log_text")
SESSION_SUMMARY_KEYS = (
    "session_id", "ended_reason", "error_code", "audio_duration_ms", "final_segment_count",
    "translated_segment_count", "chunks_dropped", "log_path",
)

SOURCE_MICROPHONE = "microphone"
SOURCE_FILE = "file"
TIER_NAMES = ("below_minimum", "minimum", "recommended")
TIER_SOURCES = ("calibration", "manual")
ADVICE_CODES = ("add_second_ram_stick", "use_light_mode", "machine_unsupported", "plug_in_power")
NOTICE_CODES = (
    "lane_ready", "lane_switched", "session_ready", "source_ended", "mic_silent", "mic_lost", "mic_recovered", "audio_dropped",
    "low_quality_microphone", "partials_paused_overload", "mt_fallback_active", "recognition_failed",
    "translation_failed", "session_stopped",
)
TIER_NONE = "none"  # chỉ trong session_start.detail của phiên tệp (không có hồ sơ máy)

# R1-01: thông báo capture_audio phát khi luồng thu chết vì ngoại lệ ngoài dự kiến (capture_audio/services.py: mic_lost kèm detail 'internal_error').
CAPTURE_THREAD_DEAD_CODE = "mic_lost"
CAPTURE_THREAD_DEAD_DETAIL = "internal_error"

ENDED_USER_STOP = "user_stop"
ENDED_SOURCE = "source_ended"
ENDED_ERROR = "error"
ERROR_CODE_INTERNAL = "ERR_INTERNAL"

LEVEL_INFO = "info"
LEVEL_WARN = "warn"
LEVEL_ERROR = "error"
# L8: mức của thông báo thu âm; mã không có trong bảng coi là cảnh báo.
CAPTURE_NOTICE_LEVELS = {
    "source_ended": LEVEL_INFO,
    "mic_recovered": LEVEL_INFO,
    "mic_silent": LEVEL_WARN,
    "mic_lost": LEVEL_WARN,
    "audio_dropped": LEVEL_WARN,
    "low_quality_microphone": LEVEL_WARN,
}

NOTICE_LANE_READY = "lane_ready"
NOTICE_LANE_SWITCHED = "lane_switched"
LANE_DETAIL_NONE = "none"  # detail của lane_switched khi không làn nào nghe

KIND_PARTIAL = "source_partial"
KIND_FINAL = "source_final"
KIND_TRANSLATION = "translation"


class SessionConflict(Exception):
    """Đang có phiên (start) hoặc trạng thái không cho phép."""


class SessionNotFound(Exception):
    """Không có phiên khớp session_id."""


class NotReady(Exception):
    """Chưa có hồ sơ máy (ERR_NOT_READY)."""


class LaneNotFound(Exception):
    """Làn không có trong phiên (set_active_lane: 404)."""


class LaneNotReady(Exception):
    """Làn chưa nạp xong, hoặc phiên không đang chạy (set_active_lane: 409)."""


class RouteInvalid(Exception):
    """Đường gói do manage_packs trả không đúng hình dạng hợp đồng."""


class UiNotConnected(Exception):
    """engine replay-web: không giao diện nào mở luồng phụ đề và hỏi giờ trong ui_wait_ms (ERR_NOT_READY)."""


class ClipMissing(Exception):
    """Thiếu đoạn hiệu chuẩn đi kèm bộ cài (ERR_PACK_MISSING; không tự tạo âm thanh, điều cấm 4)."""


class ClipInvalid(Exception):
    """Đoạn hiệu chuẩn không đọc được như WAV (ERR_PACK_INVALID)."""


@dataclass(frozen=True)
class CalibrationClip:
    file: str
    language: str


@dataclass(frozen=True)
class TranslateLiveConfig:
    # Giá trị ranh giới.
    chunk_ms: int
    sample_rate_hz: int
    channels: int
    max_lanes: int
    engine_version: str
    app_version: str
    calibration_clips_dir: str
    # Cờ ghép câu theo nghĩa (environment_config.sentence_assembly, 2.6.0): tắt thì punct_pack gửi xuống recognize_speech luôn là null.
    sentence_assembly: bool
    # Giá trị nội bộ (configs.toml).
    session_id_pattern: str
    language_code_pattern: str
    drain_timeout_ms: int
    wait_poll_ms: int
    detail_max_chars: int
    calibration_clips: tuple
    calibration_realtime_factor: float
    calibration_wait_margin_s: float
    calibration_min_sentences: int
    calibration_passes: int
    calibration_clip_max_channels: int
    ui_wait_ms_min: int
    ui_wait_ms_max: int
    ui_linger_ms_min: int
    ui_linger_ms_max: int
    calibration_warmup_text: dict
    text_translation_tuning: dict

    @classmethod
    def from_values(
        cls, audio_pcm_format: dict, engine_version: str, app_version: str, internal: dict, calibration_clips_dir: str = "",
        *, max_lanes: int, sentence_assembly: bool = False,
    ) -> "TranslateLiveConfig":
        values = dict(internal)
        clips = tuple(CalibrationClip(file=c["file"], language=c["language"]) for c in values.pop("calibration_clips"))
        config = cls(
            chunk_ms=audio_pcm_format["chunk_ms"], sample_rate_hz=audio_pcm_format["sample_rate_hz"],
            channels=audio_pcm_format["channels"], max_lanes=max_lanes, sentence_assembly=sentence_assembly, engine_version=engine_version, app_version=app_version,
            calibration_clips_dir=calibration_clips_dir, calibration_clips=clips, **values,
        )
        if config.chunk_ms <= 0 or config.drain_timeout_ms <= 0 or config.wait_poll_ms <= 0:
            raise ValueError("chunk_ms, drain_timeout_ms and wait_poll_ms must be positive")
        if not isinstance(sentence_assembly, bool):
            raise ValueError("sentence_assembly must be a boolean")
        if not isinstance(max_lanes, int) or isinstance(max_lanes, bool) or max_lanes < 1:
            raise ValueError("max_lanes must be a positive integer")
        if config.calibration_realtime_factor <= 0 or config.calibration_wait_margin_s <= 0:
            raise ValueError("calibration_realtime_factor and calibration_wait_margin_s must be positive")
        if len(clips) < 2 or len({c.language for c in clips}) != len(clips):
            raise ValueError("calibration_clips needs at least two clips with distinct languages")
        if config.calibration_min_sentences < 1:
            raise ValueError("calibration_min_sentences must be positive")
        if config.calibration_passes < 1:
            raise ValueError("calibration_passes must be positive")
        if set(config.text_translation_tuning) != set(TEXT_TUNING_KEYS):
            raise ValueError("text_translation_tuning needs exactly " + ", ".join(TEXT_TUNING_KEYS))
        if any(not str(config.calibration_warmup_text.get(c.language, "")).strip() for c in clips):
            raise ValueError("calibration_warmup_text needs a non-empty text for every clip language")
        return config


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str

    def as_dict(self) -> dict:
        return {"source_lang": self.source_lang, "target_lang": self.target_lang}


@dataclass(frozen=True)
class SessionTuning:
    asr_threads: int
    mt_threads: int
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in SESSION_TUNING_KEYS}


@dataclass(frozen=True)
class TextTranslationOrder:
    direction: Direction
    mt_threads: int
    sentences: tuple
    output_path: str


@dataclass(frozen=True)
class AudioSource:
    kind: str
    device_name: str | None
    host_api: str | None
    file_path: str | None
    realtime_factor: float

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in AUDIO_SOURCE_KEYS}


@dataclass(frozen=True)
class LaneRequest:
    source_lang: str
    target_langs: tuple

    def as_dict(self) -> dict:
        return {"source_lang": self.source_lang, "target_langs": list(self.target_langs)}


@dataclass(frozen=True)
class SessionStartRequest:
    """session_request (lanes) hoặc file_session_request (một làn dựng từ direction; tuning None = lấy từ hồ sơ máy)."""

    source: AudioSource
    lanes: tuple
    log_text: bool
    tuning: SessionTuning | None


@dataclass(frozen=True)
class MachineProfile:
    tier: str
    tier_source: str
    tuning: SessionTuning
    measurements: dict | None
    advice: tuple
    calibrated_wall_ms: int
    pack_fingerprint: str


@dataclass(frozen=True)
class PackRoute:
    """Đường gói như translate_live cần: gói ở dạng dict đúng các khóa pack_runtime_info để chuyển nguyên cho workflow khác."""

    direction: Direction
    pivot_used: bool
    vad_pack: dict
    asr_pack: dict
    punct_pack: dict | None
    mt_hops: tuple


def _pack_dict(raw, what: str) -> dict:
    if not isinstance(raw, dict) or not set(PACK_RUNTIME_INFO_KEYS) <= set(raw):
        raise RouteInvalid(f"{what} is not a pack_runtime_info")
    return {k: raw[k] for k in PACK_RUNTIME_INFO_KEYS}


def _direction_dict(raw, what: str) -> dict:
    if not isinstance(raw, dict) or not set(DIRECTION_KEYS) <= set(raw):
        raise RouteInvalid(f"{what} is not a direction")
    return {k: raw[k] for k in DIRECTION_KEYS}


def parse_pack_route(raw) -> PackRoute:
    """Bên tiêu thụ output: bỏ qua trường thừa, chỉ giữ đúng các khóa của hợp đồng."""
    if not isinstance(raw, dict) or not set(PACK_ROUTE_KEYS) <= set(raw):
        raise RouteInvalid("pack_route has missing keys")
    if not isinstance(raw["mt_hops"], list):
        raise RouteInvalid("mt_hops is not a list")
    hops = []
    for item in raw["mt_hops"]:
        if not isinstance(item, dict) or not set(ROUTE_HOP_KEYS) <= set(item):
            raise RouteInvalid("route_hop has missing keys")
        hops.append({"hop_direction": _direction_dict(item["hop_direction"], "hop_direction"), "pack": _pack_dict(item["pack"], "hop pack")})
    d = _direction_dict(raw["direction"], "direction")
    return PackRoute(
        direction=Direction(d["source_lang"], d["target_lang"]), pivot_used=bool(raw["pivot_used"]),
        vad_pack=_pack_dict(raw["vad_pack"], "vad_pack"), asr_pack=_pack_dict(raw["asr_pack"], "asr_pack"),
        punct_pack=None if raw["punct_pack"] is None else _pack_dict(raw["punct_pack"], "punct_pack"), mt_hops=tuple(hops),
    )


def make_lane_info(lane_id: int, source_lang: str, target_langs, pivot_used: bool, ready: bool) -> dict:
    return {
        "lane_id": lane_id, "source_lang": source_lang, "target_langs": list(target_langs), "pivot_used": pivot_used, "ready": ready,
    }


def make_session_started(
    session_id: str, lanes: list, active_lane_id: int | None, partials_enabled: bool, tier: str, log_path: str, log_text: bool,
) -> dict:
    return {
        "session_id": session_id, "lanes": lanes, "active_lane_id": active_lane_id,
        "partials_enabled": partials_enabled, "tier": tier, "log_path": log_path, "log_text": log_text,
    }


def make_session_summary(
    session_id: str, ended_reason: str, error_code: str | None, audio_duration_ms: int, final_segment_count: int,
    translated_segment_count: int, chunks_dropped: int, log_path: str,
) -> dict:
    return {
        "session_id": session_id, "ended_reason": ended_reason, "error_code": error_code,
        "audio_duration_ms": audio_duration_ms, "final_segment_count": final_segment_count,
        "translated_segment_count": translated_segment_count, "chunks_dropped": chunks_dropped, "log_path": log_path,
    }


def make_display_item(
    session_id: str, lane_id: int, kind: str, segment_id: int, language: str, text: str, stable_prefix_chars: int | None, stream_ms: int,
) -> dict:
    return {
        "session_id": session_id, "lane_id": lane_id, "kind": kind, "segment_id": segment_id, "language": language, "text": text,
        "stable_prefix_chars": stable_prefix_chars, "stream_ms": stream_ms,
    }


def make_session_notice(session_id: str, level: str, code: str, detail: str | None, stream_ms: int | None) -> dict:
    return {"session_id": session_id, "level": level, "code": code, "detail": detail, "stream_ms": stream_ms}
