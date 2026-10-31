# Plan phiên P-001b — đóng gói (làm chắc script dựng: F3, F4, F5, N3 của audit P-001a)

Mã trong roadmap: P-001b · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** audit P-001a (`audit_packaging_p001a.md`: F3, F4, F5, N3); `results/packaging/p001a_report.md`; `packaging/build_portable.py`, `packaging/smoke_portable.py`; tài liệu 02 mục 4.12, 5.2; hợp đồng 1.2.0 (**không đổi**); `CLAUDE.md` quy ước 6, 9, 14, 16; điều cấm 2, 4, 6, 7, 8.

## Bối cảnh và phạm vi

P-001a dựng được zip chạy di động, nhưng script dựng còn bốn điểm yếu mà audit đã ghi:

- **F3** `--clean` xóa **mọi thứ** trong `--out`: gõ nhầm `--out` là mất dữ liệu.
- **F4** `--clean` làm mất lịch sử `BUILD_INFO` của các zip cũ (không còn truy vết zip nào dựng từ commit nào).
- **F5** DLL VC++ bị lấy từ **PATH của máy dựng** (bản dựng thử đã lấy từ Visual Studio *Insiders*): zip phụ thuộc máy dựng mà không ai biết.
- **N3** `npm run build` chưa nằm trong script: người chạy phải nhớ chạy trước, bản dựng có thể ôm giao diện cũ.

Phiên này chỉ **làm chắc script**; không thêm tính năng, không Inno Setup, không `desktop`, không ký số (E-010, P-001, P-002). Không đổi nội dung engine.

**Về phạm vi N2** (đồng ý đóng gói `cal_vi.wav`/`cal_en.wav`, tiếng của chủ dự án): **không làm trong phiên này**; chờ quyết định của chủ dự án. README và hướng dẫn cho người dùng lạ thuộc P-002 (bộ cài), không phải phiên này. Script chỉ cần không làm hỏng việc đó khi có (không thêm cờ liên quan).

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave15.toml`, làn `P-001b`. **Được ghi:** `packaging/**` và tệp **mới** `results/packaging/p001b_*`. **Chỉ đọc:** `engine/**` (làn E-010 đang sửa), `ui/**`, `bench/`, `scripts/`, `.contracts/`.
- Mọi đầu ra dựng ở `E:\LiveTranslate_build\p001b\` (khác `p001a`, để không đụng bản cũ). Luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng. `pip` chỉ vào venv dựng (quy ước 16), không vào Python toàn cục hay `engine\.venv`.
- **Hệ quả của làn song song:** `engine/**` có thể đang bị sửa dở trong lúc bạn dựng. Một lần dựng hỏng vì engine dở dang **không phải lỗi của bạn**: chạy lại sau ít phút; nếu hỏng ổn định mà bạn không sửa được trong làn, ghi vào báo cáo. Bản zip phát hành thật sẽ do chủ dự án dựng lại từ cây git sạch sau khi hai làn commit, nên mọi zip của phiên này có `dirty_tree: true` và **không** được coi là bản giao.

## Ràng buộc

- Cấm: `--onefile`, UPX, PyTorch/CUDA/Whisper trong bản dựng (điều cấm 6). Bản dựng không chứa gói mô hình, âm thanh thử, phiếu, nhật ký (điều cấm 4).
- Không đổi hợp đồng, hành vi engine, ngưỡng. Không thêm thư viện chạy. Công cụ dựng chỉ ở `packaging/requirements-build.txt` (ghim).
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Mọi lệnh Windows ghi sẵn thành script.
- Kiểm thử mới của script dùng `unittest` của thư viện chuẩn, đặt ở `packaging/tests/`, chạy bằng `py -3.11 -m unittest discover packaging\tests` (không cần venv, không vào `engine/tests`).

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2n.
2. `results/packaging/p001a_report.md` (toàn bộ) và `p001a_facts.json`.
3. `packaging/` toàn bộ (`build_portable.py`, `engine.spec`, `smoke_portable.py`, `requirements-build.txt`, `portable_kit/*`).
4. Skill WCA `SKILL.md`, `07` (khối checkpoint).

**Không đọc** `.reviews/audits/` (F3-F5, N3 đã nêu đủ ở đây).

## Việc 1 — `--clean` an toàn (F3)

1. Trước khi xóa bất cứ thứ gì: từ chối (thoát mã khác 0, thông báo rõ, **không xóa**) nếu `--out` (a) là gốc ổ đĩa, thư mục người dùng, thư mục kho, cha của kho, hoặc bên trong kho; (b) chứa `.git`; (c) tồn tại, không rỗng, và **không có tệp đánh dấu** `.lt_build_root` do chính script tạo.
2. Lần đầu dùng một `--out` rỗng hoặc chưa có: script tạo thư mục và ghi tệp đánh dấu (nội dung: phiên bản script, thời điểm, đường dẫn kho).
3. `--clean` chỉ xóa **các thư mục con do script biết** (venv dựng, `work`, `dist`, các thư mục tạm), không xóa phần còn lại của `--out` (đặc biệt: zip đã dựng và `BUILD_INFO`).
4. Thêm cờ `--dry-run-clean`: in những gì **sẽ** xóa rồi thoát.

## Việc 2 — Giữ lịch sử BUILD_INFO (F4)

1. Mỗi zip có tệp `BUILD_INFO` đi kèm đặt tên theo zip (`<tên_zip>.BUILD_INFO.json`) trong `--out`, **không** bị `--clean` hay lần dựng sau ghi đè. Tệp `BUILD_INFO.json` hiện có trong zip giữ nguyên.
2. Thêm `index.jsonl` trong `--out`: mỗi lần dựng một dòng (tên zip, SHA-256, commit, `dirty_tree`, thời điểm dựng theo đồng hồ hệ thống, phiên bản PyInstaller). Chỉ **thêm** dòng, không sửa dòng cũ.
3. `compare_with_previous` đọc từ `index.jsonl` thay vì từ `BUILD_INFO` duy nhất.

## Việc 3 — DLL VC++ không phụ thuộc PATH máy dựng (F5)

1. Chạy PyInstaller (và mọi lệnh con cần tìm DLL) với **PATH tối thiểu** do script đặt: `%SystemRoot%\System32`, `%SystemRoot%`, thư mục `Scripts` của venv dựng. Không kế thừa PATH của người dùng (bước `npm` của Việc 5 là ngoại lệ có chủ đích: cần `node`).
2. Sau khi PyInstaller xong, đọc `COLLECT-00.toc` (hoặc tệp `.toc`/`xref` tương đương PyInstaller sinh) để biết **mỗi DLL VC++ trong `_internal` được chép từ đâu**. Ghi vào `BUILD_INFO`: tên DLL, đường dẫn nguồn, SHA-256, phiên bản tệp, nhà phát hành (chữ ký số nếu đọc được bằng thư viện chuẩn hoặc PowerShell có sẵn; không cài gì).
3. Quy tắc: nguồn hợp lệ là `System32` hoặc thư mục DLL VC++ của chính Python dùng để dựng. Nguồn nào khác (ví dụ thư mục Visual Studio, bản Insiders/Preview) → **dừng dựng, không tạo zip**, thông báo rõ nguồn nào. Nếu một DLL không tra được nguồn → dừng, không đoán.
4. Giữ kiểm "không có DLL VC++ thiếu" của bước kiểm sạch.

## Việc 4 — Dựng giao diện nằm trong script (N3)

1. `step_ui` tự chạy `npm ci` rồi `npm run build` (hoặc `npm run build` nếu `node_modules` đã khớp `package-lock.json`; chọn và ghi lý do) khi `ui/dist` thiếu hoặc cũ hơn mã nguồn; vẫn **dừng** nếu `npm run build` làm đổi tệp được git theo dõi (kiểm bằng `git status --porcelain` trước/sau).
2. Ghi vào `BUILD_INFO`: phiên bản `node`/`npm`, SHA-256 của `ui/dist/index.html` và tổng tệp `ui/dist`.
3. Nếu không thấy `node`/`npm`: dừng với thông báo nêu cách khắc phục, không bỏ qua.

## Việc 5 — Kiểm thử và dựng thật

1. `unittest` cho: từ chối `--out` nguy hiểm (từng điều kiện của Việc 1.1, dùng thư mục tạm thật); `--clean` chỉ xóa thư mục con biết; `index.jsonl` chỉ thêm; phân tích `.toc` (dùng tệp mẫu **có cấu trúc thật** rút từ lần dựng thật, nêu rõ nguồn trong test) cho Việc 3; quy tắc nguồn DLL hợp lệ/không hợp lệ.
2. Phép cắn: với mỗi điều kiện ở Việc 1.1 và quy tắc nguồn DLL ở Việc 3.3, gỡ kiểm → test đỏ.
3. Dựng thật hai lần từ `--clean` sạch vào `E:\LiveTranslate_build\p001b\`; lần hai không mất tệp của lần một (zip, `index.jsonl`); kiểm khói của `smoke_portable.py` qua cả hai nơi (giải nén vào đường dẫn có dấu cách).
4. Chứng minh F5: trên máy hiện tại (PATH có Visual Studio Insiders) bản dựng **không** lấy DLL từ đó; dán nguồn từng DLL.

## Điểm dễ sai

1. Xóa theo tên trong `E:\` dễ nhầm: mọi đường dẫn xóa phải đi qua một hàm duy nhất đã có test và so khớp **tiền tố thư mục `--out` đã giải quyết symlink/`..`**.
2. PATH tối thiểu làm mất `git`/`py`: lấy đường dẫn tuyệt đối của chúng trước, rồi mới thu hẹp PATH cho PyInstaller.
3. Không giết tiến trình theo tên (có thể có engine của chủ dự án đang chạy): chỉ kết thúc tiến trình do chính script mở.
4. Khối checkpoint ở mọi tệp mã mới (kể cả test).
5. Không thêm nhánh xử lý riêng cho tình huống ứng dụng nào (điều cấm 13).

## Dừng và báo khi

- Cần đổi hợp đồng, mã nguồn `engine/` hay `ui/`, hoặc ghi ngoài vùng cho phép.
- `npm run build` sửa tệp được git theo dõi.
- DLL VC++ **chỉ** có sẵn ở nguồn không hợp lệ trên máy này (báo: chủ dự án quyết định có cài VC++ Redistributable chính thức hay không).
- PyInstaller kéo PyTorch/CUDA vào bản dựng mà không gỡ được bằng cấu hình.

## Tiêu chí hoàn tất

1. `unittest` xanh 3 lần liên tiếp (dán số); mỗi phép cắn làm test đỏ.
2. Hai lần dựng thật từ sạch qua; `index.jsonl` có hai dòng; lần hai không xóa zip lần một.
3. `BUILD_INFO` có nguồn và SHA-256 mọi DLL VC++, và không có DLL nào từ Visual Studio.
4. Kiểm khói qua; `check_scope --lanes-file .plans\lanes\wave15.toml check`: ghi chỉ trong `packaging/**` và `results/packaging/p001b_*`.
5. Chưa kiểm, ghi thẳng: máy sạch, Windows 10, Defender/SmartScreen thật, bản dựng từ cây git sạch (việc của chủ dự án sau commit).

## Ghi chú bàn giao

Khối checkpoint ở tệp mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P001b`; `packaging/README` (nếu có) hoặc docstring đầu `build_portable.py` cập nhật cách dùng, cờ mới và cách đọc `index.jsonl`.

## Báo cáo

Kết luận một dòng; danh sách tệp tạo/sửa/xóa; lệnh và đầu ra thật; bảng nguồn DLL VC++; kích thước và SHA-256 zip; kết quả `unittest` và phép cắn; kiểm khói; "Cần Orchestrator biết"; điều chưa kiểm.
