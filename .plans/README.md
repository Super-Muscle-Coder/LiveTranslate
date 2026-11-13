# Mục lục `.plans/` (Orchestrator, cập nhật 13/11/2026)

Thư mục này chỉ Orchestrator ghi. Khi hai tệp mâu thuẫn: hợp đồng > plan của phiên > `CLAUDE.md` > tệp ở đây > `.docs/`. Tệp **đang dùng** phản ánh trạng thái hiện hành; tệp **lịch sử** giữ để truy vết, không cập nhật tiếp.

## Đang dùng (v3)
| Tệp | Vai trò |
|---|---|
| `roadmap_v3.md` | Tổng quan một trang v3 và trạng thái chặng |
| `v3_scope.md` | Quyết định D1-D13, tiêu chí C1-C6 (bản ghi quyết định; mục 8 = trạng thái hiện hành) |
| `v3/implementation_plan.md` | **Nguồn duy nhất** cho thứ tự đợt, kết quả từng đợt, việc còn mở |
| `v3/thresholds.md` | Khóa A, Khóa B (đã khóa, không nới) |
| `v3/core_decision.md` | Quyết định lõi dịch v3 và bằng chứng |
| `v3/eval_protocol.md` | Thang chấm, chống thiên lệch, quy tắc phiếu mù |
| `v3/m1_text_*`, `v3/blind_sheet_2/`, `v3/m1_audio_*`, `v3/research/` | Số đo và kết quả v3 |
| `v3/test_set_hashes.md` | Băm bộ kiểm tra (nội dung ở ngoài kho) |
| `owner/v3_dev/`, `owner/v3_test/` | Kịch bản bộ phát triển (đã băm), hướng dẫn viết và phiếu thu âm bộ kiểm tra |
| `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml`, `ownership.md` | Vận hành song song |
| `plan_skeleton.md`, `plan_skeleton_v2.md` | Khung plan (một mình / song song) |
| `cloud_run.md` | Quy tắc khi chạy phiên trên cloud |
| `<layer>/session<NNN>_plan.md` | Plan từng phiên (đã chạy xong là lịch sử của phiên đó) |

## Lịch sử (không viết tiếp)
| Tệp | Nội dung |
|---|---|
| `roadmap.md`, `history/claude_md_status_log_v1.md` | v1 (đến 02-04/11) |
| `roadmap_v2.md`, `v2_scope.md` | v2 (đóng 09/11) |
| `v3_inputs.md` | Đầu vào ITM cho v3 (09/11) |
| `contract_1_2/`, `o3/`, `review/` | Quyết định hợp đồng 1.2, O-3 (mô hình theo mức máy), R-001 (v1) |
| `owner/d001_*`, `owner/common_cases.md`, `owner/manual_checks_dev.md`, `owner/itm_handoff_v2.md`, `owner/rec_cal.py` | Dữ liệu D-1 (v1), kiểm tay, bàn giao ITM v2 |
| `v3/pre_recording_plan.md`, `v3/reinforce_plan.md`, `v3/h2_candidates.md`, `v3/contract_2_3_proposal.md`, `v3/m1_commands.md`, `v3/runbook_m1.md` | Kế hoạch v3 đã chạy xong hoặc không dùng (mỗi tệp có dòng trạng thái ở đầu) |

`owner/handover_check_answers.md`: chỉ chủ dự án đọc.
