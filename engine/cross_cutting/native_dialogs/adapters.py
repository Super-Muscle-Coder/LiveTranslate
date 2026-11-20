from __future__ import annotations

import os
from typing import Callable, Protocol


class DialogBackend(Protocol):
    def choose_open(self, filter_label: str, filter_pattern: str) -> str | None: ...

    def choose_save(self, suggested_name: str) -> str | None: ...

    def open_uri(self, uri: str) -> None: ...


def first_path(result) -> str | None:
    if result is None:
        return None
    if isinstance(result, str):
        return result or None
    try:
        first = next(iter(result))
    except StopIteration:
        return None
    return str(first) if first else None


class WebviewDialogBackend:
    def __init__(self, window_getter: Callable[[], object | None]) -> None:
        self._window_getter = window_getter

    def _window(self):
        window = self._window_getter()
        if window is None:
            raise RuntimeError("no window")
        return window

    def choose_open(self, filter_label: str, filter_pattern: str) -> str | None:
        import webview

        result = self._window().create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=False, file_types=(f"{filter_label} ({filter_pattern})",),
        )
        return first_path(result)

    def choose_save(self, suggested_name: str) -> str | None:
        import webview

        result = self._window().create_file_dialog(webview.FileDialog.SAVE, save_filename=suggested_name)
        return first_path(result)

    def open_uri(self, uri: str) -> None:
        os.startfile(uri)  # địa chỉ ms-settings cố định từ cấu hình, không do trang cung cấp
