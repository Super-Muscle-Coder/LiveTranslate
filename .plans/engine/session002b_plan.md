# Plan phiên 002b — engine (E-002b: sửa F1-F2 của audit E-002, khóa các phép cắn sống sót)

Mã trong roadmap: E-002b · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: audit E-002 (`audit_engine_session002.md`, F1-F2 và mục 4), audit E-003 (`audit_engine_session003.md` mục 4, 8), hợp đồng `data_schema` 1.0.0 / `api_contract` 1.0.0 (approved, locked), `data_schema.yaml` mandatory_rules dòng 84 (zip một thư mục gốc).

## Bối cảnh và phạm vi

E-002 và E-003 xong 23/10. Audit: E-003 Đạt; E-002 Đạt có điều kiện vì hai lỗi đã tái hiện. Phiên này **chạy một mình** (không song song; dùng khung bản 1, không có mục làn). Năm việc, theo thứ tự:

1. **F1** — gói đã gỡ sống lại sau khi khởi động lại.
2. **F2** — zip có mục thư mục bị từ chối (lỗi của plan D6, không phải của agent E-002).
3. Test khóa các phép cắn sống sót của `manage_packs` (symlink, trùng tên không phân biệt hoa/thường).
4. Test khóa việc xả hàng đợi khi mất thiết bị ở `capture_audio` (chỉ test, không sửa mã).
5. Ghi lại vào `README_dev.md` và checkpoint.

Ngoài phạm vi: ráp Router vào Main (E-004/E-006), 409 của `remove_pack`, chọn gói theo mức máy, `engine.pyproj`.

## Phạm vi ghi

**Được ghi:** `engine/workflows/manage_packs/**`, `engine/tests/manage_packs/**`, `engine/tests/contract/test_manage_packs*.py`, `engine/tests/capture_audio/**` (**chỉ thêm test**), `engine/README_dev.md`.
**Chỉ đọc:** mọi nơi khác, đặc biệt `engine/workflows/capture_audio/**` (mã; nếu test mới ở Việc 4 đỏ trên mã thật → dừng và báo, không sửa mã), `engine/main.py`, `engine/requirements*.txt`, `engine/engine.pyproj`.

## Ràng buộc

Điều cấm 1-13 của CLAUDE.md mục 6 áp dụng nguyên văn. Không `git add/commit/push`. Không bịa trường, mã lỗi, nhãn: mọi lỗi nhập gói vẫn là `ERR_PACK_INVALID` (422 theo hợp đồng), không thêm mã mới. Không sửa test cũ để cho qua (điều cấm 11); test cũ nào khẳng định hành vi sai (ví dụ "mục thư mục bị từ chối") phải đổi **có ghi vào báo cáo** và nêu lý do.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 5, 6). 2. `.plans/engine/session002_plan.md` (D1-D6, D13) — **chú ý D4 trong bản trên đĩa đã được sửa 23/10: theo bản mới**. 3. `.reviews/audits/engine/audit_engine_session002.md` mục 4-5 và `audit_engine_session003.md` mục 4. 4. `.claude/skills/wca-implementation/` (`SKILL.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`). 5. `.contracts/data_schema.yaml` dòng 84 và mô tả `pack_manifest`. 6. Mã: `manage_packs/services.py` (`remove_pack`, `_clean_staging`, `_check_entries`, `_extract`), `tests/manage_packs/mp_support.py`.

Ghi: nếu bạn đã đọc audit mà chưa chạy được ba phép tái hiện (Việc 1, 2), **tự dựng lại lỗi bằng test đỏ trước, rồi mới sửa**.

## Việc cần làm

### Việc 1 — F1: gói đã gỡ không được sống lại

**Lỗi:** `remove_pack` đổi tên thư mục gói sang `.staging\<pack_id>.<uuid>.old` rồi xóa. Hậu tố `.old` cũng dùng cho bản cũ khi nhập thay thế. Nếu bước xóa lỗi (antivirus giữ handle trên Windows), lần khởi tạo sau thấy `.old` mồ côi và khôi phục gói đã gỡ.

**Sửa (đã chốt, không hỏi):**
- Gỡ dùng hậu tố riêng, tên trong configs: `removed_suffix = ".removed"`. `.old` chỉ còn nghĩa "bản cũ chờ thay" của nhập thay thế.
- `_clean_staging`: mọi mục `*.removed` **luôn xóa**, không bao giờ khôi phục. Mục `.old` giữ luật D5 (khôi phục nếu `<pack_id>` không tồn tại).
- Xóa `.removed` thất bại (khi gỡ hoặc khi dọn): không ném lỗi ra ngoài; `remove_pack` vẫn trả 200 `None` (gói đã mất khỏi danh sách và khỏi `resolve_route`); ghi một cảnh báo stderr cho mỗi lỗi; thử lại lần khởi tạo sau.
- Đổi tên sang `.removed` lỗi: gói còn nguyên, trả `(500, ERR_INTERNAL)`, không mất gói.
- `list_packs` / `_refresh` không bao giờ thấy nội dung `.staging`.

**Test (đỏ trước khi sửa):** (a) `remove_tree` giả lập lỗi, tạo `ManagePacksService` mới trên cùng thư mục → gói **không** có lại, `list_packs` không có, thư mục `.removed` bị dọn khi lần khởi tạo xóa được; (b) `remove_tree` vẫn lỗi ở lần khởi tạo sau → khởi tạo không ném, gói vẫn gỡ; (c) đổi tên lỗi → gói còn nguyên, 500; (d) nhập thay thế bị ngắt giữa chừng (`.old` mồ côi, `<pack_id>` không tồn tại) vẫn khôi phục như D5 — chống sửa quá tay.

### Việc 2 — F2: chấp nhận mục thư mục trong zip

**Lỗi:** `_check_entries` ném `archive has a directory entry` cho mọi mục kết thúc bằng `/`. Zip thật (Explorer, 7-Zip, `zip -r`, PowerShell `Compress-Archive`) có mục thư mục.

**Sửa (đã chốt):**
- Mục thư mục (tên kết thúc `/`, `file_size == 0`, không mã hóa, không symlink) **được bỏ qua khi tính tập tệp** và **không bao giờ được tạo trên đĩa** (thư mục cha tạo khi ghi tệp).
- Vẫn kiểm bằng cùng luật D6: tên (bỏ `/` cuối) qua `check_relative_path`; nằm dưới đúng một thư mục gốc `<pack_id>-<version>/` (mục `root/` chính nó hợp lệ); tính vào `max_entries`; trùng tên không phân biệt hoa/thường tính cả với tệp (`a` và `a/` trùng → `ERR_PACK_INVALID`).
- Từ chối: mục thư mục có dữ liệu (`file_size > 0`), mã hóa, symlink; mục thư mục nằm ngoài thư mục gốc; mục thư mục có `..`.
- `__MACOSX/`, `.DS_Store`, `Thumbs.db` **không** được miễn trừ: vẫn bị từ chối (thư mục gốc thứ hai / tệp thừa). Ghi rõ trong `README_dev.md`.

**Test:** mở rộng `mp_support.make_pack` bằng đối số `dir_entries` (mặc định `False` để test cũ nguyên văn): (a) zip có `root/`, `root/sub/` → nhập được, kết quả giống zip không có mục thư mục (cùng `files_verified`); (b) mục `root/empty/` (thư mục rỗng) → không được tạo trên đĩa; (c) mục thư mục nằm ngoài gốc, có `..`, có dữ liệu, mã hóa, trùng tên với tệp → `ERR_PACK_INVALID`; (d) `max_entries` tính cả mục thư mục; (e) chạy qua `engine import-pack --archive_path` thật (tiến trình con) với zip có mục thư mục → exit 0.

### Việc 3 — Khóa các phép cắn sống sót của manage_packs

Hai phép cắn không bị bắt ở audit:
- Bỏ kiểm symlink (`entry.is_symlink`): thêm test dựng entry có `external_attr = 0o120777 << 16` → `ERR_PACK_INVALID`; kiểm cả mục thư mục symlink.
- Bỏ so trùng tên không phân biệt hoa/thường: thêm hai test — (a) hai **mục zip** `root/Model.bin` và `root/model.BIN` → từ chối ở bước kiểm mục; (b) kiểm trực tiếp `ManifestValidator` với `files` có `a.bin` và `A.bin` → từ chối (gọi validator thẳng, không qua zip, để không bị lớp kiểm khác che).

Không cần test cho phép "pivot khi source==pivot": đã phân tích là gần tương đương (`pivotable=False`), chấp nhận.

### Việc 4 — Khóa việc xả hàng đợi khi mất thiết bị (capture_audio, chỉ test)

Phép cắn "không xả hàng đợi khi mất thiết bị" (`_on_device_lost`) sống sót. Thêm test vào `engine/tests/capture_audio/` (dùng backend giả có sẵn): đẩy khối cũ vào hàng đợi, giả lập mất thiết bị, mở lại thành công; khẳng định **không khối cũ nào được gửi sau khi mở lại**, `seq` liên tục theo luật C10 hiện hành và `mic_lost` rồi `mic_recovered` đúng thứ tự. Test phải **đỏ** khi tự tay bỏ vòng xả trong `_on_device_lost` (phép cắn tạm, khôi phục ngay, **không commit sự thay đổi mã đó** — mã `capture_audio` là chỉ đọc; làm phép cắn trên bản sao thư mục tạm ngoài kho hoặc hoàn nguyên và dán hash trước/sau). Nếu test xanh trên mã thật nhưng phép cắn vẫn không bị bắt → báo, đừng sửa mã.

### Việc 5 — Tài liệu và checkpoint

- `README_dev.md`: sửa mục cấu trúc zip (mục thư mục được phép; `__MACOSX` không), thêm dòng về `.removed`.
- Khối checkpoint ở đầu `manage_packs/services.py`: cập nhật `last_updated_by: coding-agent@<ngày từ đồng hồ máy bằng lệnh>#002`, ghi F1, F2 và quyết định về `.removed` / mục thư mục vào NOTES. Không tạo khối mới.

## Điểm dễ sai

- Sửa F2 bằng cách bỏ hẳn kiểm mục thư mục → mở lại zip-slip (`root/../x/`). Phải qua `check_relative_path`.
- Sửa F1 bằng cách xóa mọi `.old` khi khởi tạo → mất khả năng khôi phục nhập thay thế bị ngắt (D5). Test (d) của Việc 1 khóa lại.
- Test dùng `monkeypatch` thay `remove_tree` ở **mô-đun adapters** hay ở **services** tùy chỗ gọi; kiểm chỗ gọi thật, nếu không mô phỏng lỗi sai chỗ và test xanh giả.
- Đổi tên thư mục trên Windows có thể thất bại khi antivirus giữ handle: test chỉ giả lập lỗi, chưa thử với antivirus thật — ghi vào báo cáo "chưa kiểm".
- Đừng sửa test cũ cho qua; test nào đổi phải nằm trong báo cáo.

## Dừng và báo khi

- Cần sửa tệp ngoài "Được ghi" (đặc biệt mã `capture_audio`, `main.py`, hợp đồng).
- Việc 4: test mới đỏ trên mã thật (nghĩa là lỗi thật ở `capture_audio`).
- Hợp đồng thiếu chỗ để làm Việc 1-2 mà không thêm mã lỗi hay trường.

## Tiêu chí hoàn tất

1. Mỗi test mới của Việc 1-4 **đỏ trước khi sửa/khóa, xanh sau** (dán đầu ra thật; Việc 3-4 là test khóa nên chỉ cần phép cắn bị bắt).
2. Cả bộ `engine\.venv\Scripts\python -m pytest engine\tests -q`, chạy **3 lần**, xanh; tổng ≥ 408 passed + 2 skipped + số test mới (dán số thật).
3. Phép cắn tự làm và dán kết quả: hoàn nguyên F1 (dùng `.old` cho gỡ) → đỏ; hoàn nguyên F2 → đỏ; bỏ kiểm symlink → đỏ; bỏ casefold ở kiểm mục → đỏ; bỏ casefold ở `ManifestValidator` → đỏ; bỏ vòng xả hàng đợi (bản sao) → đỏ.
4. `rg` import chéo workflow ở `manage_packs`: rỗng. `rg "\"vi\"|\"en\"|envit5|parakeet|zipformer" engine\workflows\manage_packs`: chỉ `configs.toml`.
5. `import-pack` thật bằng tiến trình con với zip **có** mục thư mục: exit 0, một dòng JSON ở stdout.
6. `git status --short` chỉ hiện tệp trong "Được ghi".

## Báo cáo

Kết luận một dòng; kết quả theo từng việc kèm lệnh và đầu ra dán nguyên văn; danh sách tệp tạo/sửa/xóa; bảng phép cắn; test cũ đã đổi (nếu có) và lý do; điều chưa kiểm (antivirus thật, mất micro thật). Báo cáo là lời khai: Orchestrator sẽ tự chạy lại.
