from __future__ import annotations

import ctypes
import hashlib
import os
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

ERROR_ALREADY_EXISTS = 183
MB_OK = 0x0
MB_ICONINFORMATION = 0x40
MUTEX_HASH_CHARS = 16
REGISTRY_PATHS = (
    (r"HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{}"),
    (r"HKEY_LOCAL_MACHINE", r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{}"),
    (r"HKEY_CURRENT_USER", r"Software\Microsoft\EdgeUpdate\Clients\{}"),
)
VERSION_VALUE = "pv"
EMPTY_VERSION = "0.0.0.0"


@dataclass(frozen=True)
class WindowSpec:
    title: str
    url: str
    width: int
    height: int
    min_width: int
    min_height: int
    storage_path: str
    js_api: object


def mutex_name(prefix: str, data_root: str) -> str:
    resolved = os.path.normcase(str(Path(data_root).resolve()))
    return prefix + hashlib.sha256(resolved.encode("utf-8")).hexdigest()[:MUTEX_HASH_CHARS]


def webview2_version(client_id: str) -> str | None:
    """Phiên bản WebView2 Runtime từ Registry chuẩn của EdgeUpdate (chỉ đọc); None nếu thiếu hoặc không phải Windows."""
    if sys.platform != "win32":
        return None
    import winreg

    for hive_name, template in REGISTRY_PATHS:
        try:
            with winreg.OpenKey(getattr(winreg, hive_name), template.format(client_id)) as key:
                value, _ = winreg.QueryValueEx(key, VERSION_VALUE)
        except OSError:
            continue
        if isinstance(value, str) and value and value != EMPTY_VERSION:
            return value
    return None


class InstanceLock:
    """Mutex tên của Windows. acquire trả False nếu bản khác (cùng tên) đang giữ. Không Windows: luôn True."""

    def __init__(self) -> None:
        self._handle = None

    def acquire(self, name: str) -> bool:
        if sys.platform != "win32":
            return True
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        handle = kernel32.CreateMutexW(None, False, name)
        if not handle:
            return True  # không tạo được mutex: không chặn người dùng
        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(handle)
            return False
        self._handle = handle
        return True

    def release(self) -> None:
        if self._handle is not None and sys.platform == "win32":
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(self._handle)
        self._handle = None


def message_box(title: str, text: str) -> None:
    if sys.platform != "win32":
        return
    ctypes.windll.user32.MessageBoxW(None, text, title, MB_OK | MB_ICONINFORMATION)


class PywebviewShell:
    """Một cửa sổ pywebview. run() chặn ở luồng chính tới khi cửa sổ đóng. close() gọi được từ luồng khác."""

    def __init__(self) -> None:
        self._window = None
        self._shown = threading.Event()

    @property
    def shown(self) -> bool:
        return self._shown.is_set()

    def current_window(self):
        return self._window

    def run(self, spec: WindowSpec) -> None:
        import webview

        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
        self._window = webview.create_window(
            spec.title, spec.url, width=spec.width, height=spec.height, min_size=(spec.min_width, spec.min_height),
            js_api=spec.js_api,
        )
        self._window.events.shown += self._mark_shown
        webview.start(gui="edgechromium", debug=False, storage_path=spec.storage_path)

    def _mark_shown(self) -> None:
        self._shown.set()

    def close(self) -> None:
        window = self._window
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass
