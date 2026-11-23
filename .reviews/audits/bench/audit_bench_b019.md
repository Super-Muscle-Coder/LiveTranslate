# Audit B-019 (đo cổng A2 trên engine thật, bộ dev, cờ bật), 23/11/2026

**Kết luận: PASS, đủ điều kiện mở S-025.** Phiên này không kết luận đạt/trượt cổng, đúng như plan.

## Đã đối chiếu
- **Cách bật cờ:** đặt biến `LT_SENTENCE_ASSEMBLY=1` và thêm gói `punct` vào `pack_archives` của order. Không đổi hợp đồng, không sửa `engine/`.
- **Clip thử:** có `pack_loaded` của `punct-horizon-small@1.0.0`, có 14 `sentence_committed`.
- **Kiểm nhanh cờ tắt:** 42/42 đoạn trùng chữ y hệt B-015v3, lệch 0. Đây là bằng chứng thứ hai, sau test golden của E-027, cho thấy đường cờ tắt không đổi. Nhờ đó dùng lại số nền B-015v3 được.
- **4 lượt cờ bật:** cả 4 lượt `source_ended`, không mã lỗi, `chunks_dropped` 0, stderr trống.
- **`punct_applied` p95:** 31–47 ms, dưới ngưỡng G9 (200 ms) dù tải nền cao.
- **Test:** contract + build_pack 247 ×3; toàn bộ bench 906 + 11 skipped ×3, đúng mốc.
- **Ghim 2.7.0:** đã đổi ở 3 test và dòng đầu `shared_values.toml`.

## Số đo, chỉ để tham khảo (F1 mức thời gian; cổng do S-025 tính)

| Bộ | F1 tắt → bật | Cắt vụn tắt → bật | Câu > 30 từ tắt → bật |
|---|---|---|---|
| vi | 0,245 → 0,421 | 0,292 → 0,163 | 0,028 → **0,117** |
| en | 0,435 → 0,611 | 0,045 → **0,054** | 0,019 → 0,018 |
| ru | 0,357 → 0,591 | 0,045 → 0,040 | 0 → 0,005 |
| en-l2vi | 0,501 → 0,707 | 0,096 → 0,079 | 0 → 0 |

## Cần để ý khi đọc S-025
1. **G6 của en có thể trượt.** Tỉ lệ cắt vụn tăng từ 0,045 lên 0,054, trong khi ngưỡng là "không cao hơn". Đây mới là số mức thời gian; S-025 tính lại. Ngưỡng đã khóa, không nới.
2. **Câu vi dài ra rõ:** câu trên 30 từ tăng từ 2,8 % lên 11,7 %, p99 lên 44 từ. Không có cổng nào chặn chỉ số này, nhưng nó ảnh hưởng tới việc đọc phụ đề. Ghi lại để chủ dự án cân nhắc khi quyết định; N = 60 là nguyên nhân hợp lý.
3. **Độ trễ chốt `finalize_ms` p95 tăng lên 4,4–6,5 s.** Đây chưa phải số của G4/G5 (S-025 tách theo nhóm lặng). Số đo dưới tải nền 15–28 %, nên **bất lợi hơn máy yên**: nếu đạt ở đây thì đạt; nếu trượt sát ngưỡng thì phải đo lại trên máy yên trước khi kết luận.
4. **G10 chưa có số nền RAM.** Lượt cờ bật đạt đỉnh commit 1,9–3,5 GB cho một làn, nhưng B-015v3 không ghi RAM, nên chưa tính được phần tăng thêm. Việc này gộp vào phiên đo G10 ba làn, cùng D-7.

## Vi phạm quy tắc, ghi nhận
- **Ghi đè log:** ghi đè `b019_tests_{1,2,3}.txt` của chính phiên. Agent tự khai và giải thích, kết quả sạch nằm ở `b019_tests_clean_*`. Không mất số đo nào trước phiên, nhưng vẫn là vi phạm.
- **Không thử lại `Get-Counter`:** plan yêu cầu thử lại một lần, script không làm; 3 lần đo sau khi đợi bị "không đọc được".
- **Báo tiến độ mỗi 30 phút:** agent giữ lịch báo theo yêu cầu của chủ dự án trong phiên, chỉ đọc đuôi log nên không ảnh hưởng số đo. Chấp nhận.

## Chưa kiểm (chuyển tiếp)
- G1–G8 mức chữ: S-025.
- G10 ba làn và RAM cờ tắt: chưa có phiên.
- D-7 (lõi E).
- Mỗi bộ chỉ chạy 1 lượt.
