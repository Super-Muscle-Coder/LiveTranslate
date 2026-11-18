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
class FinalizeThresholds:
    """Ngưỡng chốt câu ghi đè cho một ngôn ngữ của đoạn hiệu chuẩn (D-3)."""
    finalize_recommended_max_ms: int
    finalize_minimum_max_ms: int


FINALIZE_OVERRIDE_KEYS = ("finalize_recommended_max_ms", "finalize_minimum_max_ms")


def _parse_finalize_overrides(raw) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("finalize_overrides must be a table keyed by language code")
    parsed = {}
    for language, row in raw.items():
        if not isinstance(language, str) or not language:
            raise ValueError("finalize_overrides keys must be non-empty language codes")
        if not isinstance(row, dict) or set(row) != set(FINALIZE_OVERRIDE_KEYS):
            raise ValueError(f"finalize_overrides.{language} must have exactly the keys {', '.join(FINALIZE_OVERRIDE_KEYS)}")
        if not all(_is_int(row[key]) and row[key] > 0 for key in FINALIZE_OVERRIDE_KEYS):
            raise ValueError(f"finalize_overrides.{language} values must be positive integers")
        if row["finalize_recommended_max_ms"] > row["finalize_minimum_max_ms"]:
            raise ValueError(f"finalize_overrides.{language}: recommended threshold exceeds the minimum threshold")
        parsed[language] = FinalizeThresholds(row["finalize_recommended_max_ms"], row["finalize_minimum_max_ms"])
    return parsed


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
    calibrated_note_suffix: str
    tiers: dict
    finalize_overrides: dict

    @classmethod
    def from_values(cls, profile_file: str, internal: dict) -> "AssessMachineConfig":
        values = dict(internal)
        tiers = values.pop("tiers")
        if "finalize_overrides" not in values:
            raise ValueError("finalize_overrides table is missing")
        overrides = _parse_finalize_overrides(values.pop("finalize_overrides"))
        if set(tiers) != set(TIER_NAMES):
            raise ValueError("tiers must define exactly the three tier names")
        config = cls(
            profile_file=profile_file, finalize_overrides=overrides,
            tiers={name: TierSettings(**{k: tiers[name][k] for k in TIER_CONFIG_KEYS}) for name in tiers}, **values,
        )
        if config.calibration_tier not in TIER_NAMES:
            raise ValueError("calibration_tier is not a tier name")
        if not config.remeasure_marker_suffix:
            raise ValueError("remeasure_marker_suffix must not be empty")
        if not config.calibrated_note_suffix or config.calibrated_note_suffix == config.remeasure_marker_suffix:
            raise ValueError("calibrated_note_suffix must be non-empty and differ from remeasure_marker_suffix")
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


def finalize_limits(config: AssessMachineConfig, language: str | None = None) -> tuple[int, int]:
    """(recommended_max, minimum_max) của chốt câu: bảng ghi đè theo ngôn ngữ của đoạn nếu có, không thì ngưỡng chung (D-3)."""
    row = config.finalize_overrides.get(language) if language is not None else None
    if row is None:
        return config.finalize_recommended_max_ms, config.finalize_minimum_max_ms
    return row.finalize_recommended_max_ms, row.finalize_minimum_max_ms


def choose_tier(measurements: dict, config: AssessMachineConfig, language: str | None = None) -> str:
    """A6: Bảng 7.2. Mọi so sánh là 'không quá' (<=). language: ngôn ngữ của đoạn đo (None = ngưỡng chung)."""
    finalize, translate, rtf = measurements["finalize_ms"], measurements["translate_ms"], measurements["asr_rtf"]
    finalize_recommended, finalize_minimum = finalize_limits(config, language)
    if (finalize <= finalize_recommended and translate <= config.translate_recommended_max_ms
            and rtf <= config.rtf_recommended_max):
        return TIER_RECOMMENDED
    if (finalize <= finalize_minimum and translate <= config.translate_minimum_max_ms
            and rtf <= config.rtf_minimum_max):
        return TIER_MINIMUM
    return TIER_BELOW


def choose_tier_for_clips(clips: list[dict], config: AssessMachineConfig) -> tuple[str, int]:
    """D-3: mỗi đoạn xếp mức theo ngưỡng của chính nó; mức của máy = mức thấp nhất giữa các đoạn.
    Trả (mức, ngưỡng finalize_minimum_max_ms của đoạn quyết định mức); đoạn quyết định = mức thấp nhất, hòa thì đoạn sát ngưỡng tối thiểu nhất."""
    if not clips:
        raise ValueError("calibration_result has no clips")
    best = None
    for clip in clips:
        tier = choose_tier(clip, config, clip["language"])
        minimum_max = finalize_limits(config, clip["language"])[1]
        key = (TIER_NAMES.index(tier), -clip["finalize_ms"] / minimum_max)
        if best is None or key < best[0]:
            best = (key, tier, minimum_max)
    return best[1], best[2]


def advice_for(tier: str, measurements: dict | None, hardware: dict, config: AssessMachineConfig,
               finalize_minimum_max_ms: int | None = None) -> list[str]:
    """A7: đúng bốn mã hợp đồng, theo thứ tự khai báo. finalize_minimum_max_ms: ngưỡng của đoạn quyết định mức (D-3); None = ngưỡng chung."""
    advice = []
    if hardware["ram_stick_count"] == 1 and hardware["ram_total_mb"] <= config.ram_advice_max_mb:
        advice.append(ADVICE_SECOND_STICK)
    if tier == TIER_MINIMUM and measurements is not None:
        minimum_max = config.finalize_minimum_max_ms if finalize_minimum_max_ms is None else finalize_minimum_max_ms
        light_from = minimum_max * (1 - config.light_mode_margin_percent / PERCENT)
        if measurements["finalize_ms"] >= light_from:
            advice.append(ADVICE_LIGHT_MODE)
    if tier == TIER_BELOW or not hardware["cpu_has_avx2"] or hardware["ram_total_mb"] < config.ram_floor_mb:
        advice.append(ADVICE_UNSUPPORTED)
    if hardware["power_source"] == POWER_BATTERY:
        advice.append(ADVICE_PLUG_IN)
    return advice
