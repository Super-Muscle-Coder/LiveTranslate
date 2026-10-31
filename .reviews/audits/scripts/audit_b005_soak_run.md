# Audit lượt chạy B-005 — chạy liên tục 3 giờ (máy phát triển, giả lập 4 nhân)

Orchestrator · 31/10/2026 · Công cụ: S-007 (`audit_scripts_session010.md`) · Phiên bản mã lúc chạy: `ac4f12d`

**Kết luận: Đạt** các tiêu chí R1-R4 của Bảng 6.1 số 11 trên máy phát triển, giả lập 4 nhân, một chiều vi→en, bộ nhớ ở chế độ `cli` không giao diện. **Máy mức tối thiểu thật: chưa kiểm.** Một điều kiện nhỏ: mã thoát của lệnh `bench run` chủ dự án chưa lấy được (cmd đã chạy lệnh khác); các bằng chứng còn lại cho thấy mã thoát là 0 (mục 3).

## 1. Cách audit

- **Dữ liệu thô** trên `E:\LiveTranslateData\soak\runs\b005-r0-20261031t074011\`: `log_events.jsonl` (11,7 MB), `resource_samples.jsonl` (11 091 mẫu, mỗi giây), `run_manifest.json`. Lượt chạy bắt đầu 14:40, nhật ký ghi lần cuối 17:48:49 (3 giờ 8 phút), lệnh trả về dấu nhắc tự nhiên.
- **Chạy `analyze_soak.py`** (đã audit) trên dữ liệu thô ở sandbox.
- **Tính lại độc lập** (mã viết riêng, không import công cụ): ranh giới lần lặp từ `clip_offsets` (150 đoạn mỗi lần lặp, 9 lần), mốc 0 dòng âm thanh là trung vị `wall_ms − value_ms − stream_ms`, p95 thứ hạng gần nhất, median.

## 2. Kết quả

| Đại lượng | Mốc đầu (lần lặp 1, bỏ 120 s đầu) | Mốc cuối (lần lặp 9) | Tỷ lệ | Ngưỡng | Kết quả |
|---|---|---|---|---|---|
| p95 chốt câu | 625 ms (n=154) | 656 ms (n=175) | 1,05 | ≤ 1,20 | đạt |
| p95 bản dịch (từ dứt câu) | 750 ms | 766 ms | 1,02 | ≤ 1,20 | đạt |
| median RSS | 670,4 MB | 697,7 MB | 1,041 | ≤ 1,10 | đạt |
| `chunks_dropped` | | 0 | | = 0 | đạt |
| Lỗi dừng | | `source_ended`, 0 sự kiện lỗi | | | đạt |

- Tính lại độc lập **trùng** công cụ: p95 chốt câu 625 → 656 (tỷ lệ 1,05); median RSS 670,4 → 697,7 (tỷ lệ 1,041); 1564 `final_emitted` = tổng số câu chốt theo từng lần lặp (172+171+173+174+174+174+175+176+175); 1564 `translate_done`.
- Số câu chốt mỗi lần lặp ổn định (171-176), không có lần lặp lệch quá 10%; R2 giữ nguyên khi lấy lần lặp 2 làm mốc đầu (độ nhạy).
- **Bộ nhớ có xu hướng bão hòa, không rò rỉ:** median RSS theo lần lặp 670 → 688 → 689 → 691 → 694 → 696 → 697 → 697 → 698 MB; lần lặp 9 dao động 697,3-697,7 MB. Độ dốc 10,4 MB/giờ sau khởi động (tính trên cả phiên, bị kéo bởi đoạn đầu). Đỉnh toàn phiên 697,7 MB (RSS tổng cả cây tiến trình). 
- CPU p95 14,2% (giả lập 4 nhân; ngưỡng 60%); không khoảng trống lấy mẫu > 5 s.
- Độ trễ rất phẳng: median chốt câu 531 ms ở mọi lần lặp; dịch một câu median 109 ms.

## 3. Về mã thoát (R1)

Mã thoát của `bench run` chưa được ghi (lệnh `echo %ERRORLEVEL%` chưa chạy trước khi cmd dùng cho lệnh khác). Bằng chứng gián tiếp: `run_manifest.json` có đủ, `session.ended_reason = source_ended`, `error_code = null`, 0 sự kiện lỗi, `chunks_dropped = 0`, âm thanh phát đủ 11 309 340 ms, `run.stdout.json` là danh sách bản kê lượt chạy hợp lệ. Với bench, ngoại lệ ở bước chạy làm không sinh ra những tệp này. Mình coi R1 đạt, kèm lưu ý này; nếu chủ dự án còn cửa sổ cmd gốc chưa dùng lệnh khác thì `echo %ERRORLEVEL%` vẫn đúng.

## 4. Giới hạn của kết luận

1. **Bộ nhớ ~700 MB không phải kịch bản xấu nhất** (F1 của `audit_scripts_session010.md`): phiên `cli` một chiều không giao diện. Ngưỡng 2 GB dựa vào số đo tay 1894 MB (web, sau đo máy, hai chiều); 3 giờ web hai chiều chưa đo.
2. Nội dung lặp lại 9 lần; bộ nhớ đệm có thể ưu ái.
3. Giả lập 4 nhân bằng cpu_affinity trên máy phát triển (i5-12450HX, 32 GB); máy mức tối thiểu thật: chưa kiểm. Chủ dự án chấp nhận rủi ro này (31/10).
4. Chỉ vi→en; micro là tệp; không có giao diện; không đo độ trễ tới lúc vẽ.
5. Phần còn lại của B-005 trong roadmap chưa làm: bài thử nhiễu (chỉ có đoạn im lặng, 27 đoạn trong lượt này) và bài thử hai thanh RAM (cần máy ít RAM).

## 5. Việc kế tiếp

Cập nhật CLAUDE.md và roadmap; Cổng chặng 3 mục "chạy liên tục 3 giờ": đạt trên máy phát triển, chưa kiểm trên máy mức tối thiểu thật. Nếu muốn nâng độ tin cậy: lượt 3 giờ ở chế độ web hai chiều có đo RSS (Task Manager mỗi 30 phút) — tùy chủ dự án.
