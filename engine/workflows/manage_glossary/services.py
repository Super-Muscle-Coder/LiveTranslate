# ===WCA-CHECKPOINT-START===
# workflow: manage_glossary
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: manage_glossary-EXP-001
#     content: >
#       Tệp thuật ngữ hỏng, thiếu hay sai hình dạng được coi là rỗng và chỉ cảnh báo stderr một lần; các lệnh đọc không bao giờ
#       ghi. Chỉ lần save kế tiếp mới ghi đè (và chỉ giữ bảng vừa lưu). Ghi nguyên tử: tệp tạm cùng thư mục (mkstemp), fsync,
#       os.replace; lỗi giữa chừng xóa tệp tạm và không đụng tệp cũ. Hai test khóa điều này bằng cách làm hỏng os.replace và
#       json.dump giữa chừng (adapter dùng tên json.dump qua module nên test thay được).
#   - id: manage_glossary-EXP-002
#     content: >
#       Hình dạng (khóa thừa/thiếu, kiểu, mã ngôn ngữ) kiểm ở Routers và ra 400 (http) hoặc ValueError (local); giới hạn nghiệp vụ
#       (độ dài sau bỏ khoảng trắng, trùng source_term sau casefold đầy đủ, số mục) kiểm ở Services/Entities bằng GlossaryInvalid
#       rồi Routers đổi thành 400. Trùng so sau casefold của chuỗi đã bỏ khoảng trắng (STRASSE và straße là một).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test không cần mô hình của manage_glossary và test hợp đồng xanh, ổn định qua ba lần chạy liên tiếp.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\manage_glossary engine\tests\contract\test_manage_glossary_contract.py -q
#     result: >
#       Xem báo cáo cuối phiên E-005 (49 test manage_glossary + 9 test hợp đồng, ba lần xanh, 23/10/2026).
#     recorded_at: 2026-10-23T15:20:00+07:00
#   - claim: >
#       Phép cắn: ghi tệp không nguyên tử làm đỏ ba test (đọc lại sau khi lưu, os.replace hỏng, json.dump hỏng giữa chừng).
#     how: >
#       Thay dòng os.replace của GlossaryStore.write_atomic bằng ghi thẳng vào đích, chạy engine\tests\manage_glossary, khôi phục.
#     result: >
#       3 failed (test_saved_tables_survive_a_new_router_instance, test_write_is_atomic_when_replace_fails,
#       test_write_is_atomic_when_dumping_fails_midway); sau khôi phục xanh.
#     recorded_at: 2026-10-23T15:20:00+07:00
#
# NOTES:
#   - content: >
#       G1-G3 của plan hiện thực nguyên văn. Điểm chọn thêm: (a) save luôn ghi lại tệp với danh sách các chiều còn bảng (entries rỗng
#       xóa bảng của chiều đó; không còn chiều nào thì tệp là []); (b) get_glossary_local không có nhãn
#       400 nên chiều sai hình dạng ném ValueError và lỗi khác để lan lên (Main/translate_text đã bọc); (c) ManageGlossaryRouter
#       nhận thêm đối số từ khóa store để test thay kho; (d) không khóa tệp giữa các tiến trình (chỉ một engine chạy một lúc).
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-006, Main; đã làm): ráp ManageGlossaryRouter với ManageGlossaryConfig.from_values(glossary_file, read_workflow_configs()),
#       glossary_file lấy từ environment_config (engine.toml paths.glossary_file dưới data_root); trao ManageGlossaryRouter.get_glossary_local
#       cho TranslateTextRouter làm glossary_lookup; hai điểm giao tiếp http chờ máy chủ cục bộ (E-007) với kiểm token, Host, Origin
#       ở lớp máy chủ (quy ước 13). Workflow nền tảng không liên quan: workflow này không cần event_log.
#     written_at: 2026-10-23
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): ghi chú 'cần từ làn khác' đã làm ở E-006 và E-007.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import threading

from .entities import (
    Direction,
    GlossaryTable,
    ManageGlossaryConfig,
    normalize_table,
    table_from_dict,
)


def _warn(message: str) -> None:
    print(f"manage_glossary: {message}", file=sys.stderr)


class ManageGlossaryService:
    def __init__(self, config: ManageGlossaryConfig, store):
        self._config = config
        self._store = store
        self._lock = threading.Lock()
        self._warned = False

    def get(self, direction: Direction) -> GlossaryTable:
        with self._lock:
            return self._find(self._load(), direction)

    def save(self, table: GlossaryTable) -> GlossaryTable:
        """G3: thay toàn bộ bảng của đúng chiều đó, giữ nguyên chiều khác. Ném GlossaryInvalid nếu vi phạm giới hạn."""
        cleaned = normalize_table(table, self._config)
        with self._lock:
            kept = [t for t in self._load() if t.direction != cleaned.direction]
            if cleaned.entries:
                kept.append(cleaned)
            self._store.write_atomic([t.as_dict() for t in kept])
        return cleaned

    def _find(self, tables: list, direction: Direction) -> GlossaryTable:
        for table in tables:
            if table.direction == direction:
                return table
        return GlossaryTable(direction, ())

    def _load(self) -> list:
        """G1: tệp thiếu, hỏng hay sai hình dạng coi như rỗng (cảnh báo một lần), không ghi đè khi chỉ đọc."""
        try:
            raw = self._store.read()
        except (OSError, ValueError) as exc:
            self._warn_once(f"glossary file unreadable ({type(exc).__name__}); treated as empty")
            return []
        if raw is None:
            return []
        if not isinstance(raw, list):
            self._warn_once("glossary file has the wrong shape; treated as empty")
            return []
        tables: list = []
        seen = set()
        for item in raw:
            table = table_from_dict(item)
            if table is None or table.direction in seen:
                self._warn_once("glossary file has the wrong shape; treated as empty")
                return []
            seen.add(table.direction)
            tables.append(table)
        return tables

    def _warn_once(self, message: str) -> None:
        if not self._warned:
            self._warned = True
            _warn(message)
