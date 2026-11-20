# Mục lục `.plans/` (Orchestrator, cập nhật 20/11/2026)

Thư mục này chỉ Orchestrator ghi. Khi hai tệp mâu thuẫn, thứ tự ưu tiên là: hợp đồng > plan của phiên > `CLAUDE.md` > tệp ở đây > `.docs/`. Tệp **đang dùng** phản ánh trạng thái hiện hành. Tệp **lịch sử** được giữ để truy vết, không cập nhật tiếp, và **không bao giờ xóa**.

## Đang dùng (v5, đang soạn)
| Tệp | Vai trò |
|---|---|
| `v5_scope.md` | Phạm vi v5 (nháp, chờ duyệt) |
| `v5_inputs.md` | Ý của chủ dự án và việc còn mở từ v4 |
| `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml` (từ wave 45), `ownership.md` | Vận hành song song |
| `plan_skeleton.md`, `plan_skeleton_v2.md` | Khung plan (một làn / song song) |
| `cloud_run.md` | Quy tắc khi chạy phiên trên cloud |
| `<layer>/session<NNN>_plan.md`, `packaging/p<NNN>_plan.md` | Plan từng phiên. Đường dẫn giữ nguyên vì audit trỏ tới. Phiên đã chạy xong thì plan là lịch sử của phiên đó |

## v4 (đóng 20/11; giữ tại chỗ vì nhiều audit trỏ tới)
| Tệp | Nội dung |
|---|---|
| `roadmap_v4.md`, `v4_scope.md` | Lộ trình và phạm vi v4 |
| `v4/` | Khảo sát ASR (`research/`), khóa A-v4 và B0, kết quả S5-A và B0, đề xuất hợp đồng 3.0.0 **không dùng** |
| `review_v4/` | Rà soát nhất quán wave 45 |
| `cleanup_v4/` | Dọn mã wave 59 (C-001..C-005) |
| `owner/v4_manual_test.md` | Kiểm tay v4 |

## Lịch sử
| Tệp | Nội dung |
|---|---|
| `v3/` | v3 (đóng 15/11): thứ tự đợt `v3/implementation_plan.md`, ngưỡng `v3/thresholds.md`, lõi dịch `v3/core_decision.md`, kết luận `v3/s5_results.md`. Giữ tại chỗ vì công cụ `.reviews/tools/v3_*` và audit trỏ tới |
| `history/v3/` | `roadmap_v3.md`, `v3_scope.md`, `v3_inputs.md` |
| `history/v2/` | `roadmap_v2.md`, `v2_scope.md`, `o3/` (O-3: mô hình theo mức máy) |
| `history/v1/` | `roadmap.md`, `claude_md_status_log_v1.md`, `contract_1_2/` (quyết định hợp đồng 1.2), `review/` (R-001 của v1) |
| `lanes/history/` | Tệp làn wave 24 đến 44 |
| `owner/v3_dev/`, `owner/v3_test/` | Kịch bản bộ phát triển và bộ kiểm tra v3 |
| `owner/d001_*`, `owner/common_cases.md`, `owner/manual_checks_dev.md`, `owner/itm_handoff_v2.md`, `owner/rec_cal.py` | Dữ liệu D-1 (v1), kiểm tay, bàn giao ITM v2 |

## Bảng dời chỗ (20/11/2026; chỉ dời, không xóa)
| Đường dẫn cũ | Đường dẫn mới |
|---|---|
| `.plans/roadmap.md` | `.plans/history/v1/roadmap.md` |
| `.plans/history/claude_md_status_log_v1.md` | `.plans/history/v1/claude_md_status_log_v1.md` |
| `.plans/contract_1_2/` | `.plans/history/v1/contract_1_2/` |
| `.plans/review/` | `.plans/history/v1/review/` |
| `.plans/roadmap_v2.md`, `.plans/v2_scope.md`, `.plans/o3/` | `.plans/history/v2/…` |
| `.plans/roadmap_v3.md`, `.plans/v3_scope.md`, `.plans/v3_inputs.md` | `.plans/history/v3/…` |
| `.plans/lanes/wave24*.toml` … `wave44.toml` | `.plans/lanes/history/` |
| `.reviews/audits/audit_wave25c.md`, `audit_wave35..39.md` | `.reviews/audits/history/` |
| `.reviews/audits/review/`, `.reviews/prompts/review/` (R-001 v1) | `.reviews/audits/history/review_v1/`, `.reviews/prompts/history/review_v1/` |

`owner/handover_check_answers.md`: chỉ chủ dự án đọc.
