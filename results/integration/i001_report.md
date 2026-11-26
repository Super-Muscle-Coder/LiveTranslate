# I-001 (G11): chạy test toàn kho trên cây sạch dựng từ commit

Ngày chạy: 26/11/2026 · Máy: máy dự án (Windows, CPU) · Phiên chỉ chạy, đếm, báo; không sửa gì ngoài `results/integration/` và `E:\LiveTranslate_g11\`.

**Commit:** `75fc1e9857479077cc58078a0cb67680289ef9ea` (`75fc1e9`), `git status --short` trống trước khi chạy.
**Cây sạch:** `E:\LiveTranslate_g11\75fc1e9857479077cc58078a0cb67680289ef9ea\` (`git archive HEAD`, giữ nguyên để Orchestrator kiểm). Không có `.git`.
**Cách nối môi trường:** python.exe của venv trong cây làm việc; junction `ui\node_modules` (và ở lượt chạy lại, `engine\.venv`). Cả hai junction đã gỡ bằng `rmdir`; `engine\.venv` và `ui\node_modules` thật còn nguyên. Không `pip install`/`npm install`.

## Bảng tổng

Lượt đầu = `i001_<bộ>.log`; lượt chạy lại (một lần, do lỗi môi trường của chính phiên này) = `i001_rerun_<bộ>.log`. Log lượt đầu không bị ghi đè.

| Bộ | Lượt | passed | failed | skipped | errors | Đã khai | Khớp |
|---|---|---|---|---|---|---|---|
| engine, `LT_PACKS_DIR=...\packs` | đầu | 2767 | 0 | 8 | 0 | 2767 + 8 (E-031) | khớp |
| engine, `LT_PACKS_DIR=...\packs_v5` | đầu | 2737 | 0 | 11 | 27 (lỗi setup, xem dưới) | (không có mốc) | n/a |
| ui test (vitest) | đầu | 1714 (104 tệp) | 0 | 0 | 0 | 1714 (U-022) | khớp |
| ui lint (`--max-warnings 0`) | đầu | sạch | | | | | |
| ui `npm run build` (`tsc` + `vite build`) | đầu | thành công | | | | | |
| bench toàn bộ | đầu | 896 | 8 | 10 | 0 | 906 + 8 (B-021) | xem dưới |
| bench toàn bộ | chạy lại | 904 | 0 | 10 | 0 | 906 + 8 | tổng 914 = 914, tách khác (xem dưới) |
| bench `test_installed_packs.py` (`packs_release_v5`) | đầu | 7 | 11 | 0 | 0 | | |
| bench `test_installed_packs.py` | chạy lại | 18 | 0 | 0 | 0 | B-021 (+8) | khớp |
| `scripts/punct_survey/tests` | đầu | 0 | 0 | 0 | 1 lỗi thu thập | | |
| `scripts/punct_survey/tests` | chạy lại | 133 | 0 | 0 | 0 | 133 (S-029) | khớp |
| `scripts/log_tools` | đầu | 20 | 0 | 0 | 0 | | |
| `scripts/a0_data/tests` | đầu | 0 | 0 | 0 | 5 lỗi thu thập | | |
| `scripts/a0_data/tests` | chạy lại | 33 | 0 | 0 | 0 | 33 (S-028) | khớp |
| `packaging/tests` | đầu | 158 | 1 | 0 | 0 | 159 (P-009) | xem dưới |
| `packaging/tests` | chạy lại | 159 | 0 | 0 | 0 | 159 | khớp |
| `.reviews/tools/test_check_scope.py` | đầu | 12 | 0 | 0 | 0 | | |
| `check_contract.py .contracts` | đầu | OK, không có lỗi (21 workflow, 66 điểm giao tiếp, 136 kiểu) | | | | | |

## Các lượt đầu bị đỏ: nguyên nhân là môi trường của phiên, không phải mã

Cả bốn là cách dựng của tôi, không phải lỗi sản phẩm. Mỗi cái chạy lại đúng một lần, cùng lệnh, chỉ sửa môi trường:

1. **bench toàn bộ, 8 failed.** Cây sạch không có `engine\.venv` (venv không vào git); test của bench đòi `engine\.venv` trong cây ("cần engine\.venv", `FileNotFoundError`). Chạy lại với junction `engine\.venv` tạm → 904 passed, 0 failed.
2. **bench `test_installed_packs.py`, 11 failed.** Tôi giải nén zip thành thư mục `<pack_id>-<version>`; test đòi tên thư mục bằng `pack_id` (không có hậu tố phiên bản). Chạy lại với thư mục `E:\LiveTranslate_g11\packs_release_v5_byid` (tên theo `pack_id`) → 18 passed. (Chưa rõ B-021 đặt tên thế nào; nếu cần biết cách chuẩn thì ghi vào plan.)
3. **`punct_survey` và `a0_data`, lỗi thu thập.** Tôi dùng nhầm venv engine, thiếu `soundfile`. Chạy lại với `scripts\survey\.venv` → 133 và 33 passed.
4. **packaging, 1 failed** (`HeadStaging.test_stage_from_head_excludes_tests_and_dev_files`): test chạy `git archive` mà cây sạch không phải kho git ("fatal: not a git repository"). Chạy lại với `GIT_DIR=E:\LiveTranslate\.git` (chỉ đọc, không chép tệp) → 159 passed.

## Đối chiếu với số đã khai

- engine `packs`, ui, `punct_survey`, `a0_data`, packaging, bench `test_installed_packs.py`: khớp số đã khai.
- **bench toàn bộ: lệch cách tách.** Mốc 906 passed + 8 skipped (tổng 914); tôi đo 904 passed + 10 skipped (tổng 914). Tổng bằng nhau; 2 test mà agent tính là chạy thì ở đây bị bỏ qua. Nguyên nhân chưa xác định. Ứng viên: bench `test_installed_packs.py` có test bị bỏ qua khi không đặt `LT_PACKS_DIR` ("got empty parameter set", 2 test), số này phụ thuộc cách đếm. **Chưa kiểm** với số liệu thô của B-021/B-022. Không phát hiện tệp bị `.gitignore` bỏ qua hay chưa commit gây ra việc này.
- ui `node_modules`/`dist`: `npm run build` ghi `ui\dist` vào cây sạch (không vào kho).

## Test bị bỏ qua của engine

**Lượt `packs` (8):**

| Test | Lý do |
|---|---|
| `capture_audio/test_capture_audio_hardware.py:25` | cần micro thật (`LT_HARDWARE_TESTS=1`) |
| `inspect_audio_input/test_inspect_audio_input_hardware.py:14` | cần micro thật (`LT_HARDWARE_TESTS=1`) |
| `e2e/test_e2e_desktop.py:83` | cần `LT_DESKTOP_E2E=1` (mở cửa sổ thật) |
| `e2e/test_replay_sentence_assembly.py:75`, `:85` | cần clip phát triển + gói punct trong `LT_PACKS_DIR` + gói release v4 |
| `recognize_speech/test_real_punct_pack.py:40`, `:51`, `:65` | `LT_PACKS_DIR` không có `punct-horizon-small-1.0.0.zip` |

**Lượt `packs_v5` (11):** 3 test phần cứng/cửa sổ như trên, cộng 8 test `translate_text` (`test_translate_text_real_models.py:91` ×2, `:112` ×2, `:125`, `:136`; `test_translate_text_spm_bytes.py:85` ×2): cần `mt-envit5-1.0.0.zip` trong `LT_PACKS_DIR`.

**Mỗi test chạy ít nhất một lần?** Các test bị bỏ qua ở lượt `packs` do thiếu punct (5 test) đã chạy ở lượt `packs_v5` (không còn trong danh sách bỏ qua). Các test envit5 bị bỏ qua ở `packs_v5` đã chạy ở `packs`. **Bị bỏ qua ở cả hai lượt (3 test):** hai test micro thật và test cửa sổ desktop — cần phần cứng/cửa sổ thật; không phải do gói. Riêng 2 test `e2e/test_replay_sentence_assembly.py` không còn trong danh sách bỏ qua của lượt `packs_v5`, nhưng "cần gói release v4" — **chưa kiểm** liệu chúng thực sự chạy hay lọt qua điều kiện; chỉ biết là không bị skip.

## Lỗi của lượt `packs_v5`: 27 lỗi setup (không phải test đỏ)

Thư mục `packs_v5` chỉ có 4 gói v5 (`asr-de-fastconformer`, `mt-opus-de-en`, `mt-opus-en-de`, `punct-horizon-small`); thiếu `vad-silero-1.0.0.zip`, `asr-en-parakeet`, `asr-vi-zipformer`, `mt-envit5`. 27 test tích hợp/e2e cần gói v1 báo lỗi ở bước setup: 25 × `AssertionError: WindowsPath('E:/LiveTranslate_models/packs_v5/vad-silero-1.0.0.zip')`, 2 × `ERR_NOT_FOUND "archive file not found" ... vad-silero-1.0.0.zip`. Cả 27 đều đạt (passed) ở lượt `packs`. Lượt `packs_v5` như plan định nghĩa không thể xanh hoàn toàn nếu `packs_v5` không đủ gói; đề nghị Orchestrator sửa plan (gộp gói v1 + v5 vào một thư mục, hoặc ghi 27 lỗi này là kỳ vọng).

Tên 27 test: các test `session_start`/`web_session`/`calibration`/`real_translation`/`pack_upload`/`transcript` ở `engine/tests/e2e` và `engine/tests/**/test_real_*` (đầy đủ trong `i001_engine_packs_v5.log`, mục "ERROR at setup of ...").

## Ghim phiên bản hợp đồng

Hợp đồng hiện hành: `api_version: 2.8.0`. Mọi chuỗi ghim phiên bản hợp đồng trong test đều là 2.8.0: `engine/tests/contract/test_contract_config.py:57`, `bench/tests/contract/test_b008_contract.py:14`, `test_b009_contract.py:16`, `test_b015_contract.py:21`, ui `contract_support.ts:141,143`, `frames_conformance.test.ts:15`, `connect_engine/tests/contract_conformance.test.ts:141,143`. Các chuỗi "2.x.y" khác trong test là phiên bản gói hoặc ghi chú ("2.0.0" của gói mẫu, v.v.), không phải ghim hợp đồng.

Ghi chú cũ (không phải ghim, không làm test đỏ; để Orchestrator quyết định): docstring `test_b008/b009/b015_contract.py` dòng 1 ghi "với .contracts 2.4.0"; chú thích ở `ui/src/logic/workflows/connect_engine/services.ts:49` ghi "pinned at 2.3.0".

## Chưa kiểm

- Nguyên nhân lệch tách bench 904 + 10 so với 906 + 8 (tổng khớp 914).
- Hai test `e2e/test_replay_sentence_assembly.py` có thực sự chạy ở lượt `packs_v5` hay không (chỉ biết không bị skip).
- Chưa chạy test engine với thư mục gộp đủ gói v1 + v5 (không có trong plan).
- Test cần phần cứng/cửa sổ/Edge/COMET/engine replay thật (`LT_HARDWARE_TESTS`, `LT_DESKTOP_E2E`, `LT_E2E`, `LT_BENCH_BROWSER_TEST`, `LT_COMET_DIR`, `LT_PACK_ARCHIVES_DIR`) không chạy; bench có 10 test bị bỏ qua vì các lý do này.
- Hai test bench trong `test_installed_packs.py` bị bỏ qua "empty parameter set" ở lượt đầu không đặt `LT_PACKS_DIR` (theo thiết kế).

## Checkpoint

```
session: I-001 (wave 90, G11)  commit: 75fc1e9857479077cc58078a0cb67680289ef9ea
engine:  packs 2767 pass + 8 skip OK; packs_v5 2737 pass + 11 skip + 27 setup-errors (thiếu gói v1 trong packs_v5)
ui:      1714 pass; lint sạch; build OK
bench:   904 pass + 10 skip (rerun; lượt đầu 8 lỗi do thiếu engine\.venv); installed_packs 18 pass (rerun)
scripts: punct 133, a0 33, log_tools 20 (punct/a0 chạy lại, venv survey)
packaging 159 (rerun với GIT_DIR); scope 12; contract checker OK
reruns: 4 (tất cả do môi trường, ghi ở trên); log lượt đầu giữ nguyên
junctions: gỡ bằng rmdir (ui\node_modules, engine\.venv); cây làm việc không đổi
repo: chỉ thêm results/integration/; không add/commit/push
```
