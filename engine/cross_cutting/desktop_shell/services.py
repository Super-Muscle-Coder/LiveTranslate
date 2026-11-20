# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.desktop_shell
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-20#C001
# last_updated_at: 2026-11-20T11:29:28+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS:
#   - id: cross_cutting.desktop_shell-PROB-001
#     status: resolved
#     description: >
#       pywebview 6.2.1 (WebView2) không có móc hủy điều hướng và nạp js_api vào mọi trang; PywebviewShell chỉ dùng cài đặt có sẵn
#       (OPEN_EXTERNAL_LINKS_IN_BROWSER, debug tắt). Khóa nguồn chưa làm: dừng theo plan E-010 Việc 4.3.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-31#E010
#         tried: Shell uses only pywebview's existing settings; no origin lock in the shell (stopped per plan E-010 Việc 4.3).
#         result: >
#           Lock not done in the shell. The origin check was done in the NativeDialogsBridge instead (E-009g), see cross_cutting.native_dialogs-PROB-001.
#       - attempt: 2
#         agent: coding-agent@2026-11-20#C001
#         tried: Closed by ruling, no code change.
#         result: >
#           Orchestrator ruling 20/11/2026 (wave 59, C-001 Phase 2): component shipped in 4.0.0/4.0.1 and its tests pass, so the entry is closed as resolved; kept here, not deleted. Tests: engine/tests/desktop/test_desktop_shell.py, engine/tests/desktop/test_main_desktop.py. Never verified: a real window navigating to a foreign page.
#     next_suggested: None; resolved. Reopen only if a pywebview release adds a navigation-cancel hook.
#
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
#   - content: >
#       Mọi chạm hệ điều hành/pywebview nằm ở đây để test thay bằng cổng giả: WebView2Probe (chỉ đọc Registry), InstanceLock (mutex tên qua ctypes),
#       message_box (MessageBoxW), PywebviewShell. pywebview import muộn: chế độ cli/web không nạp nó. Ép gui='edgechromium' để thiếu WebView2
#       thì ném lỗi (nếu không pywebview tự lùi sang mshtml/IE, giao diện không chạy). private_mode giữ mặc định True nhưng storage_path đặt
#       thì pywebview dùng đúng thư mục đó làm UserDataFolder (webview/platforms/winforms.py), nên mọi dữ liệu WebView2 nằm trong data_root.
#     written_at: 2026-10-31
#   - content: >
#       Giá trị bảng [desktop] của engine.toml, do Main đọc và trao xuống. Kích thước cửa sổ không lưu giữa các lần chạy (plan E-010 Việc 1.4).
#       Mã thoát đặt tên: shell_failed (máy chủ nền chết/ngoại lệ sau khi cửa sổ đã hiện), instance_busy (đã có bản chạy cùng data_root);
#       cả hai khác 0 và khác mã bind (1) và khác bảng cli_exit_codes.
#     written_at: 2026-10-31
#   - content: >
#       Block merged 2026-11-20 (wave 59, C-001) from per-file blocks in desktop_shell/adapters.py, config.py and services.py (all last updated 2026-10-31 by E010/E009g); every note and problem kept, none rewritten except UNSOLVED_PROBLEMS reshaped to the protocol fields.
#     written_at: 2026-11-20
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
