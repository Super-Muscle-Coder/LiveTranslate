# Mục lục `.plans/` (Orchestrator, cập nhật 16/11/2026)

Thư mục này chỉ Orchestrator ghi. Khi hai tệp mâu thuẫn: hợp đồng > plan của phiên > `CLAUDE.md` > tệp ở đây > `.docs/`. Tệp **đang dùng** phản ánh trạng thái hiện hành; tệp **lịch sử** giữ để truy vết, không cập nhật tiếp.

## Đang dùng (v4)
| Tệp | Vai trò |
|---|---|
| `roadmap_v4.md` | Lộ trình v4 và trạng thái phiên |
| `v4_scope.md` | Phạm vi v4 (A tiếng Anh giọng Việt; B tiếng Nga có cổng; D dọn nợ; C phát hành) |
| `v4/research/asr_ru_survey_v4.md` | Khảo sát mô hình ASR tiếng Anh và tiếng Nga (15/11) |
| `v4/lock_a_v4.md` | Khóa A-v4 (ngưỡng nhóm A, khóa trước bộ kiểm tra) |
| `v4/contract_3_0_decisions.md`, `v4/contract_3_0_draft/` | Đề xuất hợp đồng 3.0.0 (ngưỡng im lặng theo gói) — **không dùng** (chủ dự án chọn giữ 450 ms, 16/11); giữ để truy vết |
| `review_v4/review_plan.md` | Rà soát nhất quán wave 45, làn R-001..R-005 (khác R-001 của v1 ở `review/`) |
| `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml`, `ownership.md` | Vận hành song song |
| `plan_skeleton.md`, `plan_skeleton_v2.md` | Khung plan (một mình / song song) |
| `cloud_run.md` | Quy tắc khi chạy phiên trên cloud |
| `<layer>/session<NNN>_plan.md` | Plan từng phiên (đã chạy xong là lịch sử của phiên đó) |

## Lịch sử (không viết tiếp)
| Tệp | Nội dung |
|---|---|
| `roadmap_v3.md`, `v3_scope.md`, `v3/` | v3 (đóng 15/11): thứ tự đợt `v3/implementation_plan.md`, ngưỡng `v3/thresholds.md`, lõi dịch `v3/core_decision.md`, kết luận `v3/s5_results.md` |
| `owner/v3_dev/`, `owner/v3_test/` | Kịch bản bộ phát triển và bộ kiểm tra v3 |
| `roadmap.md`, `history/claude_md_status_log_v1.md` | v1 (đến 02-04/11) |
| `roadmap_v2.md`, `v2_scope.md` | v2 (đóng 09/11) |
| `v3_inputs.md` | Đầu vào ITM cho v3 (09/11) |
| `contract_1_2/`, `o3/`, `review/` | Quyết định hợp đồng 1.2, O-3 (mô hình theo mức máy), R-001 (v1) |
| `owner/d001_*`, `owner/common_cases.md`, `owner/manual_checks_dev.md`, `owner/itm_handoff_v2.md`, `owner/rec_cal.py` | Dữ liệu D-1 (v1), kiểm tay, bàn giao ITM v2 |
| `v3/pre_recording_plan.md`, `v3/reinforce_plan.md`, `v3/h2_candidates.md`, `v3/contract_2_3_proposal.md`, `v3/m1_commands.md`, `v3/runbook_m1.md` | Kế hoạch v3 đã chạy xong hoặc không dùng (mỗi tệp có dòng trạng thái ở đầu) |

`owner/handover_check_answers.md`: chỉ chủ dự án đọc.
