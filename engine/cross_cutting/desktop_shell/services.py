# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.desktop_shell
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-31#E010
# last_updated_at: 2026-10-31T19:30:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       run_desktop là vòng đời duy nhất của chế độ desktop. Thứ tự: khóa một bản chạy (mutex theo data_root) -> kiểm WebView2 (thiếu: lùi về
#       web, chưa tạo gì) -> máy chủ nền (do Main trao qua start_server) -> luồng canh máy chủ -> cửa sổ ở luồng chính. Cửa sổ đóng: tắt êm máy chủ
#       (WebSocket 1001), rồi dừng phiên đang chạy (stop_session = launcher.stop_active_session), thoát 0. Máy chủ chết khi cửa sổ còn: đóng cửa sổ,
#       thoát exit_code_shell_failed. Lỗi pywebview TRƯỚC khi cửa sổ hiện (hoặc start trả về mà chưa từng hiện): tắt máy chủ, lùi về web (fallback),
#       không tạo hai giao diện; SAU khi hiện: không lùi, thoát exit_code_shell_failed. Không in trần: mọi chữ qua safe_io.write_stderr.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable, Protocol

from ..safe_io import write_stderr
from .adapters import WindowSpec, mutex_name
from .config import DesktopConfig


class Shell(Protocol):
    shown: bool

    def run(self, spec: WindowSpec) -> None: ...

    def close(self) -> None: ...


class Lock(Protocol):
    def acquire(self, name: str) -> bool: ...

    def release(self) -> None: ...


class Server(Protocol):
    ui_url: str

    def stop(self, timeout_s: float) -> bool: ...

    def alive(self) -> bool: ...


@dataclass(frozen=True)
class DesktopPorts:
    shell: Shell
    lock: Lock
    webview2_version: Callable[[], str | None]
    message_box: Callable[[str, str], None]
    start_server: Callable[[], Server]
    stop_session: Callable[[], None]
    fallback_to_web: Callable[[], int]
    js_api: object


def _watch(server: Server, shell: Shell, stopping: threading.Event, failed: threading.Event, poll_s: float) -> None:
    while not stopping.wait(poll_s):
        if not server.alive():
            failed.set()
            shell.close()  # lặp lại tới khi tắt: cửa sổ có thể chưa tạo xong ở lần gọi đầu


def run_desktop(config: DesktopConfig, ports: DesktopPorts, *, data_root: str, storage_path: str) -> int:
    lock = ports.lock
    if not lock.acquire(mutex_name(config.instance_mutex_prefix, data_root)):
        ports.message_box(config.instance_busy_title, config.instance_busy_message)
        return config.exit_code_instance_busy
    try:
        if ports.webview2_version() is None:
            write_stderr("desktop: WebView2 Runtime not found; running as web mode\n")
            return ports.fallback_to_web()
        try:
            server = ports.start_server()
        except Exception as exc:
            write_stderr(f"desktop: cannot start the local server ({type(exc).__name__})\n")
            return config.exit_code_shell_failed
        stopping, failed = threading.Event(), threading.Event()
        watcher = threading.Thread(
            target=_watch, args=(server, ports.shell, stopping, failed, config.watch_poll_interval_s),
            name="desktop-watch", daemon=True,
        )
        watcher.start()
        spec = WindowSpec(
            title=config.window_title, url=server.ui_url, width=config.window_width, height=config.window_height,
            min_width=config.window_min_width, min_height=config.window_min_height, storage_path=storage_path, js_api=ports.js_api,
        )
        fall_back = False
        try:
            ports.shell.run(spec)
            fall_back = not ports.shell.shown and not failed.is_set()
        except Exception as exc:
            write_stderr(f"desktop: the window failed ({type(exc).__name__})\n")
            if ports.shell.shown or failed.is_set():
                failed.set()
            else:
                fall_back = True
        finally:
            stopping.set()
            watcher.join(config.watch_poll_interval_s * 4)
            if not server.stop(config.server_stop_timeout_s):
                write_stderr("desktop: the local server did not stop in time\n")
            ports.stop_session()
        if fall_back:
            write_stderr("desktop: no window could be shown; running as web mode\n")
            return ports.fallback_to_web()
        return config.exit_code_shell_failed if failed.is_set() else 0
    finally:
        lock.release()
