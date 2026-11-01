# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P002
# last_updated_at: 2026-10-31T20:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Điểm vào của LiveTranslate.exe (không console). Chỉ làm một việc: nếu dòng lệnh không có --mode thì thêm "--mode desktop"
#       (mặc định của main.py là web, engine/ không được sửa ở phiên P-002), rồi gọi main.run. Không có logic nghiệp vụ.
#       stdout/stderr có thể là None (không console): không print, không reconfigure khi là None.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Điểm vào của LiveTranslate.exe: engine ở chế độ desktop mặc định."""
from __future__ import annotations

import sys


def with_default_mode(argv: list[str]) -> list[str]:
    """Thêm `--mode desktop` khi người gọi chưa chọn chế độ; giữ nguyên mọi tham số khác."""
    if any(token == "--mode" or token.startswith("--mode=") for token in argv):
        return list(argv)
    return ["--mode", "desktop", *argv]


def entry() -> int:
    import main  # engine/main.py; PyInstaller thấy nó qua hiddenimports của engine.spec (import muộn để test không cần engine trên sys.path)

    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            stream.reconfigure(encoding="utf-8", errors="replace")
    return main.run(with_default_mode(sys.argv[1:]))


if __name__ == "__main__":
    sys.exit(entry())
