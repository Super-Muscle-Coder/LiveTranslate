# Audit wave 94 — dọn dẹp trước khi dựng lại 5.0.0

> Orchestrator, 27/11/2026. Chuẩn: `.plans/v5/cleanup_policy_v5.md` (mục 1–5, 4b K1–K12). Năm làn: E-032, U-024, B-023, S-030, P-011.
> Biên bản này viết từng phần: bốn làn đã kết thúc; **E-032 chưa xong** (mục 6).

## 1. Cách kiểm

- Đọc `git status --short` và `git diff` của từng làn trên cây cục bộ (HEAD `b124632`).
- So mtime: tệp nguồn sửa sau cùng của làn so với log chạy cuối đầu tiên.
- Đọc đuôi từng log cuối; đối chiếu tổng số test với số agent khai.
- Kiểm riêng các thay đổi có thể đổi hành vi: token CSS bị xóa, kiểu bị xóa, chuỗi phiên bản, biểu tượng.
- **Chưa tự chạy lại test**: máy đang chạy baseline của E-032; chạy chồng làm sai số đo của làn đó. Lệnh chạy lại ở mục 7, chạy sau khi E-032 xong.

## 2. Mtime

| Làn | Nguồn sửa cuối (UTC) | Log cuối đầu tiên (UTC) | Kết luận |
|---|---|---|---|
| U-024 | 02:57:53 `ui/src/kit/index.ts` | 03:00:19 `u024_final_test_run1.log` | Hợp lệ |
| B-023 | 03:01:50 `bench/README_dev.md` | 03:04:21 `b023_final_1.txt` | Hợp lệ |
| S-030 | 03:03:08 `scripts/punct_survey/punct_core.py` | 03:04:58 `s030_final_run1.txt` | Hợp lệ |
| P-011 | 02:58:18 `packaging/tests/test_iss_data_root.py` | 02:59:21 `p011_unittest_1.txt` | Hợp lệ |

## 3. Đuôi log và số test

| Làn | Mốc | Cuối (×3) | Khớp lời khai |
|---|---|---|---|
| U-024 | 1718 | 1721 passed, 106 tệp; lint, lint:style, lint:deps, build exit 0 | Có (+3 test favicon) |
| B-023 | 906 + 8 skipped | 906 + 8 skipped, exit 0 | Có |
| S-030 | 403 | 403 passed | Có |
| P-011 | 159 | 164 OK | Có (+5 `test_icon.py`) |

## 4. Diff

**U-024 (chấp nhận).**
- Đã xóa 7 token alias và 5 giá trị `--base-*`. Ngoài dòng mô tả trong checkpoint `kit/index.ts`, không còn tham chiếu nào trong `ui/src`, `ui/index.html` hay `packaging` (grep từng tên).
- Đã xóa `LayerConfigs`; không còn tham chiếu.
- Mọi dòng thêm có chứa `2.8.0` đều là chú thích, không có hằng số nào đổi giá trị.
- `ui/public/favicon.ico` trùng SHA-256 với `.plans/v5/brand/livetranslate.ico` (`529ef2c7…e599`).

**B-023 (chấp nhận).** Diff gồm một import thừa (`re`), ba docstring và README. Không chạy test sau từng đợt như plan yêu cầu. Chấp nhận được vì thay đổi chỉ là chú thích, cộng một import, và ba lần chạy cuối đều xanh.

**S-030 (chấp nhận).** Sau khi lọc bỏ các dòng xóa import, chỉ còn các dòng import viết lại (bỏ tên thừa) và xóa `PUNCT_KINDS`. Không có thay đổi logic.

**P-011 (chấp nhận, kèm một sửa nhỏ chuyển sang P-012).**
- Biểu tượng:
  - `packaging/installer/livetranslate.ico` trùng SHA-256 với tệp brand.
  - `SetupIconFile=livetranslate.ico` đã có trong `.iss`.
  - `build_installer.py` dừng khi thiếu tệp và chép tệp cạnh `.iss` trong stage.
  - `engine.spec` có `icon=str(ICON)` ở cả hai `EXE`, và `SystemExit` khi thiếu tệp.
- **Tìm ra nguồn `SyntaxWarning` mà agent khai chưa tìm được.** Đó là chuỗi thường chứa `\L`:
  - `packaging/tests/test_icon.py:48` — tệp mới của chính P-011;
  - `packaging/tests/test_iss_data_root.py:332` — có từ trước.
  - Test vẫn đúng, vì `\L` không phải escape hợp lệ nên Python giữ nguyên, nhưng mỗi lần chạy sinh cảnh báo, và về sau sẽ thành lỗi.
  - Cách sửa: thêm tiền tố `r` cho hai chuỗi. **Giao cho P-012 làm đầu tiên**, trước khi dựng.

## 5. Rà khung K1–K12: phát hiện, quyết định

| # | Phát hiện | Làn | Quyết định |
|---|---|---|---|
| F1 | 7 tệp packaging thiếu khối checkpoint (K3) | P-011 | Hoãn sau 5.0.0. Không vào bộ cài, không đổi hành vi. Ghi vào nợ trong release notes. |
| F2 | `score_longform/services.py` thiếu checkpoint (K3) | B-023 | Hoãn sau 5.0.0. Cần ghi chú thật từ B-015/B-022b; bench không vào bộ cài. |
| F3 | Checkpoint `kit` và `main` thiếu mục U-019…U-023 (K3) | U-024 | Hoãn. U-024 đã ghi trong checkpoint rằng các test u019b/u020/u021/u023 là bản ghi thay thế. |
| F4 | `initialLanguage` chỉ test gọi | U-024 | Giữ nguyên. Xóa thì mất test, không có lợi về hành vi. |
| F5 | `ui/` chưa có README riêng; README survey thiếu một dòng về venv (K11) | U-024, S-030 | Hoãn sang đợt tài liệu sau 5.0.0. |
| F6 | `tokenizers` ghim nhưng chỉ đến từ `transformers`; `PyYAML` chỉ test dùng | B-023 | Giữ nguyên (venv bench, không vào bộ cài). |
| F7 | Bốn test bench trộn CRLF/LF | B-023 | Giữ nguyên; `.gitattributes` `* text=auto` chuẩn hóa khi commit. |
| F8 | `lang="vi"` trong trang HTML dự phòng của engine (K6) | E-032 | Không vi phạm: markup, không phải nhánh xử lý. Chờ báo cáo E-032. |
| — | K7 (quyền riêng tư), K8 (bảo mật cục bộ) | 4 làn | Không có phát hiện. |

## 6. E-032 — chưa xong

- Lúc 10:17 (giờ VN), baseline `results/engine/e032_baseline_20261127_095224.log` mới chạy khoảng 49% và vẫn đang ghi. Agent chạy nó tách nền nên **không tự biết khi nào xong**; chủ dự án phải nhắn để agent làm tiếp.
- Chưa có thay đổi nào trong `engine/`.
- Agent đã định sửa:
  - bỏ 4 import thừa: `sys`, `math`, `copy`, `PackRoute`;
  - bỏ hằng `LISTEN_BACKLOG`;
  - giữ 4 hằng nghi ngờ.
  Phạm vi này hợp lý.
- Audit E-032 bổ sung vào biên bản này khi có báo cáo.

## 7. Chạy lại (chủ dự án, sau khi E-032 xong)

```powershell
cd E:\LiveTranslate\ui; npm test -- --run; npm run lint; npm run build; cd ..
bench\.venv\Scripts\python -m pytest bench\tests -q
foreach ($d in 'punct_survey','a0_data','log_tools','asr_survey','baseline','context_survey','core_survey','de_survey','l2arctic_t7','ru_survey','soak','survey') { "== $d"; scripts\survey\.venv\Scripts\python -m pytest scripts\$d\tests -q -p no:cacheprovider | Select-Object -Last 1 }
scripts\dataset_tools\.venv\Scripts\python -m pytest scripts\dataset_tools\tests -q -p no:cacheprovider | Select-Object -Last 1
packaging\.venv\Scripts\python -m unittest discover -s packaging\tests
engine\.venv\Scripts\python .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave94.toml check
```

Kỳ vọng: ui 1721, bench 906 + 8, scripts 403, packaging 164, `check_scope` sạch.

## 8. Kết luận tạm

U-024, B-023, S-030, P-011, E-032: **đạt** (E-032 ở mục 9). Bốn làn đầu chờ chủ dự án chạy lại (mục 7). Sửa `\L` thuộc về P-012.

## 9. E-032 (bổ sung 27/11, 13:10)

- Baseline lần đầu: 2770 passed + 3 skipped, 2 failed, 1 error. Nguyên nhân là môi trường: thiếu RAM khi nạp mô hình (`mkl_malloc`), vì bốn làn khác chạy test cùng lúc, và ứng dụng đã cài ghi vào `%LOCALAPPDATA%\LiveTranslate` (nhật ký `engine-20261127T020724Z-28412.jsonl`, `webview2`). Chạy lại riêng hai test đó: qua (`e032_baseline_rerun_20261127_104021.log`).
- Diff gồm 4 import thừa, `LISTEN_BACKLOG`, hai dòng chú thích trong checkpoint `translate_live` (cờ mặc định, đường dẫn test hỏng) và một mục trong `README_dev.md`. Không có thay đổi logic.
- Mtime: mã sửa lần cuối 03:56:54 UTC; lần chạy cuối 1 bắt đầu 03:57 (10:57 giờ VN). README sửa lúc 05:05, giữa lần 2 và lần 3; đó chỉ là tài liệu nên chấp nhận.
- Ba lần chạy cuối: 2772 passed + 3 skipped (33 phút mỗi lần). Khớp với báo cáo.
- Chưa làm: sửa chú thích phiên bản cũ trong test (I-001) và các mục rà sâu còn ghi "chưa kiểm". **Hoãn sang sau 5.0.0.** Các mục này không đổi hành vi, mà làm thì phải chạy lại ×3 (khoảng 100 phút).
- Kết luận: **đạt**.

## 10. Bài học

Không chạy song song nhiều làn có test nạp mô hình thật, và không mở ứng dụng đã cài khi đang chạy test engine. Từ nay plan ghi rõ thứ tự chạy test.

## 11. Chủ dự án chạy lại (27/11, 13:14–13:57)

| Bộ | Kết quả | Khớp |
|---|---|---|
| ui | 1721 passed (106 tệp); lint, lint:style, lint:deps exit 0; build OK | Có |
| bench | 906 passed + 8 skipped | Có |
| scripts | 403 passed (13 bộ; dataset_tools 43) | Có |
| packaging | 164, OK (skipped=12) | Có (xem ghi chú) |
| engine | 2772 passed + 3 skipped (32:59) | Có |

- **packaging skipped=12:** 12 test này bị bỏ qua có chủ đích. `test_iss_data_root` dừng khi trên máy đã có một bản Live Translate cài thật (cùng AppId), để không nâng cấp hay gỡ nhầm bản đó; lúc chạy, máy chủ dự án vẫn còn bản 5.0.0 `d4c3ac1`. Ba lần chạy của agent (164 OK, không bỏ qua test nào) đã phủ các test này. P-012 gỡ bản cũ trước nên sẽ chạy đủ.
- **check_scope:** `ok: false`, chỉ vì `.claude/scheduled_tasks.lock`. Đây là tệp khóa do ứng dụng Claude tạo khi có scheduled task, không phải agent sửa. Tệp đã nằm trong `.git/info/exclude`, nên không vào git. **Không phải vi phạm**; ghi nhận. Không có tệp nào ngoài làn. Bốn tệp trong vùng Orchestrator là của chính Orchestrator (P-012, wave95, biên bản này).
- **Kết luận cuối: wave 94 đạt.**
