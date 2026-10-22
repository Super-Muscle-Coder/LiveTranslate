# Audit cuối — S-001b (phiên 002, 003, 004, scripts): quy tắc chia luồng CPU

Ngày: 22/10/2026 · Người kiểm: Orchestrator · Căn cứ: audit nhẹ ba phần (`audit_lite_s001b_part1..3.md`) và lần chạy lại tập con 22/10 (6:31-7:19, 48 phút, cắm sạc, Best performance, thư mục `s001b_rerun_out/`).

## 1. Phán quyết

**Đạt có điều kiện (cuối).** Kết quả chính của S-001b tái lập và dùng được làm cơ sở cho `Configs` của engine. Điều kiện: (a) trích số theo bảng errata ở mục 3, không trích thẳng báo cáo agent ở ba ô đã nêu; (b) ghi giới hạn "tải bão hòa" (mục 4) vào tài liệu kỹ thuật khi cập nhật; (c) quy tắc chia luồng ở mục 5 là **quy tắc an toàn đã kiểm**, kiểm lại bằng tải theo nhịp thời gian thực trong bài thử tích hợp của engine.

## 2. Chạy lại (3 lần mỗi ô, tự chạy, so với giá trị agent)

| Ô | Agent | Chạy lại | Lệch tối đa | Kết quả |
|---|---|---|---|---|
| ASR Zipformer-vi E4 2 luồng (RTF) | 0,0357 | 0,0353 / 0,0367 / 0,0362 | 2,7% | Đạt |
| ASR Zipformer-vi P4 2 luồng | 0,0149 | 0,0170 / 0,0156 / 0,0151 | 14,3% | Đạt |
| ASR Zipformer-vi P4 3 luồng | 0,0238 | 0,0338 / 0,0351 / 0,0288 | 47,3% | **Lệch, đã giải thích** (M1) |
| Dịch E4 2 luồng (s/câu) | 0,1618 | 0,1710 / 0,1690 / 0,1690 | 5,7% | Đạt |
| Dịch P4 2 luồng, `OMP_WAIT_POLICY=PASSIVE` | 0,1353 | 0,1415 / 0,1425 / 0,1389 | 5,3% | Đạt |
| Dịch P4 4 luồng | 0,0718 | 0,0791 / 0,0792 / 0,0779 | 10,3% | Đạt |
| Đồng thời P4 (1,3) | 0,0991 | 0,0957 / 0,0966 / 0,0969 | 3,5% | Đạt |
| Đồng thời E4 (1,3) | 0,1634 | 0,1681 / 0,1694 / 0,1684 | 3,7% | Đạt |
| Đồng thời P4 (2,1) | 0,3144 | 0,2317 / 0,2451 / 0,2450 | 26,3% | **Lệch, đã giải thích** (M2) |
| Đồng thời P4 (2,2) | suy biến, 7 câu | 103 / 59 / 55 câu; trung vị 0,54 / 0,92 / 1,07 s | không tái lập suy biến | **Lệch, đã giải thích** (M3) |

Phép thử ép tải nền: `noisy_baseline = True`, nền 85,9%, đã chờ 130 s, nên cơ chế phát hiện nền ồn hoạt động. Mô hình: 15 mô hình, 92 tệp, 0 lệch hash. `pip check` sạch. `git status`: chỉ tệp mới `s001b_*` và audit, không tệp S-001 nào đổi.

Xu hướng chung: dịch và nhận dạng riêng lẻ chạy lại chậm hơn agent 3-10% (cùng chiều ở mọi ô dịch); nằm trong sai số lặp ±10% đã biết.

## 3. Giải thích ba ô lệch và errata (trích số theo cột phải)

| # | Ô | Giải thích | Trích số như sau |
|---|---|---|---|
| M1 | ASR Zipformer-vi P4 3 luồng | Ô áp sát số CPU (3 luồng cấu hình = 21 luồng hệ điều hành trên 4 CPU) nên bất ổn. Ba lần đo độc lập cho 0,0238 (agent), 0,0288-0,0351 (chạy lại), 0,0391 (S-001) | "RTF 0,024-0,039 (bất ổn)"; kết luận giữ: 3 luồng chậm hơn 2 luồng (0,015-0,017) ít nhất 1,4 lần |
| M2 | Đồng thời P4 (2,1) | Ba lần chạy lại nhất quán nhau (spread 5%) và gần S-001 (0,2075), lần đo của agent cao hơn 26-30% | "0,21-0,31 s/câu (P4)"; E4 (2,1) 0,345 giữ nguyên (khớp S-001, 0,34-0,41). Kết luận giữ: (2,1) chậm hơn (1,3) 2,3-3,2 lần |
| M3 | Đồng thời P4 (2,2) | Ô lưỡng cực: một lần suy biến (7 câu, max 17,5 s), ba lần sau chạy được 55-103 câu, trung vị 0,54-1,07 s, max dưới 2,3 s. Không phải "luôn suy biến" | "(2,2) ở P4: 0,5-1,1 s/câu thường gặp, thỉnh thoảng suy biến (1/4 lần đo); gấp 5-10 lần (1,3)". Kết luận giữ: (2,2) kém hơn (1,3) rất nhiều. Ô E4 (2,2) (3 câu) và các ô (3,2), (4,2) chưa được chạy lại: coi là "rất chậm và bất ổn", không trích số |

Errata thêm (từ audit nhẹ): bỏ câu "Zipformer-vi tốt nhất ở 2 luồng ở mọi bộ nhân" thành "mọi bộ từ 4 CPU logic trở lên; bộ P2 (2 CPU) là 1 luồng"; trường `session` của dòng phiên 003, 004 ghi `S-001b-1` (hằng số), gán phiên theo `recorded_at`.

## 4. Giới hạn phương pháp phải nêu khi dùng kết quả

1. **Tải bão hòa:** bài đo đồng thời chạy nhận dạng giải mã liên tục (~90% thời gian luồng) và dịch liên tục. Sản phẩm thật nhẹ hơn nhiều. Do đó (2,x) kém là bằng chứng trường hợp xấu nhất, chưa phải bằng chứng cho tải theo nhịp.
2. **Bộ nhân giả lập** bằng affinity trên i5-12450HX (P-core/E-core lai); chưa có máy 4-6 nhân thật không lai.
3. **Nguyên nhân chưa chứng minh.** Đã đo: số luồng hệ điều hành của sherpa-onnx = 15 + 3(t-1); `cpu_over_wall` của nhận dạng 2 luồng ≈ số CPU logic; ONNX Runtime mặc định bật chờ bận (tài liệu), nhưng sherpa không cho đặt tùy chọn. Chưa tắt được để so sánh. CTranslate2: tắt chờ bận không giúp (chậm hơn 35-80%).
4. Mỗi ô một lượt trừ mười ô đã chạy lại 3 lần; ô quá tải bất ổn.

## 5. Quy tắc chia luồng cho `Configs` engine (đề xuất cuối, an toàn đã kiểm)

| # | Quy tắc | Trạng thái |
|---|---|---|
| R1 | Khi nhận dạng và dịch chạy cùng tiến trình: `asr_threads = 1` | **Đã kiểm lại** ((1,3) tái lập 3,5-3,7% ở hai bộ nhân) |
| R2 | `mt_threads = min(3, số CPU logic khả dụng − 1)` khi chạy cùng nhận dạng 1 luồng | Đã kiểm lại ở 4 CPU logic; chưa kiểm (1,4) hay máy 6-8 CPU |
| R3 | Dịch chạy một mình: tối đa 4 luồng, không quá số CPU logic | Dữ liệu agent + chạy lại dịch P4 4 luồng (lệch 10%) |
| R4 | Nhận dạng chạy một mình: 2 luồng nếu ≥ 4 CPU logic, 1 luồng nếu 2 CPU | Đã kiểm lại (E4, P4 2 luồng) |
| R5 | Không dùng `OMP_WAIT_POLICY`/`KMP_BLOCKTIME` để tăng tốc dịch | Đã kiểm lại (PASSIVE chậm hơn mặc định, 0,139 vs 0,089 P4) |
| R6 | "Tổng luồng ≤ số CPU logic" không đủ; phải tính theo số luồng nhận dạng. Quy tắc tạm của audit S-001 (tổng ≤ nhân vật lý − 1) **thay bằng R1-R4** | Dữ liệu: (1,3) tốt, (2,2) kém cùng tổng 4 |

Trong sản phẩm, R1 và R2 là mặc định an toàn; engine được phép thử nới (ví dụ nhận dạng 2 luồng) chỉ khi có phép đo theo nhịp thời gian thực trong bài thử tích hợp và ghi vào `Configs` kèm số đo.

## 6. Việc kế tiếp

- Cập nhật CLAUDE.md §7 (xong cùng đợt này), roadmap: S-001b đóng. **Cổng chặng 0 còn thiếu:** mô hình mặc định từng mức máy (O-3, cần quyết định chọn từ số đo S-001 + S-001b, sửa Bảng 4.2 doc 02), giấy phép Zipformer-vi và envit5.
- Cập nhật doc 02 (Bảng chia luồng) theo mục 5 trong phiên O-3.
- Chủ dự án commit `CAC:` một lần cho toàn bộ S-001b (mã, kết quả), và `OAC:` cho phán quyết này.
