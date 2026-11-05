from __future__ import annotations

from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
DISPLAY_ITEM_KEYS = ("session_id", "lane_id", "kind", "segment_id", "language", "text", "stable_prefix_chars", "stream_ms")
SESSION_NOTICE_KEYS = ("session_id", "level", "code", "detail", "stream_ms")
STREAM_MESSAGE_KEYS = ("seq", "channel", "engine_wall_ms", "subtitle", "notice")
RENDER_ACK_KEYS = ("client_id", "session_id", "seq", "rendered_wall_ms")
CLOCK_PROBE_KEYS = ("client_id", "client_wall_ms")
SUBSCRIBER_WAIT_KEYS = ("timeout_ms",)
SUBSCRIBER_INFO_KEYS = ("client_id", "clock_offset_ms")
CLOCK_PROBE_REPLY_KEYS = ("client_wall_ms", "engine_wall_ms")
SESSION_TRANSCRIPT_KEYS = ("session_id", "last_seq", "truncated", "messages")

KIND_PARTIAL = "source_partial"
KIND_FINAL = "source_final"
KIND_TRANSLATION = "translation"
DISPLAY_KINDS = (KIND_PARTIAL, KIND_FINAL, KIND_TRANSLATION)
NOTICE_LEVELS = ("info", "warn", "error")
NOTICE_CODES = (
    "lane_ready", "lane_switched", "session_ready", "source_ended", "session_stopped", "mic_silent", "mic_lost", "mic_recovered", "audio_dropped",
    "low_quality_microphone", "partials_paused_overload", "mt_fallback_active", "recognition_failed",
    "translation_failed",
)
CHANNEL_SUBTITLE = "subtitle"
CHANNEL_NOTICE = "notice"


@dataclass(frozen=True)
class PublishSubtitlesConfig:
    # Giá trị nội bộ (configs.toml).
    history_max: int
    transcript_max_messages: int
    subscriber_queue_max: int
    session_id_pattern: str
    language_code_pattern: str
    client_id_pattern: str

    @classmethod
    def from_values(cls, internal: dict) -> "PublishSubtitlesConfig":
        config = cls(**internal)
        if config.history_max < 1 or config.subscriber_queue_max < 1 or config.transcript_max_messages < 1:
            raise ValueError("history_max, subscriber_queue_max and transcript_max_messages must be positive")
        return config


def make_stream_message(seq: int, channel: str, engine_wall_ms: int, subtitle: dict | None, notice: dict | None) -> dict:
    """Chỉ đúng năm trường của stream_message; subtitle/notice được chép lại đúng các khóa của hợp đồng."""
    return {
        "seq": seq,
        "channel": channel,
        "engine_wall_ms": engine_wall_ms,
        "subtitle": None if subtitle is None else {k: subtitle[k] for k in DISPLAY_ITEM_KEYS},
        "notice": None if notice is None else {k: notice[k] for k in SESSION_NOTICE_KEYS},
    }
