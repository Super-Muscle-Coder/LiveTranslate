# Plan phiên 032: ui, TRÊN MÁY (U-025: trả N7 về đúng iWCA; dọn nợ tài liệu ui)

Mã: U-025 (v5, đợt 96) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn U-025 (`.plans/lanes/wave96.toml`; bốn làn song song: U-025, B-024, P-013, S-031).

**Không cần máy yên**, nhưng **không chạy test engine** và **không mở app đã cài** trong lúc làm (bài học wave 94). Mọi quy tắc trong `.plans/v5/cleanup_policy_v5.md` áp cho phiên này. Danh sách nợ: `.plans/v5/debt_5_0_final.md`, các mục D1–D5.

## Đọc trước

- `CLAUDE.md`
- `.plans/v5/cleanup_policy_v5.md`
- `.plans/v5/debt_5_0_final.md`
- skill `iwca-implementation`, **đọc kỹ** cách screens nhận logic từ Main qua Routers
- `ui/scripts/check_deps.mjs`, chú ý R1, R2, R8: screens chỉ được import **kiểu** từ `logic/workflows/*/routers`
- `results/ui/u024_report.md`, các báo cáo `u019b`…`u023`, `results/integration/i001_report.md` dòng 75

## Mốc

`npm test -- --run` cho **1721 passed** (chủ dự án chạy lại lúc 13:14, 27/11). `lint`, `lint:style`, `lint:deps`, `build` đều exit 0. Không cần chạy lại mốc. Nếu lần chạy đầu của phiên khác 1721, dừng và báo.

## Việc

### 1. D1 (N7): logic trong `screens/pages/session/`

- **Phân loại** từng tệp:

  | Tệp | Nội dung | Hướng đề xuất |
  |---|---|---|
  | `mic_access.ts` | 128 dòng; reducer các sự kiện micro thành `MicFacts`; suy ra `MicIssue` từ `ProbeView`/`SessionView` của `choose_session` | Logic của `choose_session` |
  | `session_clock.ts` | 27 dòng; lấy giờ bắt đầu từ `session_id`, định dạng thời gian đã trôi | Logic (`choose_session` hoặc `logic/shared`) |
  | `record_state.ts` | 22 dòng; ánh xạ `SessionView` + `SubtitleBoardView` sang `RecordState` của **kit** | Là ánh xạ sang kiểu kit, mà logic không được import kit (R1), nên **đúng chỗ ở screens**. Giữ nguyên, ghi lý do. Chỉ chuyển nếu tách được phần logic không dính kiểu kit mà không làm mã rối thêm |

- **Chuyển** những tệp đã phân loại là logic theo đúng skill iWCA:
  - mã vào lớp đúng của workflow (Entities hoặc Services);
  - screens gọi qua Routers mà Main đã ráp và truyền xuống, không gọi thẳng hàm (R8);
  - `lint:deps` phải xanh.
- **Test:** giữ nguyên **kỳ vọng**. Được đổi đường dẫn import và chuyển tệp test về cạnh mã mới. Không xóa test nào. Đếm số test trước và sau: phải bằng nhau, hoặc nhiều hơn nếu thêm test router.
- **Không đổi hành vi:** chuỗi hiển thị, thời điểm và thứ tự sự kiện giữ nguyên. Tự kiểm bằng `u006d.test.tsx`, `session_clock.test.ts` và bộ test trang phiên.
- **Dừng và báo**, kèm phương án, nếu một trong các điều sau xảy ra:
  - việc chuyển buộc đổi chữ ký Router công khai của workflow khác, hoặc đổi Main nhiều hơn phần ráp thêm Router;
  - phải sửa hơn khoảng 15 tệp ngoài ba tệp này và test của chúng;
  - có test phải đổi kỳ vọng mới xanh.

### 2. D2: khối checkpoint `kit/index.ts` và `main.tsx`

Thêm mục EXP hoặc NOTES cho U-019A, U-019B, U-020, U-021, U-022, U-023. Mỗi mục 1–3 dòng: việc đã làm, quyết định của chủ dự án (lapis `#2f6db5`, bỏ vàng, bỏ thanh trái, tự quét gói), và test giữ quyết định đó. Lấy từ báo cáo, không bịa. Nếu D1 đổi Main thì ghi thêm vào checkpoint của Main.

### 3. D3 và D5: chú thích sai phiên bản và checkpoint 9 workflow

- Sửa `logic/workflows/connect_engine/services.ts:49` "pinned at 2.3.0" thành 2.8.0. Tìm thêm các câu tương tự: `grep -rn "pinned at\|hợp đồng [0-9]\.\|contract [0-9]\." ui/src`.
- Đọc khối checkpoint của 9 workflow trong `logic/workflows/`. Đối chiếu với hợp đồng 2.8.0 (`ui_theme`, 13 khóa `user_settings`, `punct_pack`) và với hành vi hiện tại. Chỉ sửa câu sai sự thật. Khối nào thiếu mục cho thay đổi lớn thì ghi vào báo cáo, không tự viết lại lịch sử.

### 4. D4: `ui/README_dev.md` (mới)

Gồm:
- yêu cầu node/npm, `npm ci`;
- lệnh test, lint (ba loại), build;
- cách chạy chế độ web với engine (`engine\main.py --mode web`), chỉ trỏ tới README engine, không chép lại;
- quy tắc iWCA chính mà `check_deps` canh (R1, R2, R8, R9);
- cảnh báo không chạy test ui cùng lúc với test engine nạp mô hình.

Ngắn, khoảng 40–60 dòng.

### 5. Kiểm cuối ×3

`npm test -- --run`, `npm run lint`, `npm run lint:style`, `npm run lint:deps`, `npm run build`, chạy 3 lần sau lần sửa cuối. Log ở `results/ui/u025_final_*`. Ghi băm `ui/dist` của lần build cuối: P-014 sẽ đối chiếu băm này.

## Giao

`results/ui/u025_report.md`:
- phân loại và kết quả của D1, gồm bảng tệp chuyển đi đâu, tệp giữ lại và lý do;
- số test trước và sau;
- D2–D5;
- K1–K12 cho phần đã đụng;
- log ×3 và mtime;
- băm `dist`;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `ui/**` và `results/ui/u025_*`.
- Không sửa hợp đồng, engine, packaging.
- Không đổi chuỗi i18n, màu hay token.
- Không xóa test. Không `localStorage`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Gặp một trong các điều kiện dừng của D1.
- Có phát hiện thuộc K7 hoặc K8.
- Số test mốc khác 1721.
