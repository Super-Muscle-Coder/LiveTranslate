# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.native_dialogs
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
#       Chỉ trình bày: không đọc, không ghi, không diễn giải nội dung tệp. Tên gợi ý được làm sạch (bỏ phần thư mục, ký tự đường dẫn và ký tự điều khiển,
#       cắt độ dài) trước khi trao cho hộp "Lưu thành". Sai kiểu/giá trị đầu vào ném ValueError (Router đổi thành ERR_VALIDATION); lỗi khác nổi lên cho Router.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

from .adapters import DialogBackend
from .config import NativeDialogsConfig


def sanitize_name(raw: str, config: NativeDialogsConfig) -> str:
    leaf = raw.replace("\\", "/").rsplit("/", 1)[-1]
    forbidden = set(config.forbidden_name_chars)
    cleaned = "".join(ch for ch in leaf if ch not in forbidden and ord(ch) >= 32).strip().strip(".")
    cleaned = cleaned[: config.max_save_name_chars].strip().strip(".")
    return cleaned or config.default_save_name


class NativeDialogsService:
    def __init__(self, config: NativeDialogsConfig, backend: DialogBackend) -> None:
        self._config = config
        self._backend = backend

    def pick_pack_archive(self) -> dict:
        return {"path": self._backend.choose_open(self._config.pack_filter_label, self._config.pack_filter_pattern)}

    def pick_save_path(self, suggested_name) -> dict:
        if not isinstance(suggested_name, str):
            raise ValueError("suggested_name must be a string")
        return {"path": self._backend.choose_save(sanitize_name(suggested_name, self._config))}

    def open_system_settings(self, target) -> None:
        uri = self._config.system_settings_targets.get(target) if isinstance(target, str) else None
        if uri is None:
            raise ValueError("target must be 'microphone_privacy'")
        self._backend.open_uri(uri)
