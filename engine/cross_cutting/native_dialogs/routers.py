# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.native_dialogs
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-20#C001
# last_updated_at: 2026-11-20T11:29:28+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS:
#   - id: cross_cutting.native_dialogs-PROB-001
#     status: resolved
#     description: >
#       pywebview 6.2.1 nạp cầu nối vào MỌI trang trong cửa sổ, không tách theo nguồn và không có móc hủy điều hướng (Việc 4.3 của plan E-010).
#       E-009g Việc A: mỗi lối vào kiểm nguồn của cửa sổ hiện tại bằng nguồn máy chủ engine; chưa kiểm bằng cửa sổ thật khi điều hướng sang trang lạ.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-31#E009g
#         tried: Each of the three entries compares the window origin with the engine server origin (E-009g Việc A).
#         result: >
#           Foreign, empty or unreadable origin gives ERR_VALIDATION and the service is not touched. Not checked with a real window navigating to a foreign page.
#       - attempt: 2
#         agent: coding-agent@2026-11-20#C001
#         tried: Closed by ruling, no code change.
#         result: >
#           Orchestrator ruling 20/11/2026 (wave 59, C-001 Phase 2): component shipped in 4.0.0/4.0.1 and its tests pass, so the entry is closed as resolved; kept here, not deleted. Test: engine/tests/native_dialogs/test_native_dialogs.py::test_all_three_entries_refuse_a_window_outside_our_origin_and_touch_nothing (plus the same-origin, unknown-server-origin and unreadable-URL tests). Never verified with a real window.
#     next_suggested: None; resolved.
#   - id: cross_cutting.native_dialogs-PROB-002
#     status: resolved
#     description: >
#       Hộp thoại thật (chọn tệp, Lưu thành, mở ms-settings) chỉ kiểm bằng tay: test dùng backend giả.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-31#E010
#         tried: Tests use a fake DialogBackend; the real dialogs were checked by hand.
#         result: >
#           Real dialogs have no automated check by default.
#       - attempt: 2
#         agent: coding-agent@2026-11-20#C001
#         tried: Closed by ruling, no code change.
#         result: >
#           Orchestrator ruling 20/11/2026 (wave 59, C-001 Phase 2): component shipped in 4.0.0/4.0.1 and its tests pass, so the entry is closed as resolved; kept here, not deleted. Tests: engine/tests/native_dialogs/test_native_dialogs.py (fake backend); opt-in real-window test engine/tests/e2e/test_e2e_desktop.py needs LT_DESKTOP_E2E=1 and was not run in this wave.
#     next_suggested: None; resolved.
#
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
#   - content: >
#       DialogBackend là cổng duy nhất tới hệ điều hành. WebviewDialogBackend lấy cửa sổ pywebview qua window_getter (cửa sổ chỉ có sau
#       khi tạo) và dùng window.create_file_dialog; kết quả của pywebview có thể là None, str hoặc tuple/list: lấy phần tử đầu, chuyển nguyên
#       chuỗi (không biến đổi ký tự không ASCII). Mở ms-settings bằng os.startfile (API hệ điều hành, không qua shell).
#     written_at: 2026-10-31
#   - content: >
#       Giá trị bảng [native_dialogs] của engine.toml, do Main đọc và trao xuống. system_settings_targets là bảng giá trị `target` hợp đồng ->
#       địa chỉ ms-settings (hiện chỉ microphone_privacy); khóa phải khớp đúng tập giá trị input của open_system_settings.
#     written_at: 2026-10-31
#   - content: >
#       Chỉ trình bày: không đọc, không ghi, không diễn giải nội dung tệp. Tên gợi ý được làm sạch (bỏ phần thư mục, ký tự đường dẫn và ký tự điều khiển,
#       cắt độ dài) trước khi trao cho hộp "Lưu thành". Sai kiểu/giá trị đầu vào ném ValueError (Router đổi thành ERR_VALIDATION); lỗi khác nổi lên cho Router.
#     written_at: 2026-10-31
#   - content: >
#       Block merged 2026-11-20 (wave 59, C-001) from per-file blocks in native_dialogs/adapters.py, config.py, routers.py and services.py (all last updated 2026-10-31 by E010/E009g); every note and problem kept, none rewritten except UNSOLVED_PROBLEMS reshaped to the protocol fields.
#     written_at: 2026-11-20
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
