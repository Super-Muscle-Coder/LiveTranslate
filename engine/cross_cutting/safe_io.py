# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting
# clause: clause_b_engine
# component: safe_io
# last_updated_by: coding-agent@2026-10-31#E010
# last_updated_at: 2026-10-31T19:30:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Ghi stdout/stderr không sập khi luồng là None (tiến trình đóng băng không cmd).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\desktop\test_safe_io.py -q
#     result: >
#       xem báo cáo phiên E-010
#     recorded_at: 2026-10-31T19:30:00+07:00
#
# NOTES:
#   - content: >
#       Khi chạy đóng băng với console=False, sys.stdout và sys.stderr là None; print/write trần ném AttributeError. Mọi nơi Main và hạ tầng
#       cắt ngang cần ghi chữ phải đi qua hai hàm này. Lỗi ghi (đĩa, ống đóng) cũng bị nuốt: ghi chẩn đoán không được làm sập engine.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Ghi stdout/stderr an toàn khi luồng không tồn tại (bản đóng băng không cửa sổ cmd)."""
from __future__ import annotations

import sys


def _write(stream, text: str) -> bool:
    if stream is None:
        return False
    try:
        stream.write(text)
        stream.flush()
    except (OSError, ValueError, AttributeError):
        return False
    return True


def write_stderr(text: str) -> bool:
    """True nếu đã ghi được. Không bao giờ ném."""
    return _write(sys.stderr, text)


def write_stdout(text: str) -> bool:
    return _write(sys.stdout, text)
