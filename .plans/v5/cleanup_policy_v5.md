# Quy tắc chung cho đợt dọn dẹp toàn kho (đợt 94), soạn 27/11/2026

Đề xuất của chủ dự án ngày 27/11: rà toàn kho và dọn mã chết, log rác, tệp không còn dùng **trước khi gỡ bản cũ và đóng gói lại**. Chủ dự án quyết: **giữ nguyên `results/`**.

## 1. Mục tiêu
Không đổi hành vi của sản phẩm. Kho gọn hơn, ít thứ gây hiểu lầm cho người đọc sau. Bộ cài 5.0.0 dựng lại sau đợt này phải **giống hệt về chức năng** bản P-010.

## 2. Được dọn
| Loại | Ví dụ | Điều kiện |
|---|---|---|
| Mã chết | hàm, lớp, hằng, export, component, khóa i18n, lớp CSS, token không còn ai dùng | Có **bằng chứng** không còn tham chiếu: tìm khắp kho (mã, test, cấu hình, `.spec`, `.iss`, chuỗi tên động). Ghi lệnh tìm và kết quả |
| Mã bị chú thích bỏ | khối mã nằm trong chú thích | Không phải ví dụ có chủ đích trong tài liệu |
| Log gỡ lỗi trong mã | `print(...)`, `console.log(...)` dùng để thử; ghi log tạm | Không phải nhật ký sự kiện thuộc hợp đồng, không phải đầu ra có chủ đích của CLI |
| Chú thích sai sự thật | chú thích nhắc phiên bản hợp đồng cũ, cờ "mặc định false", việc "sẽ làm" đã làm xong | Sửa cho đúng hiện trạng, hoặc bỏ |
| Tệp thừa trong vùng của layer | `*.bak`, `*.orig`, bản sao tạm, script thử bỏ quên, thư mục rỗng | Không có báo cáo nào trong `results/` hay `.reviews/` dẫn tới tệp đó |
| Phụ thuộc thừa | thư viện có trong `requirements*.txt` hay `package.json` mà không còn import | Chỉ **báo**. Làn chủ `requirements` mới được sửa, và đổi phụ thuộc ngay trước khi đóng gói phải được Orchestrator duyệt |

## 3. Không được dọn
- **`results/`**, mọi tệp: chủ dự án quyết giữ nguyên.
- `.contracts/`, `.plans/`, `.reviews/`, `.docs/`, `.claude/`, `CLAUDE.md`: của Orchestrator và chủ dự án.
- **Công cụ đo** có báo cáo dẫn tới. Ví dụ `engine/tests/spikes/e030_measure.py`, các script trong `scripts/` mà một báo cáo `results/**` nhắc tên. Đây là đường chạy lại số đo.
- **Test.** Không xóa test, trừ test chỉ kiểm mã chết vừa xóa; mỗi test xóa phải ghi rõ tên và lý do. Không nới kỳ vọng.
- **Nhật ký sự kiện** và mọi hành vi mà hợp đồng khai.
- Bất cứ thứ gì đang **ẩn mà có chủ đích**: trang Gói ẩn, cờ `sentence_assembly`, cờ bật/tắt V2.

## 4. Cách làm, mọi làn như nhau
1. **Kiểm kê trước khi sửa.** Liệt kê ứng viên vào bảng gồm: đường dẫn, loại, bằng chứng (lệnh tìm, số chỗ tham chiếu), đề xuất (xóa, sửa, giữ, kèm lý do).
2. **Mốc test trước khi sửa:** chạy bộ test của layer một lần, ghi số.
3. **Sửa theo lô nhỏ**, mỗi lô một loại. Sau mỗi lô chạy test của layer một lần.
4. **Kiểm cuối, sau lần sửa cuối:** chạy bộ test đầy đủ của layer ×3, cộng lint và build nếu layer có. Log cuối phải mới hơn mọi tệp đã sửa.
5. **Số test** chỉ được giảm đúng bằng số test của mã chết đã xóa, và phải liệt kê từng test.
6. **Không đổi hành vi.** Có nghi ngờ thì **giữ** và ghi vào bảng là "giữ, nghi ngờ".

## 4b. Rà khung (bổ sung theo đề xuất của chủ dự án, 27/11/2026)

Ngoài phần dọn ở mục 2, mỗi làn **rà và lập bảng** các điểm dưới đây. Cột "Áp cho" cho biết làn nào phải rà. engine, ui, bench là layer WCA/iWCA; scripts và packaging nằm ngoài layer nên chỉ rà phần vệ sinh chung.

**Đọc skill trước khi rà:** `wca-implementation` (`00`–`08`, nhất là `07` checkpoint và `08` vận hành) cho engine và bench; `iwca-implementation` cho ui.

| # | Điểm rà | Áp cho | Cách kiểm |
|---|---|---|---|
| K1 | **Kiến trúc WCA:** Main chỉ ráp nối, không chứa logic nghiệp vụ; mỗi workflow đủ năm lớp (Configs, Entities, Adapters, Services, Routers) đúng vai; **workflow không import mã nội bộ của workflow khác**, chỉ gọi qua Routers đã khai | engine, bench | Tìm import chéo giữa `workflows/<a>/` và `workflows/<b>/`; đối chiếu với skill |
| K2 | **Kiến trúc iWCA:** ba phân khu `logic`, `kit`, `screens` cùng Main; `kit` không import `logic`; `screens` không gọi engine trực tiếp; giao tiếp engine chỉ qua `logic/workflows/*` | ui | Tìm import theo hướng cấm. **Logic nằm trong `screens` (N7) đã được chủ dự án chấp nhận là nợ:** chỉ liệt kê, không chuyển |
| K3 | **Khối checkpoint:** đúng khuôn skill `07`; đặt **đầu `services.py`** của mỗi workflow (engine, bench) hoặc đúng chỗ iWCA quy định (ui); nội dung **khớp hiện trạng**: hợp đồng **2.8.0**, các phiên đã làm tới U-023/E-031/B-022b, trạng thái thật. Workflow nào thiếu checkpoint thì ghi rõ | engine, ui, bench | Đọc từng khối; so với hợp đồng và báo cáo gần nhất |
| K4 | **Hợp đồng:** điểm giao tiếp và kiểu mà layer cung cấp hoặc tiêu thụ có đúng như hợp đồng; **không gửi trường thừa** (quy ước 4); bản sao `shared_values` khớp nguyên văn; mã lỗi dùng đều có trong hợp đồng | engine, ui, bench | Test hợp đồng hiện có phải xanh; tìm thêm chỗ test chưa phủ |
| K5 | **Configs:** mọi con số có tên (quy ước 2); khóa trong `configs.toml` hay `engine.toml` mà mã không đọc; khóa mã đọc mà tệp không có; cấu hình đọc ở Main rồi chuyển xuống qua Configs | engine, ui, bench | Đối chiếu khóa và chỗ đọc |
| K6 | **Ngôn ngữ là dữ liệu** (quy ước 5, điều cấm 13): không có nhánh xử lý viết cứng `"vi"`, `"en"`, `"ru"`, `"de"` hay theo một tình huống ứng dụng | engine, ui, bench, packaging | Tìm chuỗi mã ngôn ngữ trong mã; mỗi chỗ ghi là dữ liệu, test hay vi phạm |
| K7 | **Riêng tư** (quy ước 6): chế độ bình thường không ghi âm thanh hay chữ nhận dạng/bản dịch ra đĩa hoặc nhật ký; chỉ `replay` có `log_text` | engine | Tìm mọi đường ghi tệp và ghi log có chữ |
| K8 | **An ninh cục bộ** (quy ước 13): mọi route HTTP/WS kiểm token, Host, Origin ở Routers; chỉ bind `127.0.0.1` | engine | Liệt kê route và chỗ kiểm |
| K9 | **ui:** không dùng localStorage (quy ước 12, token để trong sessionStorage); **khóa i18n đủ ở cả `texts_en` và `texts_vi`**; không còn màu viết cứng ngoài token | ui | Test hiện có cộng tìm thêm |
| K10 | **Test:** mỗi test bị bỏ qua có lý do còn đúng; không có test trùng lặp hay test không bao giờ chạy mà không ghi lý do; tên và chú thích test không nhắc phiên bản cũ sai sự thật | mọi làn | Danh sách bỏ qua lấy từ `-rs`, hoặc từ báo cáo của vitest |
| K11 | **Tài liệu trong layer** (`README_dev.md`, `README`): lệnh chạy test, biến môi trường (`LT_PACKS_DIR` gộp v1 + v5, `LT_MODELS_DIR`, `LT_E2E`…), vị trí venv đúng hiện trạng. I-001 đã phải tự dò vị trí venv | mọi làn | Làm theo README trên máy thật một lần |
| K12 | **Mã hóa tệp:** tệp cấu hình TOML, JSON, YAML không có BOM; kiểu xuống dòng nhất quán theo `.gitattributes` (bài học ngày 26/11: BOM làm `tomllib` hỏng) | mọi làn | Quét byte đầu tệp |

**Xử lý kết quả rà:**
- Vi phạm **nhỏ, máy móc, không đổi hành vi** (chú thích sai, checkpoint lỗi thời, khóa cấu hình thừa, README sai, BOM): **sửa** trong phiên, ghi vào bảng.
- Vi phạm **cần đổi cấu trúc hoặc hành vi** (import chéo workflow, route thiếu kiểm, ghi chữ ra đĩa, nhánh theo ngôn ngữ): **không tự sửa**. Ghi mức độ và đề xuất; Orchestrator quyết có mở phiên sửa trước khi đóng gói hay không. **Vi phạm K7, K8 thì dừng và báo ngay.**
- Không có vi phạm thì vẫn ghi "đã rà, không thấy", kèm cách đã rà.

## 5. Giao, mọi làn như nhau
Mỗi làn viết `results/<layer>/<mã>_report.md`, gồm:
- bảng kiểm kê;
- **bảng rà khung K1–K12**, mỗi điểm: áp cho làn này hay không, cách rà, kết quả, đã sửa hay đề xuất;
- bảng đã làm;
- danh sách test bị xóa (nếu có);
- mốc test và số test cuối;
- mtime;
- mục **chưa kiểm**;
- khối checkpoint.

Không `git add/commit/push`, không `git worktree`, không ghi đè log, không xóa bất cứ gì trong `results/`.
