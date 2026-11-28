# ===WCA-CHECKPOINT-START===
# workflow: manage_settings
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: manage_settings-EXP-001
#     content: >
#       Tệp thiếu -> mặc định (cấu hình). Tệp không đọc được, không phải JSON, hoặc sai hình dạng/ràng buộc (kể cả bool lẫn int,
#       thiết bị lệch cặp) -> mặc định và cảnh báo stderr một lần; các lệnh đọc KHÔNG BAO GIỜ ghi, nên tệp hỏng còn nguyên cho tới
#       khi save_settings thay thế. Ghi nguyên tử: tệp tạm cùng thư mục, flush + fsync, os.replace; lỗi giữa chừng xóa tệp tạm và
#       không đụng tệp cũ. Một khóa threading.Lock cho đọc-ghi. Tệp tạm mồ côi bị bỏ qua vì chỉ đọc đúng settings_file.
#   - id: manage_settings-EXP-002
#     content: >
#       Kiểm chặt ở Entities (settings_from_dict): đúng 9 khóa lúc viết (nay 13, xem E-014b và E-028) + direction đúng 2 khóa; bool bị loại khỏi số; NaN/Infinity/ngoài
#       khoảng bị loại; tên thiết bị và loại driver cùng null hoặc cùng chuỗi không rỗng. Mã ngôn ngữ chỉ kiểm định dạng, không kiểm
#       có gói hay không (ngôn ngữ là dữ liệu của gói). Routers chỉ đổi SettingsInvalid thành 400; lỗi ghi đĩa thành 500.
#   - id: manage_settings-EXP-E014b
#     content: >
#       E-014b: user_settings 12 khóa lúc đó (nay 13 từ E-028, xem NOTES). Tệp cài đặt cũ (thiếu session_mode, conversation_languages, read_language) vẫn hợp lệ: settings_from_dict(from_file=True) điền mặc định, không ghi đè tệp; PUT luôn đòi đủ số khóa hiện hành (12 lúc đó, nay 13) và từ chối khóa thừa. ui_language mặc định khi CHƯA CÓ tệp (hoặc tệp hỏng) theo ManageSettingsConfig.system_locale do Main đọc (vi* -> vi, khác -> en, không xác định -> default_ui_language); giá trị đã lưu luôn thắng. Ánh xạ nằm ở configs.toml, entities.py không chứa mã ngôn ngữ nào.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test manage_settings và test hợp đồng xanh, ổn định qua ba lần chạy liên tiếp.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\manage_settings engine\tests\contract\test_manage_settings_contract.py -q
#     result: >
#       64 test (manage_settings + hợp đồng) xanh ba lần; 4 phép cắn bị bắt: ghi không nguyên tử,
#       bool lẫn int, đọc làm hỏng/ghi đè tệp hỏng, thiết bị lệch cặp.
#     recorded_at: 2026-10-24T09:45:00+07:00
#
# NOTES:
#   - content: >
#       Main ráp ManageSettingsRouter với ManageSettingsConfig.from_values(settings_file, read_workflow_configs()); settings_file lấy
#       từ environment_config (engine.toml paths.settings_file dưới data_root). Workflow không dùng event_log (hợp đồng không có tên
#       sự kiện cho nó). get_settings_local là lối vào in_process cho export_diagnostics (E-009).
#     written_at: 2026-10-24
#   - content: >
#       E-009b A2: dải cỡ chữ lấy từ shared_values.subtitle_font_scale_range (ManageSettingsConfig.from_values(settings_file,
#       font_scale_range, internal)); font_scale_min/font_scale_max đã bỏ khỏi configs.toml, không còn hai nguồn. Main ráp trong
#       build_pipeline_routers (không còn trong build_web_routers). get_settings_local còn bên gọi translate_text (glossary_enabled).
#     written_at: 2026-10-27
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-028 (hợp đồng 2.7.0): user_settings 13 khóa, thêm ui_theme (light|dark|system, dùng chung tập THEMES với subtitle_theme). Mặc định default_ui_theme trong configs.toml.
#       Tệp cũ thiếu ui_theme (kể cả tệp 1.x thiếu cả bốn khóa) vẫn hợp lệ: from_file điền mặc định qua SETTINGS_KEYS_ADDED_IN_V2_7, KHÔNG suy từ subtitle_theme, không ghi đè tệp.
#       PUT đòi đủ 13 khóa (thiếu -> 400 ERR_VALIDATION; router trả 400, không phải 422). subtitle_theme giữ nguyên, độc lập.
#     written_at: 2026-11-22
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): số khóa của user_settings ghi rõ theo thời điểm (9, 12, nay 13).
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import threading

from .entities import ManageSettingsConfig, SettingsInvalid, UserSettings, default_settings, settings_from_dict


def _warn(message: str) -> None:
    print(f"manage_settings: {message}", file=sys.stderr)


class ManageSettingsService:
    def __init__(self, config: ManageSettingsConfig, store):
        self._config = config
        self._store = store
        self._lock = threading.Lock()
        self._warned = False

    def get(self) -> UserSettings:
        with self._lock:
            return self._load()

    def save(self, settings: UserSettings) -> UserSettings:
        """Thay toàn bộ cài đặt. Lỗi ghi (OSError) lan lên cho Routers đổi thành 500."""
        with self._lock:
            self._store.write_atomic(settings.as_dict())
        return settings

    def _load(self) -> UserSettings:
        try:
            raw = self._store.read()
        except (OSError, ValueError) as exc:
            self._warn_once(f"settings file unreadable ({type(exc).__name__}); using defaults")
            return default_settings(self._config)
        if raw is None:
            return default_settings(self._config)
        try:
            return settings_from_dict(raw, self._config, from_file=True)
        except SettingsInvalid:
            self._warn_once("settings file has the wrong shape; using defaults")
            return default_settings(self._config)

    def _warn_once(self, message: str) -> None:
        if not self._warned:
            self._warned = True
            _warn(message)
