# Báo cáo P-006 — bộ cài 4.0.0 (thêm tiếng Nga)

**Kết luận:** bộ cài 4.0.0 dựng đạt từ cây sạch `c40092c`, 1629,0 MB (≤ 1,8 GB), 7 gói; smoke app PASSED, smoke installer 3/3 PASSED sau khi sửa `EXPECTED_PACKS`; dịch thử 5 hướng và cài đè từ 3.0.0 đạt. Lần smoke installer đầu tiên FAILED (ba tệp gỡ), **chưa giải thích được nguyên nhân** và không tái hiện ở ba lần sau (xem mục riêng).

## Bộ gói phát hành (`E:\LiveTranslate_models\packs_release_v4\`, tổng 1 575 970 491 B)
| Gói | SHA-256 | Đối chiếu |
|---|---|---|
| `vad-silero-1.0.0` | `7ce8f6f8314f903d9e72073c405f3dca9ef76566124f3a4095bc4934d3307e82` | trùng bộ cài 3.0.0 (index.jsonl) |
| `asr-vi-zipformer-1.0.0` | `67ec3717e17ae7c44ff50d6e2a765e7d6ec7e0a5686c57aacacd223dd41dd245` | trùng bộ cài 3.0.0 |
| `asr-en-parakeet-1.0.0` (từ `packs_v3`) | `4eb1210eaff53f7f649d31c1b45791f9cd500b25d4b30be42de0a80fe5c16c8e` | `4EB1210E…` như plan |
| `mt-envit5-1.1.0` | `12016a8324d5cf992c2c2f8743c40de5e512ca95a6144b8a38ce2101ccfb7ce2` | trùng bộ cài 3.0.0 |
| `asr-ru-vosk-1.0.0` | `99236127dcec4af0fdfd47e8425eb103274cfba6cabe2bb8f1300411fa53b500` | `results/bench/b014_report.md` |
| `mt-opus-en-ru-1.0.0` | `cbfadad82d23ca70069f603e6a31b92e7bd510d1744b3fe54bc2bd24cd41381d` | b014_report |
| `mt-opus-ru-en-1.0.0` | `c426a289774d8ba155e8662779bc9452a09aeca9c736417fdc30fe39d7ba72d9` | b014_report |

## Thay đổi
- `packaging/installer_logic.py`: `REQUIRED_LANGUAGES = ("vi","en","ru")` (hằng có tên, ghi chú lý do), `PIVOT_LANGUAGE = "en"`; mỗi cặp phải tới được trực tiếp hoặc qua tiếng Anh một lần.
- `packaging/build_installer.py`: `--packs-dir` mặc định `packs_release_v4`. Không có ngưỡng kích thước trong code nên không thêm.
- `packaging/build_portable.py`: bỏ `engine/engine.py` khỏi `EXCLUDED_FILES` (R5-018; mục này nằm ở đây chứ không ở `build_installer.py`).
- `packaging/installer/LiveTranslate.iss`: chuỗi chào nêu Vietnamese, English, Russian và ngoại lệ WebView2 (R5-002).
- `engine/configs/engine.toml`: `app_version = "4.0.0"`. Không test nào ghim 3.0.0.
- `packaging/tests/test_installer_logic.py`: bộ đủ 7 gói; thiếu asr ru; thiếu `mt-opus-ru-en`; vi↔ru chỉ qua tiếng Anh; hai bản `asr-en-parakeet`.
- `packaging/smoke_installer.py` (sau khi dựng; không nằm trong bộ cài): `EXPECTED_PACKS` 4 → 7 gói của `packs_release_v4` (giả định lỗi thời, gây FAIL dòng 475 và 486); đổi chữ "four packs" trong nhãn một phép kiểm. Không đổi hay nới phép kiểm nào; yêu cầu "đúng một tệp gỡ" giữ nguyên.

## Bộ cài
`E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe`, 1 629 007 289 B (1629,0 MB), SHA-256 `743dd35e0897d86c7c8ffc69e698e29edda4d8e3d59232a32f70708d6dfca168` (tự tính lại: khớp). Dựng 233 s bằng `build_installer.py --release --packs-dir …\packs_release_v4 --out …\p002`; nhật ký `p006_build.txt`.
`BUILD_INFO`: `app_version=4.0.0`, `dirty_tree=false`, `source_mode=worktree`, `git_head=c40092c77e91…`, `ui_dist` = `npm run build` (node_modules khớp lock), 7 gói, ISCC 7 (Inno Setup 7.1.1), PyInstaller 6.22.3, VC++ DLL thống nhất từ System32 v14.52.37025.0, `THIRD_PARTY_NOTICES`: 32 pip, 3 npm, 7 gói, 0 chưa tra được; kiểm sạch: 0 torch/whisper/cuda.

## Smoke
- **app:** PASSED, 0 FAIL (`p006_smoke_app.txt`).
- **installer lần 1 (FAILED, 18 FAIL)** `p006_smoke_installer_1.txt`, bằng chứng `p006_smoke1_evidence/`: ngay sau lần cài đầu có ba tệp gỡ (`unins000/001` mỗi tệp `.dat` 0 B, tạo 18:59:22 và 18:59:48, trước dòng đầu của `setup1.log` 19:00:19; `unins002` là bản cài thật). Thư mục đã sạch trước đó (`before: app_dir exists=False`), smoke gọi bộ cài đúng một lần. Lần cài đầu mất 120 s. Hai FAIL khác do `EXPECTED_PACKS`.
- **installer ×3 sau sửa `EXPECTED_PACKS`, cùng exe `c40092c`:** **3/3 PASSED**, 0 FAIL (`p006_smoke_installer_{1,2,3}.txt`; các tệp này ghi đè tên cũ, bằng chứng lần FAIL nằm ở `p006_smoke1_evidence/`). Dòng "installed: uninstaller present (exactly one)" OK cả ba lần; lần cài đầu 55 s, 40 s, 54 s.
- **Bằng chứng môi trường** (`p006_env_{1,2,3}.txt`): `Get-MpThreatDetection` rỗng, không sự kiện Defender/Operational, không lỗi Application log liên quan `LiveTranslate-Setup`/`.tmp` trong cả ba lần.
- **Nguyên nhân lần 1: không xác định.** Hai lần Setup dở (`.dat` rỗng) không có nhật ký riêng; không có chứng cứ Defender; lần 1 chậm gấp đôi (120 s) và là lần đầu chạy exe mới. Không tái hiện ở 3 lần sau. Theo điều kiện đã thống nhất (cả ba lần đều một tệp gỡ và PASSED) không coi là lỗi bộ cài, nhưng **chưa kiểm** lại ở lần chạy đầu của một bộ cài mới khác.

## Dịch thử qua bản cài mới (`p006_translate_check.txt`, `engine.exe --mode cli translate-text`)
Bản cài mới vào thư mục thử, 7 gói đủ (đúng phiên bản trong bảng trên), `app_version` 4.0.0. Câu vi từ bộ phát triển `b010-dev-vi` (`t1-01-4`, `t1-17-3`); câu en/ru lấy từ FLORES-200 devtest dòng 24 và 149 (0-based; không dùng bộ kiểm tra).
- **vi→en** (`mt-envit5`): "Năm hạng mục còn lại đều liên quan đến cổng thanh toán." → "The other five categories are all related to **payment gateway**." ; "Vậy là kịp trước hạn đóng băng mã nguồn vào thứ Năm." → "That's before **code freeze** on Thursday." Thuật ngữ v3 áp.
- **vi→ru** (qua tiếng Anh, `pack_ids=['mt-envit5','mt-opus-en-ru']`): "…cổng thanh toán." → "Остальные пять категорий связаны с **платежным шлюзом**." ; "…đóng băng mã nguồn…" → "Это до того, как **код заморозят** в четверг." Chữ Kirin. Chặng tiếng Anh không in ra riêng nên chỉ suy ra thuật ngữ áp ở chặng đầu từ hai gói dùng và từ dạng "платежный шлюз" (payment gateway); câu thứ hai ("code freeze") dịch thành "код заморозят" chứ không giữ nguyên cụm, nên bằng chứng cho thuật ngữ ở câu này yếu.
- **en→vi** (`mt-envit5`): "Late on Sunday, the United States President…" → "Cuối ngày Chủ nhật, Tổng thống Hoa Kỳ Donald Trump, …"; "Efforts to search for the crash site…" → "Những nỗ lực tìm kiếm địa điểm rơi đang gặp phải thời tiết xấu và địa hình khắc nghiệt."
- **en→ru** (`mt-opus-en-ru`): → "В воскресенье поздно вечером президент США Дональд Трамп в заявлении…"; "Усилия по поиску места крушения встречают плохая погода и суровая местность." (câu sau sai ngữ pháp nhẹ: "встречают плохая погода"; đầu ra có chữ Kirin, đúng tiêu chí).
- **ru→en** (`mt-opus-ru-en`): "Late on Sunday, US President Donald Trump said through a spokesman…"; "Attempts to search for the crash site are met with bad weather and difficult terrain."
- Gỡ xong: không còn mục gỡ.

## Cài đè từ 3.0.0 (`p006_overinstall.txt`, script `p006_item11_script.py`)
Cài 3.0.0 (`5ab7fc9`) vào thư mục thử với `/DataRoot` thử (4 gói, không có gói Nga), cài đè 4.0.0 silent: **TOTAL FAIL: 0**, 26 dòng OK. Một khóa gỡ, `DisplayVersion=4.0.0`, đúng một `unins*.exe`, `app_version` 4.0.0, đủ 7 gói đúng phiên bản (3 gói Nga nhập mới, 4 gói cũ "skipped"), tệp người dùng còn, app chạy (cửa sổ hiện, GET / 200, /settings 401, WM_CLOSE thoát 0, không tiến trình mồ côi), en→ru dịch qua `mt-opus-en-ru` ra chữ Kirin, gỡ xong không còn mục nào. Script tạm nằm trong `results/packaging/` (`p006_item10_script.py`, `p006_item11_script.py`); không vào `packaging/`, chưa có test.

## unittest
`py -3.11 -m unittest discover packaging\tests` ×3 (việc 6, trước dựng): 135 OK ×3 (`p006_unittest_{1,2,3}.txt`). Chạy lại ×3 sau sửa `smoke_installer.py`: 135 OK ×3 (`p006_unittest_after_smokefix_{1,2,3}.txt`).

## check_scope
`check_scope.py --lanes-file .plans\lanes\wave56.toml check`: `ok=false`; P-006 18 tệp; **4 tệp ngoài làn**: `results/packaging/p006_smoke1_evidence/{setup1.log,setup2.log,setup3.log,unins_listing.txt}` (mẫu `results/packaging/p006_*` của làn không khớp tệp nằm trong thư mục con; thư mục do chủ dự án chỉ định). Không vi phạm cấm, không tệp mơ hồ. Cần Orchestrator xử lý (mở rộng `allow` hoặc chấp nhận). Nhật ký: `p006_check_scope.txt`.

## Chưa kiểm
- Nguyên nhân lần smoke installer đầu tiên ra ba tệp gỡ (xem trên); chưa thử lại với một bộ cài mới khác.
- Máy yếu (ITM) và máy sạch thiếu WebView2; đọc cửa sổ cài/gỡ bằng mắt (chỉ chạy silent); cài đè từ 1.0.0 / 2.0.0; bộ cài chưa ký số.
- Thuật ngữ ở chặng tiếng Anh của vi→ru chỉ suy ra từ bản dịch cuối (chặng giữa không in ra).
- `build_installer.py` đã chạy `npm run build` nên `ui/dist` được dựng lại lần này, nhưng chưa đối chiếu bằng băm với nguồn.
- Phần smoke đã sửa (`smoke_installer.py`) và các tệp `results/packaging/p006_*` mới chưa commit.
