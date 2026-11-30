# Vận hành song song — làn (lane)

Orchestrator · Bản 1.0 · 23/10/2026 · Cấu hình máy đọc: `.plans/lanes.toml` · Công cụ: `.reviews/tools/check_scope.py` · Phân quyền tệp: `.plans/ownership.md`

## 1. Khi nào chạy song song

Hai phiên coding chạy cùng lúc **chỉ khi** thỏa cả bốn:

1. Mỗi phiên là một **làn** có tập đường dẫn ghi riêng, **không giao nhau** (kiểm bằng `check_scope.py lint`).
2. Không phiên nào đọc kết quả đang làm dở của phiên kia (không phụ thuộc dữ liệu hay giao diện chưa chốt).
3. Không phiên nào cần máy yên để đo hiệu năng.
4. Mọi tệp dùng chung (Main, danh sách thư viện, cấu hình cấp layer) có **đúng một** làn chủ (`ownership.md` mục 3). Làn khác cần thay đổi tệp đó thì ghi yêu cầu bàn giao, không tự sửa.

Không đủ bốn điều thì chạy tuần tự. Tối đa **hai** làn cùng lúc (người vận hành chỉ có một màn hình và một lượt audit mỗi lần).

## 2. Quy tắc cho coding agent trong một làn

| # | Quy tắc | Lý do |
|---|---|---|
| L1 | Chỉ ghi trong `allow` của làn mình (plan nhắc lại danh sách). Ngoài đó là chỉ đọc, kể cả khi thấy lỗi | Kiểm được bằng đường dẫn |
| L2 | Chạy pytest **chỉ trên thư mục test của làn mình** và `tests/contract/` của workflow mình, không chạy cả bộ test | Mã làm dở của làn kia làm hỏng bộ test chung; bộ test đầy đủ chạy ở bước audit |
| L3 | Chỉ làn chủ `requirements*.txt` được `pip install` vào venv chung; làn kia dùng thư viện chuẩn hoặc báo "cần thư viện X" ở NOTES | Cài giữa chừng đổi môi trường dưới chân làn kia |
| L4 | Không chạy lệnh dọn dẹp hay định dạng lại cả kho hoặc cả `engine/` (xóa `__pycache__` toàn cục, `black .`, `git clean`, `git stash`, `git checkout`, `git reset`) | Phá việc dở của làn kia |
| L5 | Không đọc hay sửa thư mục workflow của làn kia khi nó đang chạy; cần giao diện của nó thì dùng đúng giao diện hợp đồng, nếu chưa có thì viết bản giả trong test của mình | Cô lập workflow (quy ước 3) |
| L6 | Cần việc ở tệp dùng chung mà làn mình không sở hữu: ghi vào NOTES mục "Cần từ làn khác" (tệp, thay đổi chính xác, lý do), **không** tự sửa, tiếp tục phần việc còn lại | Một người ghi một tệp |
| L7 | Mỗi làn có khối checkpoint riêng ở workflow mình; không ghi checkpoint của làn kia | Giao thức 07 |
| L8 | Không `git add/commit/push`; không đổi nhánh | Quy ước 15 |
| L9 | Báo cáo cuối phiên nêu danh sách tệp đã tạo/sửa/xóa và lệnh kiểm phạm vi `check_scope.py check` nếu chạy được | Audit nhanh hơn |
| L10 | Không giết tiến trình theo mẫu tên hay dòng lệnh (`pkill -f python`, `taskkill /IM python.exe`, `Stop-Process -Name python`); chỉ dừng tiến trình do chính mình khởi động, theo PID đã ghi | Làn kia cũng chạy Python; lệnh theo mẫu giết luôn tiến trình của nó (B-001, 23/10) |

## 3. Trình tự một đợt song song

1. **Orchestrator** viết hai plan theo `plan_skeleton_v2.md` (mục "Làn và phạm vi ghi" nhắc đúng `allow` của `lanes.toml`) và hai prompt theo `prompt_skeleton_v2.md`; chạy `check_scope.py lint` (0 vấn đề).
2. **Người vận hành**, ngay trước khi mở hai phiên: `git status --short` phải trống (mốc sạch), rồi chụp: `py -3.11 .reviews\tools\check_scope.py snapshot`.
3. Mở **hai cửa sổ Windows Terminal**, mỗi cửa sổ một phiên, dán prompt tương ứng. Hai phiên chạy độc lập; không cần ngồi canh.
4. Mỗi phiên xong thì người vận hành báo Orchestrator kèm báo cáo. Khi **cả hai** xong (hoặc một xong, một bị bỏ), người vận hành chạy `check_scope.py check` và dán kết quả, rồi báo Orchestrator.
5. **Orchestrator audit** theo `audit_skeleton_v2.md`: từng làn riêng (theo đường dẫn), rồi bước tích hợp (chạy cả bộ test 3 lần trên cây gộp, kiểm tra Main ráp đúng, kiểm hợp đồng). Chạy lại `check_scope.py check` để tự xác nhận.
6. **Người vận hành commit:** mỗi làn một `CAC:` riêng, danh sách tệp lấy bằng `check_scope.py paths --lane <mã>`; rồi một `OAC:` cho audit. Làn nào `Không đạt` thì không commit, chuyển phiên sửa.

Nếu một làn dừng giữa chừng (agent báo vướng), làn kia vẫn xong bình thường; làn dừng được mở lại bằng phiên bổ sung với plan hẹp, cùng `allow`.

## 4. Chọn làn mới

Thêm một làn = thêm một mục `[lanes.<mã>]` vào `lanes.toml` với `title` và `allow` (và quyết định chủ tệp dùng chung trong `ownership.md` mục 3). Các cặp dự kiến:

| Cặp | Điều kiện | Ghi chú |
|---|---|---|
| E-002 ∥ E-003 | Đã sẵn sàng (bản này) | `manage_packs` ∥ `capture_audio` + `inspect_audio_input` |
| E-004 ∥ E-005 | Sau E-002/E-003 và gói từ B-001 | `recognize_speech` ∥ `translate_text` + `manage_glossary`; Main và `requirements.txt` cần chủ mới, viết khi tới lượt |
| **Đã chốt 23/10:** đợt 1 B-001 ∥ E-004, đợt 2 E-005 ∥ B-002, đợt 3 E-006 ∥ B-003 | Mỗi đợt một tệp `.plans/lanes/wave<N>.toml` (dùng `--lanes-file`) | Ghép engine với bench để mỗi đợt có một làn engine (tránh hai làn cùng cần `requirements.txt`) — xem `ownership.md` mục 2b |
| engine ∥ bench (B-001) | Khi giao diện `pack_manifest` đã được E-002 chốt | Khác layer nên dễ tách; `import-pack` là điểm gặp, tích hợp bằng một bước audit |
| engine ∥ ui | Từ chặng web, khi `api_contract` đã khóa | Khác ngôn ngữ, ít xung đột; tích hợp bằng `api_contract` |

## 5. Những gì lanes **không** làm được

- Không phát hiện **ai** ghi một tệp, chỉ phát hiện tệp nào đổi và có thuộc làn nào không. Vì mỗi tệp thuộc đúng một làn, nên "tệp của làn A đổi" gần như chắc chắn do phiên A; nếu phiên B cũng đụng thì đó là vi phạm L1 mà công cụ **không** thấy. Bù lại: audit đọc báo cáo của từng phiên đối chiếu danh sách tệp.
- Không ngăn hai phiên cùng sửa `engine\.venv`; L3 dựa vào kỷ luật và vào việc audit chạy lại từ venv đã cài đúng `requirements.txt`.
- Không thay thế audit tích hợp: hai làn đạt riêng vẫn có thể hỏng khi ghép (Main thiếu dây nối, hai workflow giả định khác nhau về cùng một tệp). Đó là lý do bước 5 luôn có phần tích hợp.

## Bổ sung 30/11/2026: bài học v5

- **Tài nguyên máy là phạm vi dùng chung.** Hai làn ghi vào hai tập đường dẫn khác nhau vẫn có thể giẫm lên nhau qua RAM và CPU. Ở wave 94, test engine nạp mô hình thật đã hết RAM (`mkl_malloc`) khi bốn làn khác cùng chạy test. Từ đó: một làn có test nạp mô hình thật thì chạy **một mình**, ghi rõ trong tệp làn và trong plan.
- **Test nặng về thời gian** (ui với ngưỡng 5 s, bench `test_rr_ui`) có thể đỏ khi máy bận. Chạy lại khi máy yên **trước khi** coi là lỗi. Không nới ngưỡng.
- **App đã cài và engine web là "làn ẩn"**: chúng ghi vào `%LOCALAPPDATA%\LiveTranslate`. Trong lúc chạy test engine thì đóng cả hai.
- **Phiên dựng bộ cài `--release` cần cây sạch.** Sửa mã đặt ở một làn của đợt trước, commit xong mới mở làn dựng (P-014 rồi P-015).
- `check_scope` có thể báo `.claude/scheduled_tasks.lock`. Đây là tệp khóa của ứng dụng Claude, đã được loại trong `.git/info/exclude`, không phải vi phạm.
