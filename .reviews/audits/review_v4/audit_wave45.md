# Audit wave 45 — rà soát nhất quán R-001..R-005 (chỉ đọc)

Ngày: 16/11/2026. Người audit: Orchestrator. Kết luận: **Pass cả năm làn**.

## Phạm vi và hình thức
- `git status --short` chỉ có `results/consistency/` (10 tệp: hai tệp mỗi làn). Không làn nào ghi ngoài phạm vi.
- CSV cả năm làn đúng tiêu đề cột. Tổng 108 phát hiện: A 8, B 55, C 45; cần quyết 35.

| Làn | Phát hiện | A / B / C | Cần quyết |
|---|---|---|---|
| R-001 engine | 30 | 1 / 14 / 15 | 11 |
| R-002 bench | 24 | 0 / 16 / 8 | 4 |
| R-003 ui | 11 | 3 / 5 / 3 | 5 |
| R-004 scripts | 21 | 1 / 8 / 12 | 3 |
| R-005 packaging | 22 | 3 / 12 / 7 | 12 |

## Lấy mẫu kiểm lại (Orchestrator tự chạy)
| Phát hiện | Kiểm | Kết quả |
|---|---|---|
| R1-001, R2-001..007, R4-003 | đếm `status: đang_chờ_triển_khai` | 20/20, đúng |
| R1-004/005 | grep `sec-fetch-site` | có ở `engine/cross_cutting/web_server/guard.py`, `app.py`, `subtitles_ws.py`; đúng |
| R1-008 | `.gitignore`, `git ls-files engine/calibration` | `*.wav` bị bỏ qua; `cal_en.wav`, `cal_vi.wav` có trên đĩa, **không có trong git**; đúng (nâng lên A: dựng từ bản sao sạch sẽ thiếu tệp) |
| R5-001 | grep `.iss` | có `MicrosoftEdgeWebview2Setup.exe` (bootstrapper); đúng |
| R5-005 | `results/packaging/p005_overinstall.txt` | dòng 55 `OVERINSTALL FAILED`; báo cáo P-005 giải thích là lỗi giả định của script; CLAUDE.md ghi "PASSED" là nói quá; đúng |
| R3-001/002 | grep ui/src/logic | `/glossary`, `/machine/*` chỉ còn trong chú thích; hợp đồng dòng 152, 209, 337, 345 còn `external`; đúng |
| R4-002 | `ls scripts/*/.venv` | chỉ `dataset_tools`, `survey`; đúng |

Chưa tự kiểm: số test thu (R1-012: 2554; R2-013: 866). VM không có môi trường chạy; chủ dự án chạy `--collect-only` trên Windows khi cập nhật CLAUDE.md §7.

## Đánh giá
Cả năm làn kết luận giống nhau, và mẫu kiểm khớp: **mã khớp hợp đồng 2.2.0 về hình dạng; chỗ lệch nằm ở tài liệu**. Không phát hiện nào cho thấy mã trái hợp đồng về hành vi. Các nhóm lệch:
1. Trạng thái workflow (20) chưa từng được cập nhật.
2. Lộ trình và CLAUDE.md §7 chậm hơn thực tế (roadmap_v3, roadmap_v4, `.plans/README.md`).
3. CLAUDE.md §2/§4 thiếu thư mục (`scripts/`, `cross_cutting`, `calibration`), lệnh (`text-eval`, `text-score`, `translate-text`), sai câu "mỗi thư mục một venv".
4. `.docs/02` lỗi thời ở đóng gói (WebView2, họ thư viện native), Bảng 7.2 chưa đối chiếu tiếng Anh, "bốn mức máy".
5. `.docs/03` còn câu "doanh nghiệp" trái điều cấm 5 đã nới.
6. `ui/docs/i1_decomposition.md` còn workflow ui đã xóa.
7. Hợp đồng cần làm rõ (không đổi hình dạng): Sec-Fetch-Site, `used_by` của ui, bên gọi `import-pack` của packaging, ba điểm `external` không còn ui gọi, `formats.id` "chờ duyệt", `session_state.active`.
8. Truy vết: số đo B-005 không có trong `results/`; nhật ký cài đè P-005.

## Lượt sửa 16/11 (Orchestrator, sau quyết định của chủ dự án)
- Chủ dự án duyệt sáu đề xuất: (1) Bảng 7.2 mức riêng tiếng Anh giọng Việt, giữ 450 ms, E1; (2) giữ WebView2 bootstrapper, sửa tài liệu; (3) `engine/calibration/*.wav` vào git (chủ dự án sửa `.gitignore`); (4) tóm tắt số đo B-005 vào `results/soak/` (việc D); (5) bài thử nhiễu sang C, bỏ máy hai thanh RAM; (6) bản zip chỉ là công cụ máy thử.
- **Đã sửa:** hợp đồng 2.2.0 làm rõ (20 status, cổng kiểm + Sec-Fetch-Site, `formats.id`, bản sao ui của shared_values, `manifest_version`, ghi chú bốn điểm external không còn ui gọi và bên gọi `import-pack` của bộ cài; `check_contract`: 0 lỗi); CLAUDE.md (mục 1, 2, 3, 4, quy ước 6, 13, thứ tự điều cấm, mục 7, 8); `.plans/README.md`; `roadmap_v3` (T-set, S5, G); `roadmap_v4` 1.1; `v4_scope` 1.1; `v4/lock_a_v4.md` 1.0 (khóa); `.docs/02` (Bảng 7.2, WebView2, thư viện native, bản zip, mục 2.2, ghi chú giấy phép); `.docs/03` (bước 1 quy tắc 7.1).
- **Chuyển sang việc D hoặc C (không sửa ở lượt này, cần mã hoặc phiên khác):** R1-012/R2-013/R3-007 (chạy lại test, ghi số); R3-003/004 (`ui/docs/i1_decomposition.md`, vùng ghi của ui); R4-007 (số đo B-005); R4-015 (hai khóa cấu hình không ai đọc); R5-002 (chuỗi chào `.iss`); R5-016, R5-007 (`build_installer.py`); R5-018 (mục loại trừ mồ côi). Các mục mức C còn lại: giữ trong CSV, sửa khi chạm tệp.
