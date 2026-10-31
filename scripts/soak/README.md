# scripts/soak — chạy liên tục 3 giờ (B-005)

Công cụ cho phép kiểm số 11 (tài liệu 03 Bảng 6.1): phát bản ghi 3 giờ liên tục; đạt khi không lỗi dừng, độ trễ cuối không tăng quá 20% so với đầu, bộ nhớ không tăng quá 10%, không mất âm thanh. Chỉ thư viện chuẩn, chạy bằng `py -3.11`.

- `build_soak_dataset.py` dựng bộ dữ liệu dài bằng cách chép lặp mọi đoạn `selection` tiếng Việt (cộng 3 đoạn im lặng cuối mỗi khối). Âm thanh chép nguyên.
- `analyze_soak.py` đọc thư mục lần chạy của `bench run` và so lần lặp 1 (bỏ 120 s đầu) với lần lặp cuối theo quy tắc R1-R4 trong `configs.toml`. Quy tắc đã chốt trước, không đổi sau khi thấy số.

Bộ dữ liệu đã dựng sẵn ở `E:\LiveTranslateData\soak\` (N = 9 lần lặp, 1350 đoạn, 2,39 giờ âm thanh, **3,14 giờ tường dự kiến**, 728 MB). Dựng lại nếu cần:

```
py -3.11 scripts\soak\build_soak_dataset.py --datasets E:\LiveTranslateData\datasets --out E:\LiveTranslateData\soak --target-hours 3
```

## Điều kiện máy

- Cắm sạc, đặt chế độ không ngủ và không tắt màn hình tự động trong ~3,5 giờ (Cài đặt Windows → Nguồn).
- Không chạy việc nặng (dựng bản, chạy test, tải lớn, phiên Claude Code khác). Dùng nhẹ (đọc, gõ) được. Đừng đóng cửa sổ cmd chạy lệnh dưới đây; che hay thu nhỏ nó thì được (E-009e đã tắt điều tiết thực thi của engine, nhưng chưa kiểm cho lượt dài).
- Đóng trình duyệt, chương trình dùng micro, dịch vụ đồng bộ nếu thấy chúng ăn CPU.
- Còn trống ≥ 3 GB ổ `E:` (nhật ký và dữ liệu engine).

## Chạy lượt 3 giờ

Mở **cmd** (không dùng PowerShell, để `%ERRORLEVEL%` đúng):

```
cd /d E:\LiveTranslate
bench\.venv\Scripts\python bench\main.py run --input E:\LiveTranslateData\soak\order_b005.json > E:\LiveTranslateData\soak\run.stdout.json 2> E:\LiveTranslateData\soak\run.stderr.txt
echo %ERRORLEVEL% > E:\LiveTranslateData\soak\run.exitcode.txt
type E:\LiveTranslateData\soak\run.exitcode.txt
```

Lệnh chạy ~3,2 giờ, không in gì ra màn hình khi chạy. Kết quả ở `E:\LiveTranslateData\soak\runs\b005-r0-<giờ>\`. Nếu cần chạy lại, xóa `E:\LiveTranslateData\soak\runs` và `engine_data` trước (hoặc đổi tên).

## Theo dõi (không bắt buộc)

Mở cmd khác, tùy ý:

```
dir E:\LiveTranslateData\soak\runs
type E:\LiveTranslateData\soak\run.stderr.txt
```

Thư mục lần chạy chỉ có `log_events.jsonl` và `resource_samples.jsonl` sau khi phiên kết thúc; trong lúc chạy, nhật ký sống ở `E:\LiveTranslateData\soak\engine_data\b005-r0-*\logs\`. Dòng đầu của `run.stderr.txt` là `giả lập 4 nhân (cpu_affinity [0, 1, 2, 3])`. Không có công cụ nào cần mở trong lúc chạy.

## Phân tích sau khi xong

```
cd /d E:\LiveTranslate
for /d %d in (E:\LiveTranslateData\soak\runs\b005-r0-*) do py -3.11 scripts\soak\analyze_soak.py --run-dir %d --layout E:\LiveTranslateData\soak\soak_layout.json --bench-exit-code 0 --json E:\LiveTranslateData\soak\analysis.json
```

(Thay `--bench-exit-code 0` bằng số trong `run.exitcode.txt` nếu khác 0; thiếu cờ này thì R1 là "không đủ dữ liệu".) Nếu cmd báo lỗi cú pháp `%d`, dùng trong tệp .bat thì viết `%%d`, hoặc gõ thẳng tên thư mục: `--run-dir E:\LiveTranslateData\soak\runs\<tên thư mục>`.

**Dán cho Orchestrator:** toàn bộ phần in ra màn hình của `analyze_soak.py`, nội dung `run.exitcode.txt`, và 5 dòng đầu của `run.stderr.txt`. Không dán nhật ký thô. Công cụ không in chữ nhận dạng hay bản dịch.

## Giới hạn (ghi rõ khi báo kết quả)

- **Nội dung lặp lại:** cùng 150 đoạn chép 9 lần; không đại diện cho lời nói đa dạng, và bộ nhớ đệm của mô hình có thể được lợi từ lặp.
- **Giả lập 4 nhân** bằng cpu_affinity trên máy phát triển (có thể mạnh hơn máy mức tối thiểu); **máy mức tối thiểu thật: chưa kiểm.**
- **Chỉ chiều vi→en**, chỉ giọng một người nói, micro là tệp (không qua thiết bị thu thật).
- **Không có giao diện:** không đo độ trễ tới lúc vẽ, không đo bộ nhớ của trình duyệt. Bộ nhớ là tổng cả cây tiến trình engine (`resource_samples`).
- Mốc đầu bỏ 120 s âm thanh đầu (khởi động); mốc cuối là lần lặp đủ cuối cùng. Nếu phiên dừng sớm, `analyze_soak.py` ghi lần lặp đủ cuối và R2/R3 so với lần lặp đó (cần ít nhất 2 lần lặp).
- Đoạn im lặng (3 đoạn × 60 s mỗi lần lặp) đo khả năng không sinh câu ma; số câu chốt mỗi lần lặp lệch quá 10% so với lần lặp 1 được báo kèm, không phải tiêu chí.
