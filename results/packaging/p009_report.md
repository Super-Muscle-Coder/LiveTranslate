# Báo cáo P-009 — chuẩn bị dựng 5.0.0 (build ui luôn mới, bộ gói v5, nodeps, notices, N4)

Làn P-009, wave 87, chạy cục bộ. **Không dựng bộ cài phát hành.** Không `git add/commit/push`, không xóa gói hay bản dựng cũ, không tắt diệt virus.

## Kết luận

- Việc 1–4 và 6 xong, có bằng chứng bên dưới. Bộ cài thử **2 205 888 840 B = 2,21 GB (2,05 GiB) ≤ 2,5 GB**.
- **N4 (lần cài đầu hỏng): KHÔNG tái hiện; nguyên nhân gốc CHƯA tìm ra.** Smoke 5/5 sạch. Đã thêm chốt chặn cho dấu hiệu nghi (mục N4) và đề xuất câu chữ cho ghi chú phát hành.
- `packaging/tests`: **159 test OK ×3** (mốc v4: 131/135). Hai phép cắn đều đỏ như yêu cầu.

## 1. N3 — `--release` luôn dựng lại `ui/dist`

- `build_portable.plan_ui_build(release, dist_is_fresh, node_modules_match)`: `--release` luôn trả `["npm ci", "npm run build"]`; không phát hành giữ cách cũ.
- `step_ui(release=...)` chạy đúng các lệnh đó, kiểm `index.html` được ghi lại sau `npm run build`, và ghi vào `BUILD_INFO`: `ui_dist_tree_sha256` (băm cây `ui/dist`), `ui_dist_index_sha256`, `ui_source_commit` (commit cuối chạm `ui/`), `ui_release_rebuild`. `build_installer` truyền `release=args.release`; `--reuse-ui-dist` vẫn cấm cùng `--release` (test).
- Bản thử dùng `--reuse-ui-dist` (U-022 đang sửa `ui`): BUILD_INFO ghi rõ "reused ... trial build", tree sha256 `e55c1dfe6a232e4b699c291ae77f2f6baa8c5f8e19c2f5fc445c236a1bb79d0b`.
- **Chưa kiểm:** đường `--release` thật (npm ci + build thật, cây sạch) chưa chạy; chỉ test bằng giả lập `run`/`git`. Sẽ chạy ở P-010.

## 2. Bộ gói phát hành v5

`E:\LiveTranslate_models\packs_release_v5\` (sao chép, nguồn nguyên vẹn; đã đối chiếu từng SHA-256 với nguồn: 11/11 khớp). `SHA256SUMS.txt` nằm trong thư mục; bản sao ở `results/packaging/p009_packs_sha256.txt`. Script: `packaging/assemble_packs.py` (không ghi đè; tệp đích khác băm thì dừng).

| SHA-256 | Tệp | Byte | Giấy phép (manifest) |
|---|---|---|---|
| `a67dfb58a1cd39d3d4cef2dd45e563561de186032e87a283a4b421fd40529ca5` | asr-de-fastconformer-1.0.0.zip | 136 488 410 | CC-BY-4.0 |
| `4eb1210eaff53f7f649d31c1b45791f9cd500b25d4b30be42de0a80fe5c16c8e` | asr-en-parakeet-1.0.0.zip | 661 193 581 | CC-BY-4.0 |
| `99236127dcec4af0fdfd47e8425eb103274cfba6cabe2bb8f1300411fa53b500` | asr-ru-vosk-1.0.0.zip | 72 470 657 | Apache-2.0 |
| `67ec3717e17ae7c44ff50d6e2a765e7d6ec7e0a5686c57aacacd223dd41dd245` | asr-vi-zipformer-1.0.0.zip | 77 091 093 | Apache-2.0 |
| `12016a8324d5cf992c2c2f8743c40de5e512ca95a6144b8a38ce2101ccfb7ce2` | mt-envit5-1.1.0.zip | 277 710 856 | OpenRAIL |
| `8a2c235e28d383d34e7b95ae9607a27bbdef60da4e331e53a16bc9bd485e16e6` | mt-opus-de-en-1.0.0.zip | 77 055 634 | Apache-2.0 |
| `81542c18d744426dabf16d84886e45dd162f24bbe1c188e61fa412bebc70d8b4` | mt-opus-en-de-1.0.0.zip | 77 056 576 | CC-BY-4.0 |
| `cbfadad82d23ca70069f603e6a31b92e7bd510d1744b3fe54bc2bd24cd41381d` | mt-opus-en-ru-1.0.0.zip | 243 718 576 | CC-BY-4.0 |
| `c426a289774d8ba155e8662779bc9452a09aeca9c736417fdc30fe39d7ba72d9` | mt-opus-ru-en-1.0.0.zip | 243 140 235 | CC-BY-4.0 |
| `b13657af5d95294a6657ba8a12995b78368188d64656fbb5f54ebfe1e5a55caf` | punct-horizon-small-1.0.0.zip | 273 897 506 | Apache-2.0 |
| `7ce8f6f8314f903d9e72073c405f3dca9ef76566124f3a4095bc4934d3307e82` | vad-silero-1.0.0.zip | 645 493 | MIT |

- Ngôn ngữ bắt buộc: `packaging/pack_set.toml` (`required_languages = ["vi","en","ru","de"]`, `pivot_language`, `optional_kinds = ["punct"]`), đọc bởi `installer_logic.load_pack_set_config`. Hằng `REQUIRED_LANGUAGES` / `PIVOT_LANGUAGE` đã bỏ khỏi code (test khẳng định).
- Gói `punct`: không bắt buộc; nếu có thì phải khai ≥ 1 ngôn ngữ và chỉ khai ngôn ngữ có gói `asr` phủ (vi, en, ru, de hợp lệ).
- `DEFAULT_PACKS` → `packs_release_v5`. `smoke_installer.EXPECTED_PACKS` không còn viết cứng: đọc `pack_id` từ `<bộ cài>.BUILD_INFO.json`, thiếu thì dừng.
- Đường dẫn tới mt vi↔de: không có gói trực tiếp, đi qua tiếng Anh (luật pivot), đúng như phép kiểm bộ gói.

## 3. Thư viện engine trong bản dựng (nodeps) và kiểm sạch

- `step_venv`: `pip install -r requirements.txt -r requirements-build.txt`, rồi `pip install --no-deps -r requirements-nodeps.txt` (quy ước 16), qua pip hệ thống với `--python <venv>`. Thiếu `requirements-nodeps.txt` trong nguồn thì dừng. (Test: hai lệnh pip theo đúng thứ tự, lệnh sau có `--no-deps`.)
- `pip freeze` của venv dựng: `onnxruntime 1.32.0`, `tokenizers 0.23.3`, `sherpa-onnx(-core) 1.13.8`; **không có torch, không có huggingface-hub**.
- Phép kiểm sạch mới `engine_tree_problems` (thay cho "đúng 1 onnxruntime.dll"): không `torch/whisper/nvidia/cuda`, không `huggingface_hub`, **có đủ**: `sherpa_onnx/lib/onnxruntime.dll`, `onnxruntime/capi/onnxruntime.dll`, `onnxruntime_providers_shared.dll`, `onnxruntime_pybind11_state.pyd`, `tokenizers/tokenizers*.pyd`; đúng 2 `onnxruntime.dll`; 3 DLL VC++.
- Kết quả trên `dist\engine` của bản thử: `forbidden_found 0`, `onnxruntime_dll_count 2`, `tokenizers_present true`; tệp thật: `_internal/onnxruntime/capi/onnxruntime.dll`, `…/onnxruntime_providers_shared.dll`, `_internal/sherpa_onnx/lib/onnxruntime.dll`, `_internal/tokenizers/tokenizers.pyd`. DLL VC++ thống nhất System32 v14.52.37025.0 (provenance Valid), không lệch phép kiểm BUILD_INFO (điều P-008 để ngỏ: nay đã kiểm trong bản dựng thật). Thư mục `dist\engine` 225 MB.
- **Chưa kiểm:** chưa thử loại `onnxruntime/capi/onnxruntime.dll` (22,7 MB, nghi không dùng) — không thuộc phạm vi; chưa chạy punct thật trong engine đóng gói (smoke chỉ replay vi→en).

## 4. N6 — notices

- `step_notices` đọc giấy phép pip từ cả `requirements.txt` lẫn `requirements-nodeps.txt` (`pip_license_dump.py` nhận nhiều tệp). Mục `unresolved` nay **làm dừng bản dựng** (`bp.die`) thay vì chỉ in; BUILD_INFO ghi `notices.pip_names`.
- Bản thử: **37 pip, 3 npm, 11 gói; `unresolved: []` (0)**. Giấy phép gói lấy nguyên văn từ manifest/`license_text_file` trong zip.
- So với 4.0.1 (`E:\LiveTranslate_build\p002\stage\app\THIRD_PARTY_NOTICES.txt`, chạy `packaging/notices_diff.py`; đầu ra `p009_notices_diff.txt`): **thêm 9, bớt 0, đổi phiên bản 0, đổi giấy phép 0.**

| Mục | Mới | Giấy phép |
|---|---|---|
| Gói | asr-de-fastconformer 1.0.0 | CC-BY-4.0 |
| Gói | mt-opus-de-en 1.0.0 | Apache-2.0 |
| Gói | mt-opus-en-de 1.0.0 | CC-BY-4.0 |
| Gói | punct-horizon-small 1.0.0 | Apache-2.0 |
| Python | onnxruntime 1.32.0 | MIT License |
| Python | flatbuffers 25.12.19 | Apache 2.0 |
| Python | packaging 26.3 | Apache-2.0 OR BSD-2-Clause |
| Python | protobuf 7.36.2 | 3-Clause BSD License |
| Python | tokenizers 0.23.3 | "Apache Software License, Apache Software License" (nhãn lặp là nguyên văn từ classifier của gói; không sửa) |

- Lưu ý: `app_version` trong `engine.toml` vẫn **4.0.1**, nên tiêu đề notices ghi 4.0.1; nâng 5.0.0 không thuộc làn này.

## 5. N4 — lần cài đầu hỏng

**Bản thử:** `E:\LiveTranslate_build\p009\LiveTranslate-Setup-82d0d47-dirty-20261125.exe`, SHA-256 `6fcf7dd5d072e654a3c06b757fe21e0b11b7584417a0f1cf8569feb631303631`, dựng 199 s từ cây bẩn (`--reuse-ui-dist`, không `--release`), bootstrapper WebView2 chữ ký Microsoft hợp lệ.

**5 lần smoke liên tiếp**, mỗi lần một `--work` mới (`smoke_run1..5`), lần 1 bắt đầu **22 s sau khi tệp exe được ghi xong** (đúng điều kiện "exe mới"):

| Lần | Bắt đầu | Kết thúc | Kết quả | Cài lần 1 |
|---|---|---|---|---|
| 1 | 15:57:07 | 16:02:45 | PASSED, 81 OK / 0 FAIL | 40 s |
| 2 | 16:02:45 | 16:07:51 | PASSED, 81/0 | |
| 3 | 16:07:51 | 16:11:49 | PASSED, 81/0 | |
| 4 | 16:11:49 | 16:15:45 | PASSED, 81/0 | |
| 5 | 16:15:45 | 16:21:16 | PASSED, 81/0 | |

(`p009_smoke_installer_{1..5}.{txt,json}`; `p009_smoke_runs_timeline.txt`. Cột "exit" trong timeline không đáng tin vì `$?` bị `$(date)` ghi đè; kết quả lấy từ dòng `PASSED` và đếm OK/FAIL.) **Không lần nào hỏng, nên không có nhật ký Inno của lần hỏng để nộp.** Smoke ghi thêm `provenance[...]` (tuổi mtime/ctime của exe) và, nếu cài hỏng, đuôi nhật ký Inno vào JSON.

**Đọc lại bằng chứng cũ (P-006, P-007 — `p006_smoke1_evidence`, `p007_smoke1_evidence`):**
- Cả hai lần hỏng có cùng dấu vết: `unins000.exe` và `unins001.exe` đủ cỡ nhưng `.dat` **0 byte**, `unins002` là bản thật; thời điểm tạo cách nhau ~25–30 s (P-007: 14:43:41, 14:44:10, 14:44:35; P-006: 18:59:22, 18:59:48, 19:02:35).
- Lệnh cài lần 1 của smoke kéo dài 116 s (P-007) so với 29–40 s khi sạch; `setup1.log` chỉ giữ lần chạy cuối (mở 14:44:35). Smoke gọi bộ cài đúng một lần, nên ba "thế hệ" Setup vào cùng thư mục cho thấy các Setup chồng nhau hoặc bị cắt giữa chừng rồi chạy lại; "Setup bị cắt trước khi ghi `.dat`" khớp với `.dat` 0 B. Các lần "hỏng" sau đó đều chạy lại sạch vì thư mục thử được dọn.
- **Đây là suy luận, chưa chứng minh.** Chưa xác định ai khởi chạy hai Setup đầu (nghi: lần gọi smoke bị ngắt/chạy chồng ngoài tầm nhìn của nhật ký; loại trừ "diệt virus quét exe mới": 5/5 sạch dù exe mới ghi 22 s trước, và P-004 đã thử bản sao). Cũng **chưa loại trừ** quét diệt virus lúc có tranh chấp tệp; tôi không tắt diệt virus nên không thử được.

**Đã làm (smoke, không đổi `.iss` vì chưa có bằng chứng lỗi ở `.iss`):**
1. Smoke `installer` **từ chối chạy** khi còn tiến trình Setup giai đoạn hai (`/SL5=`), báo tên tiến trình. Kiểm chứng: chạy lần A, 22 s sau chạy lần B → B dừng ngay với "an Inno Setup process is still running (['25956 LiveTranslate-Setup-…tmp'])" (`p009_smoke_installer_7_guard_B.txt`), A vẫn PASSED 82 OK / 0 FAIL (`p009_smoke_installer_6_guard_A.*`). Có unit test (không tạo thư mục nào khi bị chặn).
2. Thêm phép kiểm "không có `unins*.dat` rỗng" sau cài lần 1.

Vì vậy tiêu chí "sửa rồi 5/5" được hiểu: 5/5 sạch trước khi sửa (không có gì hỏng để sửa), và 1/1 sạch với chốt chặn mới (lần A). Tôi **không** khẳng định N4 đã hết.

**Đề xuất câu chữ cho ghi chú phát hành:** "Nếu lần cài đầu báo lỗi hoặc dừng giữa chừng, đóng mọi cửa sổ cài đặt đang mở, rồi chạy lại bộ cài; bản cài đè giữ nguyên dữ liệu và gói đã nạp."

## 6. Kích thước

`installer_bytes` = 2 205 888 840 B (2,206 GB; 2,054 GiB) ≤ 2,5 GB (dư ~0,29 GB). Ước tính P-008 ~2,2 GB: đúng. Thành phần: 11 gói ≈ 2,14 GB nén-không (zip lưu nguyên), ứng dụng 235 MB. `space_need_mb`: app 275, temp 2092, data 2380.

## 7. Test và phép cắn

- Lệnh: `py -3.11 -m unittest discover -s packaging/tests`. **159 test, OK ×3** sau lần sửa cuối (`p009_unittest_{1,2,3}.txt`; 32,9 / 32,1 / 31,5 s). Mới: `tests/test_p009.py` (18 test: `plan_ui_build`, `step_ui` giả lập, kiểm sạch cây, hai lệnh pip, assemble_packs, notices_diff, danh sách gói của smoke, chốt chặn Setup) và 6 test thêm vào `test_installer_logic.py` (de bắt buộc, cấu hình điều khiển phép kiểm, punct tùy chọn).
- **Cắn 1:** đổi nhánh release của `plan_ui_build` thành `["npm ci"]` (bỏ `npm run build`) → 2 test đỏ (`test_release_always_runs_ci_then_build`, `test_release_rebuilds_even_when_dist_is_newer`); `p009_bite_npm_build.txt`. Đã khôi phục.
- **Cắn 2:** bỏ `de` khỏi `pack_set.toml` → 3 test đỏ (`test_missing_asr_de_is_refused`, `test_missing_de_mt_route_is_refused`, `test_required_languages_come_from_the_shipped_config_and_include_de`); `p009_bite_de_config.txt`. Đã khôi phục (so sánh `cmp` khớp bản sao).

## mtime các tệp đã sửa/thêm (25/11/2026)

`build_portable.py` 15:53:45 · `build_installer.py` 16:22:09 · `installer_logic.py` 15:46:30 · `smoke_installer.py` 16:17:34 · `pip_license_dump.py` 15:47:28 · `pack_set.toml` 15:53:46 · `assemble_packs.py` 15:48:18 · `notices_diff.py` 15:48:27 · `tests/test_installer_logic.py` 15:51:30 · `tests/test_p009.py` 16:21:59.

Bản thử được dựng lúc ~15:55, trước hai sửa nhỏ sau đó (`build_installer.reuse_ui_dist` ghi thêm `ui_source_commit`/`ui_release_rebuild`, và checkpoint); logic dựng/stage không đổi.

## Chưa kiểm

- Đường `--release` thật (npm ci + build thật, cây sạch, `ui/dist` mới) — P-010.
- Nguyên nhân gốc N4 và việc `.iss` có cần đổi hay không; không tái hiện được; "chạy chồng" mới là suy luận từ nhật ký cũ.
- Cài trên máy sạch/yếu, WebView2 thiếu, ngưỡng Bảng 7.2 trên máy tối thiểu.
- Punct, tiếng Đức chạy thật trong engine đóng gói (smoke chỉ nạp gói và replay vi→en); `app_version` vẫn 4.0.1.
- Bước nhìn thấy giao diện bằng mắt.
- Cả ba lần chạy `packaging/tests` chạy khi không có smoke nào đang chạy; lần A (chốt chặn) chạy trước khi sửa lần cuối `build_installer.py` (chỉ checkpoint) nên không dựng lại bộ cài.
