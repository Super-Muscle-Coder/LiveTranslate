# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: main
# last_updated_by: coding-agent@2026-10-30#007
# last_updated_at: 2026-10-30T15:40:00+07:00
#
# EXPERIENCES:
#   - id: survey-S002-EXP-001
#     content: >
#       s002_* chạy model trực tiếp qua thư viện (như S-001), không dùng engine/bench. Mỗi mô hình nhận dạng một
#       tiến trình con, ghi từng đoạn ngay (chạy lại bỏ qua đoạn đã có). Bộ đọc manifest (s002_common.load_clips)
#       từ chối yêu cầu `test` và bỏ đoạn `test` trước khi dựng đường dẫn âm thanh.
#   - id: survey-S002-EXP-002
#     content: >
#       COMET không cài được vào venv khảo sát (unbabel-comet cần numpy 1.26, venv có numpy 2.4.6): dùng
#       bench\comet\.venv + bench\comet\score_comet.py làm tiến trình con (đọc, không sửa bench), mô hình ở
#       E:\LiveTranslate_models\comet. sacrebleu 2.6.0 và pytest 9.2.0 đã thêm vào venv khảo sát.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: s002_asr.jsonl 675 dòng (5 mô hình), 0 dòng split test; s002_mt.jsonl 708 dòng dịch; chuẩn hóa khớp bench 0/807 văn bản khác.
#     how: scripts\survey\.venv\Scripts\python scripts\survey\s002_check_norm.py
#     result: '{"references_checked": 120, "hypotheses_checked": 675, "edge_cases_checked": 12, "texts_checked": 807, "differing": 0}'
#     recorded_at: 2026-10-30T15:11:06+07:00
#   - claim: test của s002 xanh 3 lần (25 passed); 9 phép cắn đều bị bắt (1 phép đầu về bootstrap sống sót vì đảo thứ tự không đổi đa tập, thay bằng rút độc lập).
#     how: scripts\survey\.venv\Scripts\python -m pytest scripts\survey\tests -q
#     result: 25 passed, 25 passed, 25 passed
#     recorded_at: 2026-10-30T15:35:00+07:00
#
# NOTES:
#   - content: >
#       Thứ tự lệnh: xem README_s002.md. Cập nhật cuối phiên: xem báo cáo cuối phiên.
#     written_at: 2026-10-30
# ===WCA-CHECKPOINT-END===
"""Orchestrates the S-002 survey scripts (not a product Main).

  python s002_main.py --phase asr        # Viec 2: results/survey/s002_asr.jsonl (resumes)
  python s002_main.py --phase mt         # Viec 3: results/survey/s002_mt.jsonl (rewritten whole, COMET at the end)
  python s002_main.py --phase norm       # compare normalisation with bench (must report 0 differing texts)
  python s002_main.py --phase report     # Viec 4: s002_report.md, s002_summary.json
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PHASES = {"asr": ["s002_asr.py", "all"], "mt": ["s002_mt.py", "run"], "norm": ["s002_check_norm.py"],
          "report": ["s002_analyze.py"]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=sorted(PHASES))
    ap.add_argument("models", nargs="*")
    a = ap.parse_args()
    cmd = PHASES[a.phase]
    raise SystemExit(subprocess.run([sys.executable, str(HERE / cmd[0]), *cmd[1:], *a.models]).returncode)
