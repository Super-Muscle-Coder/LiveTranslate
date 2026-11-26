# Audit I-001 (G11: tích hợp trên cây sạch từ commit `75fc1e9`), 26/11/2026

**Kết luận: G11 ĐẠT.** Không có test sản phẩm nào đỏ. Hai chỗ hở của lượt agent đã được lấp bằng hai lượt chủ dự án chạy.

## Kết quả cuối

| Bộ | Kết quả | So với số đã khai |
|---|---|---|
| engine, `packs` | 2767 passed + 8 skipped | khớp E-031 |
| engine e2e, thư mục gộp `packs_all` (v1 cộng `packs_release_v5`), chủ dự án chạy | **32 passed + 1 skipped** (cửa sổ desktop) | — |
| ui | 1714 passed; lint và build sạch | khớp U-022 |
| bench, cây sạch | 904 passed + 10 skipped | tổng khớp; giải thích bên dưới |
| bench, cây làm việc (chủ dự án chạy) | 906 passed + 8 skipped | khớp B-021 |
| bench `test_installed_packs.py` | 18 passed | — |
| `punct_survey` | 133 | khớp |
| `a0_data` | 33 | khớp |
| `log_tools` | 20 | — |
| packaging | 159 | khớp |
| công cụ kiểm phạm vi | 12 | — |
| bộ kiểm hợp đồng | OK | — |
| ghim hợp đồng trong test | toàn bộ là 2.8.0 | — |

## Hai chỗ hở và cách lấp

1. **Lượt engine `packs_v5` có 27 lỗi chuẩn bị. Lỗi của plan:** thư mục chỉ có gói v5. Hai test `e2e/test_replay_sentence_assembly.py` cần cả gói v4 lẫn gói `punct`, nên ở cả hai lượt của agent đều chưa chạy.
   - **Lấp:** chủ dự án chạy `engine/tests/e2e` trên cây sạch với thư mục gộp. Kết quả 32 passed, 0 failed, 0 errors.
   - Nhật ký có dòng tổng kết của E-027: 24 → 14 câu (10 theo lặng, 4 theo mô hình), `punct_applied` p95 32 ms. Vậy ghép câu đầu cuối **đã chạy** trên cây sạch.
2. **Bench lệch cách tách (904 + 10 so với 906 + 8).**
   - So danh sách bỏ qua: khác nhau đúng 2 test ở `tests/engine/test_engine_run_replay.py:29`.
   - Khi không đặt `LT_PACK_ARCHIVES_DIR`, test mặc định tìm `REPO_ROOT.parent / "LiveTranslate_models" / "packs"`. Ở cây làm việc đường này là `E:\LiveTranslate_models\packs` nên có. Ở cây sạch `E:\LiveTranslate_g11\<sha>\`, đường này rơi vào `E:\LiveTranslate_g11\LiveTranslate_models\packs` nên không có.
   - **Không phải tệp bị `.gitignore` giữ lại**, chỉ là đường mặc định tương đối theo vị trí kho. Không cần sửa.

## Chưa chạy ở cả hai cây
Các test này cần phần cứng hoặc công cụ ngoài:
- micro thật (`LT_HARDWARE_TESTS`, 2 test);
- cửa sổ desktop (`LT_DESKTOP_E2E`);
- `LT_E2E` của bench;
- Edge;
- COMET.

Cửa sổ desktop và micro thật **được kiểm ở bước kiểm khói của P-010**, trên app đã cài.

## Lỗi của Orchestrator
Plan I-001 trỏ lượt engine thứ hai vào `packs_v5`. Đây là lần thứ hai mắc lỗi này (lần đầu ở E-027). **Bài học:** test e2e của engine cần một thư mục gói **gộp** v1 và v5. Mọi plan sau này dùng thư mục gộp.
