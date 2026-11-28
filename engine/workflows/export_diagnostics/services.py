# ===WCA-CHECKPOINT-START===
# workflow: export_diagnostics
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: export_diagnostics-EXP-001
#     content: >
#       Gói chẩn đoán KHÔNG chữ, KHÔNG âm thanh (quy ước 6): mỗi dòng nhật ký được parse JSON rồi đặt text = null (kể cả nhật ký phiên đo,
#       log_text = true); dòng không phải đối tượng JSON (hỏng, dở dang vì phiên đang ghi, NaN) bị BỎ, không chép thô; số dòng bỏ in một dòng
#       stderr không có nội dung. Chỉ hai loại nội dung: logs/<tên tệp gốc> và settings.json (lấy từ manage_settings qua cổng
#       get_settings_local, chỉ giữ khóa của user_settings). Không hồ sơ máy, không token, không đường dẫn gói mô hình.
#   - id: export_diagnostics-EXP-002
#     content: >
#       Giới hạn max_bundle_bytes tính theo cỡ GỐC (chưa nén, trước khi xóa chữ) của tệp, mới nhất trước (mtime, rồi tên); tệp không vừa phần
#       còn lại thì lấy phần CUỐI của nó (cắt ở ranh giới dòng) rồi dừng. Tệp đang được ghi chỉ đọc tới cỡ lúc liệt kê. Tên gói theo
#       bundle_name_pattern; ghi nguyên tử (tệp tạm cùng thư mục + os.replace); sau mỗi lần xuất giữ keep_bundles gói mới nhất, gói vừa tạo
#       luôn được giữ. target_path khác null chỉ nhận khi Main bật accept_target_path (desktop, E-010); ở chế độ web luôn 400.
#   - id: export_diagnostics-EXP-003
#     content: >
#       Tên tải về chỉ được khớp ĐÚNG bundle_name_pattern (fullmatch): '..', '/', '\', '%2f' đã giải mã, NUL, tên lạ đều 400 trước khi chạm
#       đĩa; tên đúng mẫu mà không có tệp 404. Hợp đồng ghi nội dung tải về là bytes nên cả gói nằm trong bộ nhớ khi tải (giới hạn 200 MB ở
#       max_bundle_bytes giữ đỉnh chấp nhận được; zip nén thường nhỏ hơn nhiều).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Gói chẩn đoán không chữ, không token, đúng hai loại nội dung; xuất được khi phiên đo (log_text = true) đang chạy; tải về bằng token trong query. 22+ phép cắn đều bị bắt.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\export_diagnostics engine\tests\web\test_web_diagnostics.py engine\tests\contract\test_export_diagnostics_contract.py -q ;
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_web.py -m e2e -s -q -k diagnostics
#     result: >
#       Test làn: xem báo cáo E-009 (số ba lần). E2E thật: phiên vi->en log_text=true còn chạy, xuất -> tải 2991 byte, zip gồm logs/engine-<...>.jsonl, logs/s<phiên>.jsonl, settings.json;
#       78 dòng, mọi text null; nhật ký phiên gốc có 12 câu nhận dạng và không câu nào có trong gói; token không có trong gói.
#     recorded_at: 2026-10-25T01:40:00+07:00
#
# NOTES:
#   - content: >
#       Trên Windows DirEntry.stat() có thể trả cỡ cũ với tệp đang được ghi; LogFolder dùng os.stat(path) (test khóa: đọc tệp đang mở ghi, dòng dở bị bỏ). Hai lớp chặn tên tải về (parse_bundle_ref ở Entities
#       và BundleStore.read): bỏ MỘT lớp vẫn an toàn (cắn thử sống sót có chủ đích), bỏ CẢ HAI thì test đỏ. target_path ở chế độ desktop (cờ accept_target_path) đã có logic và test nhưng chưa có đường nào bật cờ
#       cho tới E-010 (E-010 đã bật cờ ở chế độ desktop, xem main.py build_web_routers).
#     written_at: 2026-10-25
#   - content: >
#       Hợp đồng không có tên sự kiện nhật ký cho việc xuất chẩn đoán (log_event_names) nên KHÔNG ghi sự kiện (điều cấm 3); chỉ một dòng stderr
#       không có nội dung. Đề xuất backlog: sự kiện machine/diagnostics_exported.
#     written_at: 2026-10-25
#   - content: >
#       E-009b A6: ExportDiagnosticsRouter/Service nhận event_log (ghi, không đọc nhật ký qua nó): sau khi zip ghi nguyên tử và dọn
#       gói cũ, ghi machine.diagnostics_exported (count = files_included, detail = bytes=<size_bytes>); lỗi ghi nhật ký chỉ cảnh báo
#       một lần, không hỏng việc xuất. Bỏ dòng stderr 'bundle exported' (D5 của E-009). Sự kiện nằm sau gói (không có trong gói vừa
#       tạo).
#     written_at: 2026-10-27
#   - content: >
#       E-028 (hợp đồng 2.7.0): USER_SETTINGS_KEYS thêm ui_theme (13 khóa, thứ tự theo hợp đồng); settings.json trong gói có 13 khóa, gói vẫn không chứa chữ.
#     written_at: 2026-11-22
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): accept_target_path đã có đường bật ở chế độ desktop.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import sys
import threading

from .entities import (
    BundleRef,
    ExportDiagnosticsConfig,
    ExportInvalid,
    ExportRequest,
    LogFileInfo,
    make_bundle,
    make_diagnostic_file,
    sanitize_log_line,
)

STAGE_MACHINE = "machine"
EVENT_EXPORTED = "diagnostics_exported"
DETAIL_BYTES_KEY = "bytes"
TARGET_PATH_ERROR = "target_path is only accepted in desktop mode"
SETTINGS_INDENT = 2


def _warn(message: str) -> None:
    print(f"export_diagnostics: {message}", file=sys.stderr)


class ExportDiagnosticsService:
    def __init__(self, config: ExportDiagnosticsConfig, logs, store, settings, names, event_log) -> None:
        self._event_log = event_log
        self._event_warned = False
        self._config = config
        self._logs = logs
        self._store = store
        self._settings = settings
        self._names = names
        self._lock = threading.Lock()  # một lần xuất mỗi lúc: tên, xóa gói cũ và ghi không đua nhau

    def export(self, request: ExportRequest) -> dict:
        if request.target_path is not None and not self._config.accept_target_path:
            raise ExportInvalid(TARGET_PATH_ERROR)
        settings = self._settings.read()
        with self._lock:
            default_destination = request.target_path is None
            if default_destination:
                file_name = self._names.new()
                destination = self._store.path_of(file_name)
            else:
                destination = self._checked_target(request.target_path)
                file_name = None
            writer = self._store.begin(destination)
            try:
                dropped = self._add_logs(writer)
                writer.add_text(
                    self._config.settings_entry_name, json.dumps(settings, ensure_ascii=False, indent=SETTINGS_INDENT) + "\n",
                )
                size = writer.commit()
            except BaseException:
                writer.abort()
                raise
            files = writer.entries
            if default_destination:
                self._prune(file_name)
        if dropped:
            _warn(f"dropped {dropped} unreadable log line(s)")
        self._log_exported(files, size)
        return make_bundle(destination, size, files)

    def _log_exported(self, files: int, size: int) -> None:
        """machine.diagnostics_exported (1.2.0): count = files_included, detail = bytes=<size>. Không tên tệp, không đường dẫn.
        Lỗi ghi nhật ký không làm hỏng việc xuất (gói đã ghi xong)."""
        try:
            self._event_log.emit(STAGE_MACHINE, EVENT_EXPORTED, count=files, detail=f"{DETAIL_BYTES_KEY}={size}")
        except Exception as exc:
            if not self._event_warned:
                self._event_warned = True
                _warn(f"event log failed ({type(exc).__name__}); further failures are silent")

    def fetch(self, ref: BundleRef) -> dict:
        return make_diagnostic_file(ref.file_name, self._store.read(ref.file_name))

    # ---- nội bộ ----

    def _checked_target(self, target_path: str) -> str:
        if not os.path.isabs(target_path) or os.path.isdir(target_path):
            raise ExportInvalid("target_path must be an absolute path to a file")
        if not os.path.isdir(os.path.dirname(target_path)):
            raise ExportInvalid("the folder of target_path does not exist")
        return target_path

    def _select_logs(self) -> list[tuple[LogFileInfo, int]]:
        """Nhật ký mới nhất trước tới khi đạt max_bundle_bytes (cỡ gốc); tệp cuối không vừa thì chỉ lấy phần cuối của nó."""
        remaining = self._config.max_bundle_bytes
        chosen: list[tuple[LogFileInfo, int]] = []
        for info in self._logs.list_logs(self._config.log_dir):
            if remaining <= 0:
                break
            take = min(info.size, remaining)
            chosen.append((info, take))
            remaining -= take
        return chosen

    def _add_logs(self, writer) -> int:
        dropped = [0]
        text_field = self._config.text_field

        def sanitized(info: LogFileInfo, take: int):
            for line in self._logs.read_lines(info, take):
                clean = sanitize_log_line(line, text_field)
                if clean is None:
                    if line.strip():
                        dropped[0] += 1
                    continue
                yield clean

        for info, take in self._select_logs():
            writer.add_lines(self._config.log_entry_prefix + info.name, sanitized(info, take))
        return dropped[0]

    def _prune(self, keep_name: str) -> None:
        """Giữ keep_bundles gói mới nhất; gói vừa tạo luôn được giữ."""
        others = [n for n in self._store.list_names() if n != keep_name]
        for name in others[self._config.keep_bundles - 1:]:
            if not self._store.delete(name):
                _warn("could not delete an old bundle")
