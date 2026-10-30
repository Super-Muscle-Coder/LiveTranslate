from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BYTES_PER_MB = 1024 * 1024
WEB_KEYS = (
    "server_port", "ui_dist_dir", "dev_ui_origin", "json_body_max_bytes", "upload_max_mb", "browser_open_timeout_s",
    "ws_max_clients", "ws_max_message_bytes", "ws_send_timeout_s", "ws_poll_interval_s",
)


CLOSE_CODE_KEYS = ("replaced", "engine_stopping", "message_too_big", "try_later")


@dataclass(frozen=True)
class WsCloseCodes:
    """shared_values.subtitle_stream_close_codes: bốn mã đóng WS /ws/subtitles (nguồn duy nhất, không ghi tay)."""

    replaced: int
    engine_stopping: int
    message_too_big: int
    try_later: int

    @classmethod
    def from_values(cls, values: dict) -> "WsCloseCodes":
        if set(values) != set(CLOSE_CODE_KEYS):
            raise ValueError(f"subtitle_stream_close_codes must have exactly the keys {', '.join(CLOSE_CODE_KEYS)}")
        return cls(**{key: values[key] for key in CLOSE_CODE_KEYS})


@dataclass(frozen=True)
class WebConfig:
    """Giá trị bảng [web] của engine.toml, do Main đọc và trao xuống (quy ước 2)."""

    server_port: int
    ui_dist_dir: str
    dev_ui_origin: str
    json_body_max_bytes: int
    upload_max_mb: int
    browser_open_timeout_s: float
    ws_max_clients: int
    ws_max_message_bytes: int
    ws_send_timeout_s: float
    ws_poll_interval_s: float
    ws_close_codes: WsCloseCodes

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * BYTES_PER_MB

    @classmethod
    def from_values(
        cls, values: dict, repo_root: Path, close_codes: dict, *, port_override: int | None = None,
    ) -> "WebConfig":
        if set(values) != set(WEB_KEYS):
            raise ValueError(f"[web] must have exactly the keys {', '.join(WEB_KEYS)}")
        ui_dist = Path(values["ui_dist_dir"])
        if not ui_dist.is_absolute():
            ui_dist = repo_root / ui_dist
        return cls(
            server_port=values["server_port"] if port_override is None else port_override,
            ui_dist_dir=str(ui_dist),
            dev_ui_origin=values["dev_ui_origin"],
            json_body_max_bytes=values["json_body_max_bytes"],
            upload_max_mb=values["upload_max_mb"],
            browser_open_timeout_s=float(values["browser_open_timeout_s"]),
            ws_max_clients=values["ws_max_clients"],
            ws_max_message_bytes=values["ws_max_message_bytes"],
            ws_send_timeout_s=float(values["ws_send_timeout_s"]),
            ws_poll_interval_s=float(values["ws_poll_interval_s"]),
            ws_close_codes=WsCloseCodes.from_values(close_codes),
        )
