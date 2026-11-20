# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: main
# last_updated_by: coding-agent@2026-11-20#C-005
# last_updated_at: 2026-11-20T00:00:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-001
#     content: >
#       s001b_* dùng lại S-001 bằng import, không sửa tệp S-001. Mỗi cấu hình một tiến trình con,
#       ghi ngay khi xong, bỏ qua cấu hình đã status ok khi chạy lại (s001b_asr_threads.py).
#   - id: survey-EXP-003
#     content: >
#       Chế độ đồng thời: cpu_over_wall của cả tiến trình gần số CPU logic ở mọi cấu hình (1,9-3,98) nên không phân
#       biệt tốt/xấu; phân biệt bằng số câu dịch xong. Dòng dưới 10 câu ghi low_sample, p95 null (chờ câu cuối tối đa 90 s).
#   - id: survey-EXP-002
#     content: >
#       sherpa-onnx 1.13.8 không phơi tùy chọn tắt chờ bận ra Python (onnxruntime.dll có khóa
#       session.intra_op.allow_spinning nhưng sherpa không đặt), nên không có đợt nhận dạng "tắt chờ bận".
#       CTranslate2 4.8.3 nạp libiomp5md.dll chứa OMP_WAIT_POLICY và KMP_BLOCKTIME (phiên 003 đo tác dụng).
#
# UNSOLVED_PROBLEMS:
#   - id: survey-PROB-001
#     description: >
#       Chưa chứng minh nguyên nhân chậm khi số luồng vượt số nhân là chờ bận; cpu_over_wall gần bằng
#       số nhân logic dù chỉ 2 luồng (P4 2 luồng 3,909) là dấu hiệu nhất quán, chưa phải bằng chứng.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-21#001
#         tried: Đo RTF và cpu_over_wall theo số luồng trên 5 bộ nhân (Zipformer-vi 27, Parakeet 10 cấu hình).
#         result: Có số đo (s001b_asr_threads.jsonl); không có cách tắt chờ bận phía sherpa để kiểm trực tiếp.
#       - attempt: 2
#         agent: coding-agent@2026-10-21#001
#         tried: Phiên 003 đo dịch (phase mt, 33 cấu hình gồm biến thể OMP_WAIT_POLICY / KMP_BLOCKTIME theo kế hoạch).
#         result: best_variant = default ở cả P2HT, P4, E4 (s001b_best_variant.json); không biến thể nào hơn mặc định, nguyên nhân chậm vẫn chưa chứng minh. (Ghi thêm 20/11/2026 từ NOTES phiên 003 cùng khối, C-005.)
#     next_suggested: >
#       Biến thể OpenMP đã đo ở phiên 003 (không hơn mặc định). Còn lại: với ORT (nhận dạng) cần onnxruntime riêng
#       để kiểm trực tiếp, hoặc dùng quy tắc số luồng.
#
# EVIDENCE:
#   - claim: >
#       s001b_asr_threads.jsonl có 37 dòng (27 Zipformer-vi + 10 Parakeet), đều status ok,
#       torch_imported false, không noisy_baseline, đủ trường bắt buộc.
#     how: >
#       scripts\survey\.venv\Scripts\python -c "import json;r=[json.loads(l) for l in open(r'results\survey\s001b_asr_threads.jsonl')];print(len(r),sum(x['status']=='ok' for x in r),sum(x['torch_imported'] for x in r),sum(x['noisy_baseline'] for x in r))"
#     result: 37 37 0 0
#     recorded_at: 2026-10-21T15:35:00+07:00
#   - claim: s001b_spin_api_check.json kết luận sherpa_spin_option_reachable_from_python false, ct2_openmp_runtime libiomp5md.dll.
#     how: scripts\survey\.venv\Scripts\python scripts\survey\s001b_spin_check.py
#     result: '{"sherpa_spin_option_reachable_from_python": false, "ort_has_allow_spinning_key": true, "ct2_openmp_runtime": ["libiomp5md.dll"], "ct2_env_variants_applicable": ["OMP_WAIT_POLICY", "KMP_BLOCKTIME"]}'
#     recorded_at: 2026-10-21T15:35:00+07:00
#   - claim: >
#       Phiên 003: s001b_mt_threads.jsonl có 33 dòng, 33 ok, torch 0, noisy 0, không lỗi/rỗng, đủ trường;
#       s001b_os_threads.json: luồng HĐH sherpa = 15+3(t-1) (t=1..4: 15, 18, 21, 24) cho cả hai mô hình.
#     how: >
#       scripts\survey\.venv\Scripts\python -c "import json;r=[json.loads(l) for l in open(r'results\survey\s001b_mt_threads.jsonl')];print(len(r),sum(x['status']=='ok' for x in r))"
#     result: 33 33 (kiểm tay các mục còn lại như trong claim)
#     recorded_at: 2026-10-21T18:59:22+07:00
#   - claim: >
#       Phiên 004: s001b_concurrent_threads.jsonl có 30 dòng, 30 ok, torch 0, noisy 0, low_sample 9.
#     how: >
#       scripts\survey\.venv\Scripts\python -c "import json;r=[json.loads(l) for l in open(r'results\survey\s001b_concurrent_threads.jsonl')];print(len(r),sum(x['status']=='ok' for x in r),sum(x['torch_imported'] for x in r),sum(x['noisy_baseline'] for x in r),sum(x['low_sample'] for x in r))"
#     result: 30 30 0 0 9
#     recorded_at: 2026-10-21T20:23:00+07:00
#
# NOTES:
#   - content: >
#       Đã đo: Zipformer-vi 27/27 cấu hình (14:47-15:15), Parakeet 10/10 (15:16-15:32). Chưa đo: gì còn lại là
#       nhận dạng tắt chờ bận (8 cấu hình), bỏ vì sherpa không có tùy chọn. Chạy lại/tiếp:
#       scripts\survey\.venv\Scripts\python scripts\survey\s001b_main.py --phase asr
#       Hợp đồng ở 1.0.0 (approved), phiên không phụ thuộc. Chưa xác định chắc bản ORT (DLL có chuỗi 1.13.0 và 1.28.2).
#       Chưa tra tài liệu của runtime OpenMP/ORT: chỉ kiểm chuỗi trong DLL.
#     written_at: 2026-10-21
#   - content: >
#       Phiên 003: Việc 4a xong (s001b_os_threads.json, 15:57-15:58). Việc 4 (phase mt) bắt đầu 16:02, người vận hành
#       dừng lúc ~16:05 vì cần dùng máy: đã đo 2/33 (P2HT default t=1, t=2), chưa đo 31 (còn lại default 13 + biến thể 18).
#       s001b_best_variant.json chưa tạo. Chạy tiếp (bỏ qua cấu hình đã ok):
#       scripts\survey\.venv\Scripts\python scripts\survey\s001b_main.py --phase mt
#       Cập nhật 18:59: Việc 4 XONG, 33/33 ok (đợt 1: 16:02-16:05, 2 cấu hình; đợt 2: 17:53-18:48, 31 cấu hình,
#       máy yên, mọi dòng noisy_baseline false). best_variant = default ở cả P2HT, P4, E4 (s001b_best_variant.json).
#       Lưu ý: trường session trong dòng mt và best_variant ghi "S-001b-1" vì s001b_common.py (không được sửa) đặt cứng.
#       Chưa làm: Việc 4b (Parakeet đã đủ 10/10 từ phiên 002, không còn gì thiếu).
#     written_at: 2026-10-21
#   - content: >
#       Phiên 004 (phase conc, report): Việc 5 XONG, 30/30 ok (24 cấu hình default: 19:25-20:12; 6 lượt lặp ô (3,2):
#       20:13-20:23; máy yên, 0 noisy_baseline). Không có cấu hình best_variant vì best_variant = default ở cả 3 bộ.
#       Việc 6 xong: results/survey/s001b_report.md và s001b_report_tables.md (python scripts\survey\s001b_make_report.py).
#       Chạy lại/tiếp: s001b_main.py --phase conc | conc_repeat | report. 9/30 dòng conc là low_sample (không trích số).
#       Lưu ý: trường session của dòng conc ghi "S-001b-1" (s001b_common.py đặt cứng, không sửa); lượt thử smoke (P4 1+1,
#       run_tag smoke) chỉ kiểm tay, không ghi vào JSONL.
#     written_at: 2026-10-21
# ===WCA-CHECKPOINT-END===
"""Orchestrates S-001b survey scripts (not a product Main).

  python s001b_main.py --phase spin      # Viec 2: s001b_spin_api_check.json
  python s001b_main.py --phase asr       # Viec 3: s001b_asr_threads.jsonl (resumes; optional model names after)
  python s001b_main.py --phase os        # Viec 4a: s001b_os_threads.json (OS thread count of sherpa)
  python s001b_main.py --phase mt        # Viec 4: s001b_mt_threads.jsonl + s001b_best_variant.json (resumes)
  python s001b_main.py --phase conc      # Viec 5: s001b_concurrent_threads.jsonl (24 default configs, resumes)
  python s001b_main.py --phase conc_repeat  # optional: 6 extra runs of the (3,2) cell
  python s001b_main.py --phase report    # Viec 6: s001b_report_tables.md (s001b_report.md is written by hand)
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PHASES = {"spin": ["s001b_spin_check.py"], "asr": ["s001b_asr_threads.py", "all"],
          "os": ["s001b_os_threads.py"], "mt": ["s001b_mt_threads.py", "all"],
          "conc": ["s001b_concurrent_threads.py", "all"], "conc_repeat": ["s001b_concurrent_threads.py", "repeat"],
          "report": ["s001b_make_report.py"]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=sorted(PHASES))
    ap.add_argument("models", nargs="*")
    a = ap.parse_args()
    cmd = PHASES[a.phase]
    raise SystemExit(subprocess.run([sys.executable, str(HERE / cmd[0]), *cmd[1:], *a.models]).returncode)
