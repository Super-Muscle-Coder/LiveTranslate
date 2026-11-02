from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
MACHINE_PROFILE_KEYS = ("tier", "tier_source", "tuning", "measurements", "advice", "calibrated_wall_ms", "pack_fingerprint")
MEASUREMENT_KEYS = ("asr_rtf", "finalize_ms", "translate_ms")
SESSION_TUNING_KEYS = ("asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms")
ASSESSMENT_REQUEST_KEYS = ("force_recalibration",)
TIER_CHOICE_KEYS = ("tier",)
CALIBRATION_REQUEST_KEYS = ("tuning",)
CALIBRATION_RESULT_KEYS = ("tuning", "clips")
CALIBRATION_CLIP_KEYS = ("language", "audio_ms", "asr_rtf", "finalize_ms", "translate_ms")
HARDWARE_REPORT_KEYS = (
    "os_name", "os_build", "cpu_name", "cpu_physical_cores", "cpu_logical_threads", "cpu_has_avx2", "ram_total_mb",
    "ram_stick_count", "ram_channel_mode", "disk_free_mb", "webview2_version", "power_source",
)
INSTALLED_PACK_KEYS = ("pack_id", "version", "size_bytes", "integrity")

TIER_BELOW = "below_minimum"
TIER_MINIMUM = "minimum"
TIER_RECOMMENDED = "recommended"
TIER_NAMES = (TIER_BELOW, TIER_MINIMUM, TIER_RECOMMENDED)
SOURCE_CALIBRATION = "calibration"
SOURCE_MANUAL = "manual"
TIER_SOURCES = (SOURCE_CALIBRATION, SOURCE_MANUAL)
ADVICE_SECOND_STICK = "add_second_ram_stick"
ADVICE_LIGHT_MODE = "use_light_mode"
ADVICE_UNSUPPORTED = "machine_unsupported"
ADVICE_PLUG_IN = "plug_in_power"
ADVICE_CODES = (ADVICE_SECOND_STICK, ADVICE_LIGHT_MODE, ADVICE_UNSUPPORTED, ADVICE_PLUG_IN)
POWER_BATTERY = "battery"
INTEGRITY_FAILED = "failed"
PERCENT = 100.0
TIER_CONFIG_KEYS = ("partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms", "asr_threads_max", "mt_threads_max")


class ProfileInvalid(Exception):
    """Hồ sơ đã lưu sai hình dạng (tệp hỏng): coi như chưa có (A1)."""


class AssessConflict(Exception):
    """ERR_CONFLICT: đang đánh giá, hoặc điều kiện của lời gọi không thỏa."""


class ProfileNotFound(Exception):
    """ERR_NOT_FOUND: không có hồ sơ còn hợp lệ."""


class PortFailure(Exception):
    """Một lối vào của workflow khác trả nhãn khác 200; body là error_body của nó."""

    def __init__(self, label: int, body) -> None:
        super().__init__(f"port returned {label}")
        self.label = label
        self.body = body if isinstance(body, dict) else {"code": "ERR_INTERNAL", "message": "port failed", "details": None}


@dataclass(frozen=True)
class TierSettings:
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int
    asr_threads_max: int
    mt_threads_max: int


@dataclass(frozen=True)
class AssessMachineConfig:
    # Giá trị ranh giới.
    profile_file: str
    # Giá trị nội bộ (configs.toml).
    finalize_recommended_max_ms: int
    translate_recommended_max_ms: int
    finalize_minimum_max_ms: int
    translate_minimum_max_ms: int
    rtf_recommended_max: float
    rtf_minimum_max: float
    ram_advice_max_mb: int
    ram_floor_mb: int
    light_mode_margin_percent: int
    asr_threads_with_mt_cap: int
    mt_threads_with_asr_max: int
    calibration_tier: str
    remeasure_marker_suffix: str
    tiers: dict

    @classmethod
    def from_values(cls, profile_file: str, internal: dict) -> "AssessMachineConfig":
        values = dict(internal)
        tiers = values.pop("tiers")
        if set(tiers) != set(TIER_NAMES):
            raise ValueError("tiers must define exactly the three tier names")
        config = cls(profile_file=profile_file, tiers={name: TierSettings(**{k: tiers[name][k] for k in TIER_CONFIG_KEYS}) for name in tiers}, **values)
        if config.calibration_tier not in TIER_NAMES:
            raise ValueError("calibration_tier is not a tier name")
        if not config.remeasure_marker_suffix:
            raise ValueError("remeasure_marker_suffix must not be empty")
        if config.asr_threads_with_mt_cap < 1 or config.mt_threads_with_asr_max < 1:
            raise ValueError("thread caps must be at least 1")
        return config


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _exact(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


def parse_assessment_request(payload) -> bool:
    _exact(payload, ASSESSMENT_REQUEST_KEYS, "assessment_request")
    if not isinstance(payload["force_recalibration"], bool):
        raise ValueError("force_recalibration must be a boolean")
    return payload["force_recalibration"]


def parse_tier_choice(payload) -> str | None:
    _exact(payload, TIER_CHOICE_KEYS, "tier_choice")
    tier = payload["tier"]
    if tier is not None and tier not in TIER_NAMES:
        raise ValueError("tier must be a tier_name or null")
    return tier


def validate_tuning(value) -> dict:
    _exact(value, SESSION_TUNING_KEYS, "tuning")
    for key in ("asr_threads", "mt_threads", "partial_interval_min_ms", "partial_interval_max_ms"):
        if not _is_int(value[key]):
            raise ValueError(f"tuning.{key} must be an integer")
    if not isinstance(value["partials_enabled"], bool):
        raise ValueError("tuning.partials_enabled must be a boolean")
    return {key: value[key] for key in SESSION_TUNING_KEYS}


def validate_measurements(value) -> dict | None:
    if value is None:
        return None
    _exact(value, MEASUREMENT_KEYS, "measurements")
    if not _is_number(value["asr_rtf"]) or not _is_int(value["finalize_ms"]) or not _is_int(value["translate_ms"]):
        raise ValueError("measurements has wrong types")
    return {key: value[key] for key in MEASUREMENT_KEYS}


def validate_profile(data) -> dict:
    """Hình dạng chặt của machine_profile; ném ProfileInvalid. Dùng khi đọc tệp và trước khi gửi/lưu."""
    try:
        _exact(data, MACHINE_PROFILE_KEYS, "machine_profile")
        if data["tier"] not in TIER_NAMES or data["tier_source"] not in TIER_SOURCES:
            raise ValueError("tier or tier_source is not in the allowed set")
        advice = data["advice"]
        if not isinstance(advice, list) or any(code not in ADVICE_CODES for code in advice):
            raise ValueError("advice must be a list of advice_code")
        if not _is_int(data["calibrated_wall_ms"]):
            raise ValueError("calibrated_wall_ms must be an integer")
        if not isinstance(data["pack_fingerprint"], str):
            raise ValueError("pack_fingerprint must be a string")
        return {
            "tier": data["tier"], "tier_source": data["tier_source"], "tuning": validate_tuning(data["tuning"]),
            "measurements": validate_measurements(data["measurements"]), "advice": list(advice),
            "calibrated_wall_ms": data["calibrated_wall_ms"], "pack_fingerprint": data["pack_fingerprint"],
        }
    except ValueError as exc:
        raise ProfileInvalid(str(exc)) from exc


def parse_hardware(report) -> dict:
    """Bên tiêu thụ output: bỏ qua trường thừa, chỉ cần các khóa assess_machine dùng."""
    needed = ("cpu_logical_threads", "cpu_has_avx2", "ram_total_mb", "ram_stick_count", "power_source")
    if not isinstance(report, dict) or not set(needed) <= set(report):
        raise ValueError("hardware_report has missing keys")
    return {key: report[key] for key in needed}


def pack_fingerprint(packs) -> str:
    """A2: sha256 (hex) của các dòng pack_id@version:size_bytes đã sắp xếp; chỉ gói có integrity khác 'failed'."""
    if not isinstance(packs, list):
        raise ValueError("installed packs must be a list")
    lines = []
    for pack in packs:
        if not isinstance(pack, dict) or not set(INSTALLED_PACK_KEYS) <= set(pack):
            raise ValueError("installed_pack has missing keys")
        if pack["integrity"] != INTEGRITY_FAILED:
            lines.append(f"{pack['pack_id']}@{pack['version']}:{pack['size_bytes']}")
    return hashlib.sha256("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def tuning_for_tier(tier: str, logical_threads: int, config: AssessMachineConfig) -> dict:
    """A5/A6: số luồng thật = min(cận trên của mức (Bảng 4.9), giới hạn R1-R6 của máy), tối thiểu 1."""
    row = config.tiers[tier]
    mt_cap = max(1, min(config.mt_threads_with_asr_max, logical_threads - 1))
    return {
        "asr_threads": max(1, min(row.asr_threads_max, config.asr_threads_with_mt_cap)),
        "mt_threads": max(1, min(row.mt_threads_max, mt_cap)),
        "partials_enabled": row.partials_enabled,
        "partial_interval_min_ms": row.partial_interval_min_ms,
        "partial_interval_max_ms": row.partial_interval_max_ms,
    }


def aggregate_measurements(clips: list[dict]) -> dict:
    """A5: giá trị xấu hơn (lớn hơn) của các đoạn; finalize_ms, translate_ms là số nguyên (đã nguyên từ hợp đồng)."""
    if not clips:
        raise ValueError("calibration_result has no clips")
    return {
        "asr_rtf": max(clip["asr_rtf"] for clip in clips),
        "finalize_ms": math.ceil(max(clip["finalize_ms"] for clip in clips)),
        "translate_ms": math.ceil(max(clip["translate_ms"] for clip in clips)),
    }


def parse_calibration_result(result) -> list[dict]:
    _exact(result, CALIBRATION_RESULT_KEYS, "calibration_result")
    if not isinstance(result["clips"], list):
        raise ValueError("calibration_result.clips must be a list")
    clips = []
    for clip in result["clips"]:
        _exact(clip, CALIBRATION_CLIP_KEYS, "calibration_clip_result")
        if not _is_number(clip["asr_rtf"]) or not all(_is_int(clip[k]) for k in ("audio_ms", "finalize_ms", "translate_ms")):
            raise ValueError("calibration_clip_result has wrong types")
        clips.append({key: clip[key] for key in CALIBRATION_CLIP_KEYS})
    return clips


def choose_tier(measurements: dict, config: AssessMachineConfig) -> str:
    """A6: Bảng 7.2. Mọi so sánh là 'không quá' (<=)."""
    finalize, translate, rtf = measurements["finalize_ms"], measurements["translate_ms"], measurements["asr_rtf"]
    if (finalize <= config.finalize_recommended_max_ms and translate <= config.translate_recommended_max_ms
            and rtf <= config.rtf_recommended_max):
        return TIER_RECOMMENDED
    if (finalize <= config.finalize_minimum_max_ms and translate <= config.translate_minimum_max_ms
            and rtf <= config.rtf_minimum_max):
        return TIER_MINIMUM
    return TIER_BELOW


def advice_for(tier: str, measurements: dict | None, hardware: dict, config: AssessMachineConfig) -> list[str]:
    """A7: đúng bốn mã hợp đồng, theo thứ tự khai báo."""
    advice = []
    if hardware["ram_stick_count"] == 1 and hardware["ram_total_mb"] <= config.ram_advice_max_mb:
        advice.append(ADVICE_SECOND_STICK)
    if tier == TIER_MINIMUM and measurements is not None:
        light_from = config.finalize_minimum_max_ms * (1 - config.light_mode_margin_percent / PERCENT)
        if measurements["finalize_ms"] >= light_from:
            advice.append(ADVICE_LIGHT_MODE)
    if tier == TIER_BELOW or not hardware["cpu_has_avx2"] or hardware["ram_total_mb"] < config.ram_floor_mb:
        advice.append(ADVICE_UNSUPPORTED)
    if hardware["power_source"] == POWER_BATTERY:
        advice.append(ADVICE_PLUG_IN)
    return advice
