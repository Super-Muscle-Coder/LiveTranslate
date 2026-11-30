# Mục lục `.plans/` (Orchestrator, cập nhật 30/11/2026)

Thư mục này chỉ Orchestrator ghi. Khi hai tệp mâu thuẫn, thứ tự ưu tiên là: hợp đồng > plan của phiên > `CLAUDE.md` > tệp ở đây > `.docs/`. Tệp **đang dùng** phản ánh trạng thái hiện hành. Tệp **lịch sử** được giữ để truy vết, không cập nhật tiếp, và **không bao giờ xóa**.

## Đang dùng (vận hành chung)
| Tệp | Vai trò |
|---|---|
| `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml` (từ wave 45), `ownership.md` | Vận hành song song |
| `plan_skeleton.md`, `plan_skeleton_v2.md` | Khung plan cho một làn và cho nhiều làn song song |
| `cloud_run.md` | Quy tắc khi chạy phiên trên cloud |
| `<layer>/session<NNN>_plan.md`, `packaging/p<NNN>_plan.md`, `integration/i<NNN>_plan.md` | Plan từng phiên. Giữ nguyên đường dẫn vì audit trỏ tới. Phiên đã chạy xong thì plan là lịch sử của phiên đó |

## v5 (đóng 30/11 sau khi giao 5.0.0; giữ tại chỗ vì audit trỏ tới)
| Tệp | Nội dung |
|---|---|
| `roadmap_v5.md`, `v5_scope.md` (mục 8: kết quả), `v5_inputs.md` | Lộ trình, phạm vi, đầu vào v5 |
| `v5/release_5_0_plan.md` | Kế hoạch phát hành (N1–N18, đợt 87–93) |
| `v5/debt_5_0_final.md` | Danh sách nợ cuối: D1–D21, V1–V6, **giới hạn đã biết L1–L11** |
| `v5/release_notes_5_0_0.md` | Release notes cho người dùng (tiếng Anh) |
| `v5/acceptance_5_0_0.md` | Danh sách nghiệm thu và kết quả (phần A; web W1–W11; app A1–A8) |
| `v5/lock_*.md`, `v5/a1_results.md`, `v5/a2_decision.md`, `v5/b0_de_results.md` | Khóa ngưỡng (soạn trước khi đo) và kết quả |
| `v5/cleanup_policy_v5.md` | Quy tắc dọn dẹp và rà khung K1–K12 |
| `v5/ui_theme_v5.md`, `v5/u020_findings.md`, `v5/brand/` | Giao diện hai chế độ, logo (PNG, ICO, bản trắng, ảnh trình cài) |
| `v5/contract_2_7_draft/` | Nháp hợp đồng 2.7.0, đã áp dụng |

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
| `.reviews/audits/audit_engine_e033.md`, `audit_engine_e034.md` (30/11) | `.reviews/audits/engine/` |

`owner/handover_check_answers.md`: chỉ chủ dự án đọc.
