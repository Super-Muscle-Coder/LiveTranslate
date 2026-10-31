# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.desktop_shell
# clause: clause_b_engine
# component: config
# last_updated_by: coding-agent@2026-10-31#E010
# last_updated_at: 2026-10-31T19:30:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Giá trị bảng [desktop] của engine.toml, do Main đọc và trao xuống. Kích thước cửa sổ không lưu giữa các lần chạy (plan E-010 Việc 1.4).
#       Mã thoát đặt tên: shell_failed (máy chủ nền chết/ngoại lệ sau khi cửa sổ đã hiện), instance_busy (đã có bản chạy cùng data_root);
#       cả hai khác 0 và khác mã bind (1) và khác bảng cli_exit_codes.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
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
