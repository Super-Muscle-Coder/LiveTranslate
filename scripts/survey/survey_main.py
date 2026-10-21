# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: main
# last_updated_by: coding-agent@2026-10-20#001
# last_updated_at: 2026-10-20T19:14:27+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-001
#     content: >
#       Máy có Avast/AVG Web Shield chặn TLS bằng chứng chỉ riêng (AVG Web/Mail Shield Root,
#       có trong kho Windows nhưng không có trong certifi). pip/urllib/huggingface_hub phải dùng
#       SSL_CERT_FILE trỏ tới bộ chứng chỉ xuất từ kho Windows (make_ca_bundle.py); không dùng
#       --trusted-host, không tắt diệt virus.
#   - id: survey-EXP-002
#     content: >
#       import transformers kéo torch vào sys.modules, nên tiến trình đo không được import nó;
#       log-mel Whisper tự viết bằng numpy (whisper_logmel.py), kiểm trong tiến trình khác
#       (verify_logmel.py, sai số 1.1e-5).
#   - id: survey-EXP-003
#     content: >
#       transformers 5.x không dựng được tokenizer T5 của VietAI/envit5-translation
#       ('dict' is not a Sequence), nên ct2-transformers-converter thất bại. Cách làm được:
#       convert_envit5.py đưa vào TransformersConverter một tokenizer thay thế dựng từ
#       spiece.model; trọng số không đổi.
#   - id: survey-EXP-004
#     content: >
#       Trên bộ 4 nhân giả lập (E4, P4), 3-4 luồng chậm hơn 2 luồng với sherpa-onnx (Zipformer,
#       Moonshine); trên full thì không. Chạy riêng 2 luồng là điểm tốt nhất trên 4 nhân.
#       Nguyên nhân chưa điều tra (xem survey-PROB-002).
#   - id: survey-EXP-005
#     content: >
#       Script đo dài phải ghi từng cấu hình khi xong và bỏ qua cấu hình đã có status ok khi
#       chạy lại (bench_mt.py, bench_concurrent.py), để tắt máy giữa chừng không mất dữ liệu
#       và không sinh dòng trùng. bench_asr.py chưa có cơ chế này: không chạy lại trên cùng tệp.
#
# UNSOLVED_PROBLEMS:
#   - id: survey-PROB-001
#     description: >
#       Văn bản giấy phép gốc không đọc được cho Zipformer-vi (kho HF chỉ có thẻ apache-2.0)
#       và envit5 (chỉ thẻ openrail, không có văn bản OpenRAIL của VietAI).
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-20#001
#         tried: >
#           Liệt kê tệp của hai kho ở đúng commit, tải README và các trang tham chiếu
#           (docs HF về giấy phép, licenses.ai).
#         result: Không có tệp LICENSE; chỉ có thẻ YAML. Ghi "không đọc được" trong s001_license_check.md.
#     next_suggested: >
#       Orchestrator hỏi tác giả (zzasdf, VietAI) hoặc xác định phiên bản OpenRAIL áp dụng;
#       nếu không có văn bản thì theo Bảng 6.1 chuyển sang phương án thay thế.
#   - id: survey-PROB-002
#     description: >
#       3-4 luồng chậm hơn 2 luồng trên bộ nhân E4/P4 (giả lập) và 1 luồng trên full chậm hơn
#       P4 1 luồng; nguyên nhân chưa rõ.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-20#001
#         tried: Chỉ ghi nhận số đo, chưa thử cách khác (chưa đổi affinity, chưa tắt hyper-threading logic).
#         result: Chưa điều tra.
#     next_suggested: >
#       Đo lại trên máy 4-6 nhân thật; trên máy này thử cố định affinity luồng trong thread pool
#       của ONNX Runtime (intra_op_thread_affinities) hoặc thử num_threads = số nhân - 1.
#
# EVIDENCE:
#   - claim: >
#       Môi trường đo khớp thông tin đã chốt (không lệch), tarball Zipformer-vi và Moonshine-base
#       trùng SHA-256 Orchestrator.
#     how: >
#       scripts\survey\.venv\Scripts\python scripts\survey\env_report.py (xem trường deviations);
#       scripts\survey\.venv\Scripts\python scripts\survey\verify_models.py
#     result: >
#       s001_env.jsonl 2 dòng, deviations rỗng; verify_models: models=15 hashed_files=92 mismatched=0 missing=0.
#     recorded_at: 2026-10-20T19:14:27+07:00
#   - claim: >
#       Mọi dòng trong s001_asr_speed.jsonl (300), s001_mt_speed.jsonl (24), s001_concurrent.jsonl (12)
#       có torch_imported false, và không có load_failed.
#     how: >
#       scripts\survey\.venv\Scripts\python scripts\survey\make_report.py (mục "Kiểm tra chung");
#       findstr /c:load_failed results\survey\s001_asr_speed.jsonl results\survey\s001_mt_speed.jsonl results\survey\s001_concurrent.jsonl
#     result: >
#       0 dòng torch_imported=true ở cả ba tệp; findstr không có kết quả; noisy_baseline: ASR 0/300, MT 5/24, concurrent 0/12.
#     recorded_at: 2026-10-20T19:14:27+07:00
#
# NOTES:
#   - content: >
#       Hợp đồng đang ở 1.0.0 (approved); phiên S-001 không phụ thuộc hợp đồng.
#     written_at: 2026-10-20
#   - content: >
#       Phép đo dịch bị ngắt giữa chừng do tắt máy theo yêu cầu chủ dự án (dòng 1-13 đo lúc 16:4x,
#       14-24 và toàn bộ concurrent đo sau khi mở lại máy, 18:2x-19:0x). Dùng
#       scripts\survey\.venv\Scripts\python scripts\survey\survey_main.py resume để chạy lại phần thiếu.
#     written_at: 2026-10-20
#   - content: >
#       Quyết định thay cho câu hỏi: dùng bộ chứng chỉ Windows cho SSL (AVG chặn TLS); chuyển envit5
#       bằng tokenizer thay thế (transformers 5.x lỗi); torch cài vào venv khảo sát từ
#       download.pytorch.org/whl/cpu chỉ để chuyển đổi và kiểm log-mel. Cả ba chưa có trong plan.
#     written_at: 2026-10-20
# ===WCA-CHECKPOINT-END===
"""Orchestrates the S-001 survey scripts (Viec 1-7). Not a product Main.

  python survey_main.py env       # Viec 1: append environment record
  python survey_main.py asr       # Viec 4 (re-running appends duplicates; use only on a fresh results dir)
  python survey_main.py mt        # Viec 5, resumes (skips configs with status ok)
  python survey_main.py conc      # Viec 6, resumes
  python survey_main.py tables    # Viec 7: s001_report_tables.md from JSONL
  python survey_main.py resume    # env + mt + conc + tables, only what is missing
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PY = sys.executable
STEPS = {
    "env": ["env_report.py"],
    "asr": ["bench_asr.py", "all"],
    "mt": ["bench_mt.py", "all"],
    "conc": ["bench_concurrent.py", "all"],
    "tables": ["make_report.py"],
}


def run(step):
    rc = subprocess.run([PY, str(HERE / STEPS[step][0]), *STEPS[step][1:]]).returncode
    if rc != 0:
        raise SystemExit(f"step {step} failed rc={rc}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "resume"
    for s in (["env", "mt", "conc", "tables"] if cmd == "resume" else [cmd]):
        run(s)
