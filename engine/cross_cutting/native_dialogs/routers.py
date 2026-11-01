# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.native_dialogs
# clause: clause_b_engine
# component: routers
# last_updated_by: coding-agent@2026-10-31#E009g
# last_updated_at: 2026-10-31T19:30:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS:
#   - problem: >
#       pywebview 6.2.1 nạp cầu nối vào MỌI trang trong cửa sổ, không tách theo nguồn và không có móc hủy điều hướng (Việc 4.3 của plan E-010).
#       E-009g Việc A: mỗi lối vào kiểm nguồn của cửa sổ hiện tại bằng nguồn máy chủ engine; chưa kiểm bằng cửa sổ thật khi điều hướng sang trang lạ.
#     status: open
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       NativeDialogsBridge là đối tượng js_api. pywebview phơi mọi thuộc tính công khai (kể cả đối tượng lồng nhau), nên mọi trạng thái nằm ở
#       thuộc tính gạch dưới đầu; công khai đúng ba phương thức hợp đồng. Trả về: nhãn 200 = đối tượng kiểu hợp đồng ({path}, hoặc None cho
#       open_system_settings); lỗi = error_body {code, message, details}. Đầu vào sai = ERR_VALIDATION (nhãn 400 ngầm định của hợp đồng); lỗi
#       bất ngờ = ERR_INTERNAL, message chỉ có tên lớp ngoại lệ (không lộ đường dẫn). Kiểm nguồn (E-009g): nguồn cửa sổ (scheme+host+cổng của
#       window.get_current_url) phải BẰNG nguồn máy chủ engine; khác, rỗng, không lấy được, hoặc chưa biết nguồn máy chủ -> ERR_VALIDATION, không chạm dịch vụ.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

from typing import Callable
from urllib.parse import urlsplit

from .services import NativeDialogsService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"


ORIGIN_REFUSED_MESSAGE = "window origin not allowed"


def origin_of(url) -> str | None:
    """scheme://host:port của một địa chỉ; None nếu không phải chuỗi http(s) có host và cổng hợp lệ."""
    if not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname or port is None:
        return None
    return f"{parts.scheme}://{parts.hostname}:{port}"


def error_body(code: str, message: str) -> dict:
    return {"code": code, "message": message, "details": None}


class NativeDialogsBridge:
    def __init__(
        self, service: NativeDialogsService, window_url: Callable[[], str | None], allowed_origin: Callable[[], str | None],
    ) -> None:
        self._service = service
        self._window_url = window_url
        self._allowed_origin = allowed_origin

    def _origin_allowed(self) -> bool:
        allowed = self._allowed_origin()
        if allowed is None:
            return False
        try:
            current = origin_of(self._window_url())
        except Exception:
            return False
        return current is not None and current == allowed

    def _guard(self, call):
        try:
            if not self._origin_allowed():
                return error_body(ERR_VALIDATION, ORIGIN_REFUSED_MESSAGE)
            return call()
        except ValueError as exc:
            return error_body(ERR_VALIDATION, str(exc))
        except Exception as exc:
            return error_body(ERR_INTERNAL, type(exc).__name__)

    def pick_pack_archive(self):
        return self._guard(self._service.pick_pack_archive)

    def pick_save_path(self, suggested_name):
        return self._guard(lambda: self._service.pick_save_path(suggested_name))

    def open_system_settings(self, target):
        def call():
            self._service.open_system_settings(target)
            return None

        return self._guard(call)
