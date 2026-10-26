# Hướng dẫn thu D-1a tiếp theo (bộ thử khó)

Ghi 25/10/2026. Người nói `spk01`, micro laptop Realtek, âm lượng thu 85%, ngồi cách 30 cm. Mọi lệnh chạy trong **cmd** (Developer Command Prompt của Visual Studio cũng được), không dùng PowerShell.

Đã có: `ds-clean` (200 câu), `ds-terms`, `ds-calibration`. Đang thu: `ds-quiet` (đã thu 2 câu đầu ngày 25/10).

## 0. Mỗi lần mở cmd mới, làm lại 4 lệnh này

```
cd /d E:\LiveTranslate
```
```
set DT=scripts\dataset_tools\.venv\Scripts\python.exe scripts\dataset_tools\dt.py
```
```
set DATA=E:\LiveTranslateData
```
```
set S=.plans\owner\d001_script.jsonl
```
Kiểm tra (không được còn chữ `%DT%`, `%DATA%`, `%S%` nguyên văn):
```
echo %DT% & echo %DATA% & echo %S%
```

## 1. Kiểm thiết bị và mức âm

Số thiết bị có thể đổi nếu cắm hay rút tai nghe. Xem lại, tìm dòng `Microphone Array (Realtek(R) Au...` 44100 Hz qua MME (hôm 25/10 là số `1`):
```
%DT% devices
```
Nếu số đổi, thay `1` ở các lệnh dưới bằng số mới.

Nói đúng kiểu của bộ sắp thu, rồi xem đỉnh phải >= -30 dBFS:
```
%DT% level-check --device 1
```
- `ds-quiet`: nói nhỏ nhưng có giọng, đỉnh khoảng -28 đến -24 dBFS.
- `ds-slow`, `ds-fast`: mức giống `ds-clean` (-15 đến -9).
- `ds-loud`: to nhưng không vỡ, đỉnh dưới 0 dBFS và `clip_fraction` bằng 0.

Không đổi âm lượng thu 85% và khoảng cách 30 cm giữa các bộ.

## 2. Tệp danh sách 40 câu (dùng chung cho cả 6 bộ)

`E:\LiveTranslateData\stress.csv`. Đã có, **không chạy lại `pick-stress`**.

## 3. Thu tiếp `ds-quiet` (đã có 2 câu)

Đếm số câu đã lưu:
```
dir E:\LiveTranslateData\datasets\ds-quiet\audio\spk01 | find /c ".wav"
```
Xem công cụ có cho thu tiếp hay thu đè không, tìm các tham số kiểu `--resume`, `--overwrite`, `--skip-existing`:
```
%DT% record --help
```
Rồi chạy lại cùng lệnh thu:
```
%DT% record --data-root %DATA% --dataset-id ds-quiet --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition quiet --device 1
```
- Nếu nó bỏ qua 2 câu đã có và hỏi tiếp từ câu thứ 3: tốt.
- Nếu nó báo tệp đã tồn tại hay đòi thu đè: **dừng lại, đừng thêm `--overwrite`**, dán thông báo cho Orchestrator.
- Các tệp đã thu nằm trên đĩa nên không mất, dù đóng Visual Studio.

Xong, số tệp phải là 40:
```
dir E:\LiveTranslateData\datasets\ds-quiet\audio\spk01 | find /c ".wav"
```

## 4. Các bộ còn lại (cùng lệnh, đổi dataset-id và condition)

`ds-slow`:
```
%DT% record --data-root %DATA% --dataset-id ds-slow --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition slow --device 1
```
`ds-fast`:
```
%DT% record --data-root %DATA% --dataset-id ds-fast --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition fast --device 1
```
`ds-loud`:
```
%DT% record --data-root %DATA% --dataset-id ds-loud --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition loud --device 1
```
`ds-disfluent`:
```
%DT% record --data-root %DATA% --dataset-id ds-disfluent --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition disfluent --device 1
```
`ds-mispron`:
```
%DT% record --data-root %DATA% --dataset-id ds-mispron --speaker spk01 --script %S% --assignment E:\LiveTranslateData\stress.csv --condition mispron --device 1
```

Cách nói từng bộ:

| Bộ | Cách nói |
|---|---|
| quiet | Nhỏ, đều, vẫn có giọng. Giữ cùng mức cả 40 câu |
| slow | Chậm khoảng một nửa, kéo dài âm, ngắt theo cụm. Không nhỏ đi, không ngắt từng chữ |
| fast | Nhanh, liền hơi, vẫn phát âm được |
| loud | To, không hét vỡ tiếng. Nên thu ban ngày |
| disfluent | Vấp, cà lăm, ngập ngừng. Chữ chuẩn là câu kịch bản (Enter), trừ khi đổi/bỏ/thêm từ thì gõ đúng điều đã nói |
| mispron | Ngọng, sai âm tiết. Chữ chuẩn là câu kịch bản (Enter) |

Vấp ngoài ý muốn ở các bộ quiet, slow, fast, loud thì thu lại câu đó. Nghỉ 1-2 phút sau mỗi 15 câu.

## 5. Im lặng, nhiễu và hai đoạn hiệu chuẩn engine

Làm vào buổi ban ngày (cần tiếng động thật: điều hòa, gõ phím, nhạc nền nhỏ). Hỏi Orchestrator để lấy lệnh `record-noise` (`ds-silence`) và lệnh đổi 16 kHz cho `cal_vi.wav`, `cal_en.wav`.

## 6. Sau mỗi bộ thu xong

Dựng manifest (đúng cú pháp đã dùng cho `ds-clean`, đổi `--dataset-id`, vẫn kèm `--split-file`). Xem tham số:
```
%DT% build-manifest --help
```
Nghe lại ngẫu nhiên 5 câu mỗi bộ. Sao lưu:
```
robocopy E:\LiveTranslateData D:\LiveTranslateData_backup /E
```
(Đổi `D:\` nếu cần. Không đẩy lên đám mây.)

## 7. Lịch dự kiến

| Ngày | Bộ |
|---|---|
| 25/10 | `ds-quiet`, `ds-slow` |
| 26/10 | `ds-fast`, `ds-loud` (loud nên ban ngày) |
| 27/10 | `ds-disfluent`, `ds-mispron` |
| Buổi ban ngày | `ds-silence`, `cal_vi.wav`, `cal_en.wav` |

Tệp này nằm ở gốc kho, không phải thư mục dữ liệu. Nó sẽ hiện trong `git status` như tệp chưa theo dõi; không cần commit.
