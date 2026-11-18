# U-014 — báo cáo (phiên 020, ui)

**Kết luận:** U-014 xong: khối cấu hình thu gọn khi phiên chạy và bung khi kết thúc, việc 7-10 làm hết; `npm run check` ×3 đạt (1536/1536) và build đạt; chưa xem bằng mắt với engine thật.

## Bố cục trước / sau (văn bản)
- Trước: ba dòng (micro+thử+âm lượng+Bắt đầu; chế độ; ngôn ngữ) luôn chiếm chiều dọc, kể cả khi phiên đang chạy; nút làn nằm trong thanh công cụ của bảng Phụ đề.
- Sau: phiên chạy (lời gọi bắt đầu thành công) → một dòng `CompactBar`: ô micro (khóa) · thanh vạch · `VI → EN` (một chiều, dựng bằng `pairSummary` từ mã) hoặc nút làn (hội thoại) · Dừng · mũi tên bung. Phiên kết thúc (mọi lý do) → bung lại ba dòng, kèm câu lý do khi có. Trạng thái thu gọn = `session.running` của engine, không biến cục bộ, không `localStorage`; tải lại giữa phiên thu gọn từ lần vẽ đầu. Mũi tên bung chỉ để xem cấu hình khóa (chỉ đọc). Focus sang Dừng sau Bắt đầu.

## Bảng test cũ đã sửa (10 test, đều được Orchestrator duyệt)
| Test | Khẳng định cũ | Khẳng định mới | Lý do |
|---|---|---|---|
| page.test "a session that is already running…" | ô micro/ngôn ngữ nghe/dịch sang bị khóa | bấm mũi tên bung (`openSettings`), rồi cùng các khẳng định khóa | khối thu gọn khi chạy |
| u007a "modes and languages cannot be changed" | radio "Một chiều" và ô ngôn ngữ bị khóa | bấm bung trước, giữ nguyên | như trên |
| u008_start "list button is locked…" | ô chọn ngôn ngữ khóa; Space/1 chạy | bấm bung trước; Space/1 giữ nguyên | như trên |
| u008_board "inside the panel…" | nhóm nút làn nằm trong Panel Phụ đề, đứng trước các dòng | nhóm nút làn nằm trong dòng "Phiên đang chạy", ngoài Panel, đứng trước Panel; đủ nút theo `listenOptions`; đúng một nút `aria-pressed=true` | nút làn chuyển lên dòng thu gọn |
| u008_board "language heard is named in words" | "Đang nghe: Tiếng Việt." và nút nhấn trong Panel | cùng câu và cùng nút, tìm trong dòng thu gọn (mã giữ nguyên câu, không mất) | trợ năng giữ nguyên |
| visible_text ×3 | danh sách chữ cho phép của trạng thái chạy | thêm `SESSION_PAIR = pairSummary([nguồn, đích])` (dựng từ dữ liệu, không chuỗi cứng) | chữ mới `VI → EN` |
| main_u007a "a running conversation shows without breaking…" | radio "Một chiều" và ô ngôn ngữ khóa lúc chạy; câu "Đang nghe: Tiếng Việt." | bấm "Xem cấu hình phiên" trước, giữ nguyên khẳng định | khối thu gọn khi chạy (duyệt lượt 2) |
| kit_components_u008 TurnCard "the source first…" | `textContent` các dòng = `'ENHello.'`, `'FRBonjour.'` | `'EN Hello.'`, `'FR Bonjour.'` | việc 8: nhãn và chữ dính nhau trong `textContent` (trình đọc/chép); sửa bằng một khoảng trắng thật giữa hai `<span>`, DOM và kiểu dáng không đổi (duyệt lượt 2) |

(Thêm `openSettings` vào `tests/support.tsx` làm hàm dùng chung; đó là thêm, không đổi gì cũ.)

## Test mới
`tests/u014_collapse.test.tsx` 14 test: thu sau Bắt đầu thành công, không thu khi bị từ chối; bung ở 5 lý do (Dừng, mất micro, nguồn kết thúc, lỗi engine, dừng từ giao diện khác) kèm câu lý do; dòng thu gọn đúng phần tử ở hai chế độ; nút làn đổi làn và phản ánh làn đang nghe; Space/phím số khi thu gọn; mũi tên bung/thu, `aria-expanded`, chỉ đọc; không tự bung/thu theo thao tác khác; tải lại giữa phiên (kèm MutationObserver: biểu mẫu mở không bao giờ được vẽ); focus về Dừng.
`tests/u014_items.test.tsx`: việc 7 (3 test); việc 8 (1 test: "EN I'd", không còn skip).

## Phép cắn (đã khôi phục từ bản sao, `diff` trống)
| Phép cắn | Test đỏ |
|---|---|
| Không bung khi mất micro | 1 ("the microphone is lost") |
| Dòng thu gọn hội thoại thiếu nút làn | 3 |
| Thu gọn đọc từ điều kiện cục bộ (`startResult !== null`) thay vì `session_state` | 12, gồm test tải lại giữa phiên |

## Việc 1-10
| # | Kết quả |
|---|---|
| 1-6 | Làm (xem trên). Hiệu ứng: mờ dần 1 lần, `--duration-short`, chỉ `opacity`, có bản đôi `prefers-reduced-motion` (qua `motion_budget`). Chưa kiểm bằng mắt: bố cục hẹp, giữ câu mới ở đáy khi khối co/giãn (không đổi mã FollowScroll). |
| 7 | Nguyên nhân: nút chỉ vẽ khi "không có gói nhận dạng nào" (engine thật không bao giờ vào nhánh này). Sửa: hiện thêm khi `start` bị từ chối `ERR_PACK_MISSING`; vẫn cần trang Cài đặt bật; mở thẳng mục Nâng cao (nơi gói được nhúng). Chưa xét "gói thiếu cho từng cặp ngôn ngữ" ngoài mã này vì cần quyết định thiết kế. |
| 8 | Làm. Nguyên nhân: nhãn `EN` và chữ là hai `<span>` trong hàng flex, khoảng cách chỉ là `gap` vẽ; `textContent` là "ENI'd". Sửa: khoảng trắng thật giữa hai span trong `TurnCard.tsx` (ít ảnh hưởng nhất; không đổi cây phần tử hay CSS). |
| 9 | `u007b_listen` chạy riêng 10 lần: 10/10 đạt (16 test mỗi lần), không đỏ. |
| 10 | `i1_decomposition.md` gỡ trang `glossary`, `machine_check`, workflow `manage_glossary_ui`, các điểm `/glossary`, `/machine/hardware`, `/machine/tier`; ghi ngày 18/11/2026 và lý do. |

## Kiểm (dòng tổng)
`npm run check` ×3 (log `results/ui/u014_check_runs.log`), cả ba lần exit 0: tsc, eslint (0 cảnh báo), check_deps, stylelint sạch; vitest **95 files, 1536 passed (0 failed, 0 skipped)** (gốc 1518 + 18 test mới). `npm run build` exit 0 (`dist/assets/index-DxIIt_PZ.js` 431,54 kB).

## Đếm thao tác
- Mở trang → nói được: trước 1 (Bắt đầu), sau 1; không đổi.
- Đang nói → xem lại cấu hình: trước 0 (luôn thấy, nhưng chiếm chiều dọc), sau 1 (bấm mũi tên).

## Chưa kiểm
Xem bằng mắt với engine thật (cửa sổ hẹp, câu mới nhất ở đáy khi khối co/giãn, hiệu ứng mờ, nút Gói ngôn ngữ ở máy thật); phép cắn của mục 7 và 8 chưa làm (không bắt buộc theo plan). `build_installer.py` và `ui/dist` không động tới.
