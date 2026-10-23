# Công cụ thu dữ liệu thử (S-003, S-004)

Dành cho chủ dự án, phục vụ kế hoạch D-1 (`.plans/owner/d001_data_collection.md`, mục 5-6). Công cụ giúp thu từng câu, nghe lại, ghi câu thực sự đã nói, thu im lặng/nhiễu, rồi dựng `dataset_manifest.json` đúng hợp đồng.

**Quy tắc cần nhớ**

- Chạy trong **Windows Terminal** (không dùng cửa sổ cmd cũ). **Không bôi đen chữ trong cửa sổ khi đang thu**: chế độ QuickEdit của console cũ làm chương trình treo. Công cụ cố tự tắt QuickEdit khi chạy (chưa kiểm trên console cũ), nhưng đừng dựa vào đó.
- Âm thanh và phiếu đồng ý nằm **ngoài kho mã**, ví dụ `E:\LiveTranslateData`. Công cụ từ chối ghi vào `E:\LiveTranslate`.
- Công cụ không mở micro cho người chưa có trong sổ phiếu đồng ý hoặc đã rút lui.
- Không gửi gì ra mạng. Không có nhận dạng tự động: chữ tham chiếu là câu kịch bản hoặc câu bạn gõ lại.
- Sau khi bấm Enter bắt đầu thu, chờ nửa giây rồi hãy nói (luồng micro mở mất vài trăm ms). Sau khi nói xong, bấm Enter; công cụ giữ thêm 0,3 giây.

Các lệnh dưới đây chạy từ `E:\LiveTranslate` (cmd). Đặt tên tắt cho gọn:

```
set DT=scripts\dataset_tools\.venv\Scripts\python scripts\dataset_tools\dt.py
set DATA=E:\LiveTranslateData
```

## 1. Cài môi trường (một lần)

```
py -3.11 -m venv scripts\dataset_tools\.venv
scripts\dataset_tools\.venv\Scripts\python -m pip install -r scripts\dataset_tools\requirements.txt
```

Nếu pip báo lỗi chứng chỉ SSL (`CERTIFICATE_VERIFY_FAILED`) thì cài bằng pip của Python hệ thống nhưng đích là venv (pip mới dùng kho chứng chỉ của Windows):

```
py -3.11 -m pip --python scripts\dataset_tools\.venv\Scripts\python.exe install -r scripts\dataset_tools\requirements.txt
```

Kiểm tra bộ test:

```
scripts\dataset_tools\.venv\Scripts\python -m pytest scripts\dataset_tools\tests -q
```

## 2. Chuẩn bị phiếu đồng ý và kịch bản

1. Tạo `E:\LiveTranslateData\consent\consent_register.csv` (mỗi người một dòng, người ký phiếu xong mới thêm):

   ```
   speaker_id,consent_ref,signed_date,calibration_ok,withdrawn
   spk01,consent-01,2026-10-25,yes,no
   ```

   `calibration_ok=yes` chỉ khi người đó đánh dấu ô 5 của phiếu. Mã người nói: `a-z`, `0-9`, `.`, `_`, `-`.
2. Kiểm kịch bản (do Orchestrator soạn ở O-5; thử với ví dụ `scripts\dataset_tools\examples\script_example.jsonl`):

   ```
   %DT% check-script --script E:\LiveTranslateData\script.jsonl
   ```

   Kết quả `"ok": true`. Nếu `false`, mỗi `issue` ghi số dòng và lỗi.
3. Chia câu cho 5 người (cùng `--seed` cho cùng kết quả; chốt seed rồi ghi lại):

   ```
   %DT% assign --script E:\LiveTranslateData\script.jsonl --speakers spk01,spk02,spk03,spk04,spk05 --seed 20261025 --out E:\LiveTranslateData\assignment.csv
   ```

## 3. Kiểm micro

```
%DT% devices
%DT% level-check --seconds 5
```

- Máy phát triển có `Microphone Array (Realtek)`. Không chỉ định `--device` thì dùng micro mặc định của Windows. Muốn chọn khác, thêm `--device <chỉ số>` (cột đầu của `devices`) vào mọi lệnh thu. Nên chọn dòng **MME** hoặc **WASAPI** của micro laptop.
- Tần số thu là tần số mặc định của thiết bị (thường 44100 hoặc 48000 Hz), không đổi, không lọc. Engine tự chuyển 16 kHz khi chạy.
- Nói bình thường trong 5 giây. Đỉnh nên nằm khoảng -20 đến -6 dBFS. "QUÁ NHỎ" (dưới -30): ngồi gần hơn hoặc tăng âm lượng thu. "VỠ TIẾNG": giảm âm lượng thu.
- Đỉnh quanh -90 dBFS khi đang nói nghĩa là micro không ra tiếng: kiểm công tắc tắt micro của laptop và quyền micro (xem mục 9).

## 4. Thu một người

```
%DT% record --data-root %DATA% --dataset-id scripted01 --speaker spk01 --script %DATA%\script.jsonl --assignment %DATA%\assignment.csv
```

Công cụ thu thử 5 giây, hỏi tiếp tục, rồi lần lượt từng câu được giao:

| Phím | Việc |
|---|---|
| `Enter` (ở dòng "bắt đầu thu") | bắt đầu thu; người nói đọc; `Enter` lần nữa để dừng |
| `k` | chấp nhận, ghi tệp |
| `n` | nghe lại |
| `r` | thu lại (vấp, đọc sai) |
| `e` | gõ **câu thực sự đã nói** nếu người nói đọc khác kịch bản nhưng vẫn tự nhiên; sau đó bấm `k` |
| `s` | bỏ qua câu này |
| `q` | thoát |

- Thuật ngữ được in đậm (`**...**` nếu terminal không hỗ trợ đậm).
- **Dừng giữa chừng được**: chạy lại đúng lệnh trên, công cụ bỏ qua các câu đã chấp nhận. Nghỉ 1-2 phút sau mỗi 15 câu.
- Mỗi câu ghi `audio\<người nói>\<mã câu>-<người nói>.wav` và tệp `.json` kèm cùng tên (thể loại, chữ thực nói, mức âm, số lần thu lại...).
- Nếu bạn sửa chữ (`e`) mà câu có bản dịch tham chiếu, tệp `.json` có `"translation_needs_review": true`. Mở tệp, sửa `reference_translation` cho khớp câu thực nói, rồi đổi cờ thành `false`. Chưa xử lý thì bước dựng manifest dừng (mục 6).

Lặp lại cho từng người nói (`--speaker spk02`, ...).

## 5. Thu im lặng và nhiễu

Mỗi đoạn một lệnh, 1 phút, tại nơi dùng thật, không ai nói gần micro. Nhãn đặt theo ý, ví dụ:

```
%DT% record-noise --data-root %DATA% --dataset-id noise01 --label phong-yen-tinh --seconds 60
%DT% record-noise --data-root %DATA% --dataset-id noise01 --label dieu-hoa --seconds 60
%DT% record-noise --data-root %DATA% --dataset-id noise01 --label go-phim --seconds 60
%DT% record-noise --data-root %DATA% --dataset-id noise01 --label nhac-nen-nho --seconds 60
%DT% record-noise --data-root %DATA% --dataset-id noise01 --label tieng-noi-xa --seconds 60
```

Đếm ngược 3 giây rồi thu. Thu lại cùng nhãn: thêm `--overwrite`. Mặc định gắn ngôn ngữ `vi` (đổi bằng `--language en`).

## 6. Dựng manifest

Bốc thăm 2 người cho phần kiểm tra **sau khi đã thu xong** (không chọn theo giọng), ví dụ `spk02,spk05`.

```
%DT% build-manifest --data-root %DATA% --dataset-id scripted01 --kind scripted_speech --test-speakers spk02,spk05
%DT% build-manifest --data-root %DATA% --dataset-id noise01 --kind silence_noise
%DT% build-manifest --data-root %DATA% --dataset-id terminology01 --kind terminology --source-dataset scripted01 --test-speakers spk02,spk05
%DT% build-manifest --data-root %DATA% --dataset-id calib01 --kind calibration --clip-ids vi-017-spk01,en-042-spk03
```

- `terminology` và `calibration` tạo **bộ mới** (chép WAV và tệp kèm sang `datasets\<dataset-id>`), nên `--dataset-id` phải khác bộ nguồn. Bộ hiệu chuẩn chỉ nhận người có `calibration_ok=yes`; bộ nguồn tự tìm theo mã đoạn (hoặc thêm `--source-dataset`).
- Kết quả là một dòng JSON `{dataset_id, kind, clips, speakers, by_split, total_minutes, warnings}`. Có lỗi thì in `"ok": false` kèm danh sách `errors` và **không ghi** manifest. Các lỗi gặp: thiếu hoặc hỏng WAV, người nói rút lui hoặc không có trong sổ, `translation_needs_review` chưa xử lý (`--allow-pending-review` để vẫn dựng, kèm cảnh báo).
- Manifest nằm ở `datasets\<dataset-id>\dataset_manifest.json`. Số người (`speakers`) không tính đoạn nhiễu (`speaker_id: none`).

Sau đó: nghe lại ngẫu nhiên 20 câu đối chiếu chữ tham chiếu (sai từ 2 câu thì nghe lại cả bộ), rồi báo Orchestrator số câu, số người, đường dẫn.

## 7. Sao lưu

Chép cả `E:\LiveTranslateData\` sang ổ khác hoặc USB (không lên đám mây):

```
robocopy E:\LiveTranslateData F:\LiveTranslateData_backup /E
```

Kiểm không có âm thanh hay phiếu nào lọt vào kho: `git status --short` trong `E:\LiveTranslate` không được thấy tệp `.wav`.

## 8. Thu một mình nhiều sắc thái (S-004)

Dành cho D-1a: một người nói (`spk01`) thu toàn bộ, cố ý đọc nhiều kiểu. Phần chọn lựa/kiểm tra chia **theo câu** bằng một tệp `split.csv` dùng cho mọi bộ; mỗi điều kiện đọc là một bộ (`dataset_id`) riêng. Điều kiện chỉ ghi ở tệp kèm `.json` và tên bộ, không vào manifest. Thêm `--device <chỉ số>` vào các lệnh thu nếu cần. Đặt `set S=.plans\owner\d001_script.jsonl`.

Thứ tự lệnh (cmd, từ `E:\LiveTranslate`):

```
%DT% check-script --script %S%
%DT% split-sentences --script %S% --seed 20261022 --out %DATA%\split.csv
%DT% pick-stress --script %S% --split-file %DATA%\split.csv --speaker spk01 --per-language 20 --seed 20261022 --out %DATA%\stress.csv
%DT% assign --script %S% --speakers spk01 --seed 20261022 --out %DATA%\all.csv
%DT% level-check --seconds 5
%DT% record --data-root %DATA% --dataset-id ds-clean --speaker spk01 --script %S% --assignment %DATA%\all.csv
%DT% record --data-root %DATA% --dataset-id ds-quiet --speaker spk01 --script %S% --assignment %DATA%\stress.csv --condition quiet
%DT% record-noise --data-root %DATA% --dataset-id ds-silence --label phong-yen-tinh --seconds 60
%DT% build-manifest --data-root %DATA% --dataset-id ds-clean --kind scripted_speech --split-file %DATA%\split.csv
%DT% build-manifest --data-root %DATA% --dataset-id ds-terms --kind terminology --source-dataset ds-clean --split-file %DATA%\split.csv
%DT% build-manifest --data-root %DATA% --dataset-id ds-silence --kind silence_noise
%DT% build-manifest --data-root %DATA% --dataset-id ds-calibration --kind calibration --clip-ids vi-017-spk01,en-042-spk01
```

(`ds-clean` dùng `assign` với một người nên nhận cả 200 câu.) Lặp `record` + `build-manifest --split-file` cho từng bộ thử khó: `ds-quiet` (`--condition quiet`), `ds-loud` (`loud`), `ds-fast` (`fast`), `ds-slow` (`slow`), `ds-disfluent` (`disfluent`), `ds-mispron` (`mispron`), cùng `stress.csv`. Nhãn điều kiện hiện ở dòng đầu mỗi câu (ví dụ `[quiet]`) và ghi vào `.json`. Sau khi thu xong hãy sao lưu (mục 7).

Quy tắc **chữ chuẩn** của bộ thử khó:

- Mặc định chữ chuẩn (`spoken_text`) là câu kịch bản: chỉ nhấn Enter, không gõ lại.
- Chỉ dùng `e` để gõ lại khi bạn **thực sự đổi, bỏ hoặc thêm từ**.
- Ngọng, sai âm tiết, cà lăm: giữ câu kịch bản.
- Ngọng và cà lăm do cố ý nên là **mô phỏng**; mọi báo cáo phải gọi là "mô phỏng".
- Câu có bản dịch mà bạn đã sửa chữ: sửa `reference_translation` trong `.json` rồi đặt `translation_needs_review` về `false`. Muốn vẫn dựng manifest khi chưa kịp sửa, thêm `--allow-pending-review` (có cảnh báo).

`split.csv` chốt một lần: thu trước rồi mới chia thì phải gán lại `split`. `--split-file` loại trừ với `--test-speakers` (lệnh cũ vẫn dùng được cho bộ nhiều người). Thiếu câu trong `split.csv` hoặc giá trị khác `selection`/`test` là lỗi.

## 9. Xử lý lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `Không mở được micro ... Kiểm tra quyền micro` | Cài đặt Windows > Quyền riêng tư và bảo mật > Micro: bật "Cho phép ứng dụng máy tính để bàn truy cập micro". Đóng ứng dụng đang giữ micro (Zoom, Teams). |
| `Người nói 'spkXX' chưa có trong sổ phiếu đồng ý` | Thêm dòng của người đó vào `consent_register.csv` (sau khi có phiếu ký). Công cụ không thu khi chưa có. |
| `đã rút lui` | Đổi `withdrawn` về `yes`, xóa thư mục `audio\<người nói>` của họ, dựng lại manifest. |
| `--data-root ... nằm trong kho mã` | Chọn thư mục ngoài `E:\LiveTranslate`. |
| Thu nhầm người (đang để `--speaker spk02` mà người spk03 đọc) | Thoát (`q`). Xóa các cặp `.wav` + `.json` của câu vừa thu nhầm trong `audio\spk02`, chạy lại đúng người. Công cụ bỏ qua câu đã có tệp `.json` `status: ok`; xóa tệp đó là thu lại được. |
| Thu lại một câu đã chấp nhận | Xóa `.json` (và `.wav`) của câu đó rồi chạy lại lệnh `record`. |
| Chữ tiếng Việt hiện lỗi font | Dùng Windows Terminal, font Cascadia Mono hoặc Consolas. |
| "tràn bộ đệm thu" | Đóng ứng dụng nặng, thu lại câu đó (`r`). |
| Máy vừa ngắt điện / đóng cửa sổ giữa chừng | Không để WAV dở: tệp ghi `.part` rồi đổi tên. Có thể còn tệp `.part` mồ côi, xóa được. Chạy lại lệnh để tiếp tục. |

## Phụ lục: cấu hình

`config.toml` chứa ngưỡng "quá nhỏ" (-30 dBFS), "vỡ tiếng" (0,1% mẫu chạm trần), thời gian thu thử (5 giây), thời gian giữ đuôi (0,3 giây), đếm ngược khi thu nhiễu (3 giây).
