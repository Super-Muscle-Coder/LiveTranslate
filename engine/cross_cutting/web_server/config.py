from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BYTES_PER_MB = 1024 * 1024
WEB_KEYS = (
    "server_port", "ui_dist_dir", "dev_ui_origin", "json_body_max_bytes", "upload_max_mb", "browser_open_timeout_s",
    "ws_max_clients", "ws_max_message_bytes", "ws_send_timeout_s", "ws_poll_interval_s",
)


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

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * BYTES_PER_MB

    @classmethod
    def from_values(cls, values: dict, repo_root: Path, *, port_override: int | None = None) -> "WebConfig":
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
        )
