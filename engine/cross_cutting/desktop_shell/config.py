from __future__ import annotations

from dataclasses import dataclass

KEYS = (
    "window_title", "window_width", "window_height", "window_min_width", "window_min_height", "webview_storage_subdir",
    "server_start_timeout_s", "server_stop_timeout_s", "watch_poll_interval_s", "webview2_client_id", "instance_mutex_prefix",
    "instance_busy_title", "instance_busy_message", "exit_code_shell_failed", "exit_code_instance_busy",
)


@dataclass(frozen=True)
class DesktopConfig:
    window_title: str
    window_width: int
    window_height: int
    window_min_width: int
    window_min_height: int
    webview_storage_subdir: str
    server_start_timeout_s: float
    server_stop_timeout_s: float
    watch_poll_interval_s: float
    webview2_client_id: str
    instance_mutex_prefix: str
    instance_busy_title: str
    instance_busy_message: str
    exit_code_shell_failed: int
    exit_code_instance_busy: int

    @classmethod
    def from_values(cls, values: dict) -> "DesktopConfig":
        if set(values) != set(KEYS):
            raise ValueError(f"[desktop] must have exactly the keys {', '.join(KEYS)}")
        return cls(**{key: values[key] for key in KEYS})
