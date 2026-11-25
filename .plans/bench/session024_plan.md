# Plan phiên 024: bench, TRÊN MÁY (B-022: chạy bộ kiểm tiếng Đức, cờ tắt và cờ bật)

Mã: B-022 (v5, N5) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn B-022 (`.plans/lanes/wave88.toml`).

**Cần máy yên khoảng 1,5 giờ** (2 lượt × khoảng 45 phút). Chủ dự án đóng các ứng dụng khác trước khi mở phiên.

## Đọc trước

- `.plans/v5/lock_de_v5.md`: khóa trước khi đo, không đổi;
- `.plans/bench/session021_plan.md` (B-019b), cùng `results/bench/b019b_report.md` và order của B-019b;
- `results/survey/s028_report.md`;
- `results/packaging/p009_report.md` (`packs_release_v5`).

## Việc

1. **Order:** dựng 2 order cho `v5chk-de-longform-v3`, theo khuôn order B-019b. Chỉ đổi:
   - đường dẫn bộ;
   - ngôn ngữ nghe `de`, đích dịch `en` và `vi`;
   - `pack_archives` lấy từ `E:\LiveTranslate_models\packs_release_v5`:
     - cờ tắt: không có gói `punct`;
     - cờ bật: có `punct-horizon-small-1.0.0`.
   - Cờ tắt đặt `LT_SENTENCE_ASSEMBLY=0` **tường minh**, vì mặc định giờ là bật. Cờ bật đặt `=1`.
   - Lưu diff giữa hai order, và giữa từng order với order B-019b.
2. **Chạy:** cờ tắt trước, rồi cờ bật, mỗi bên 1 lượt.
   - Trước mỗi lượt đo tải nền 5 mẫu × 1 s. `Get-Counter` lỗi thì thử lại 1 lần. Tải trên 15 % thì đợi 5 phút rồi đo lại, vẫn cao thì chạy và ghi rõ.
   - Ghi RAM đỉnh, `PriorityClass`, và đường dẫn tệp nhật ký thật vào `results/bench/b022_log_index.json`.
3. **Kiểm D5 ngay trên nhật ký:** `source_ended`, không mã lỗi, `chunks_dropped` 0, `pack_loaded` của gói `punct` (cờ bật), số `punct_applied`, số lần chốt theo V2.
4. **Chấm tham khảo:** `bench longform-score`, cùng tham số B-015v3. Bộ `v5chk-` không bị chốt chặn bộ test. Nếu bị chặn thì bỏ qua và ghi lý do, không gỡ chốt chặn.
5. **Test bench:** contract + build_pack ×3 và toàn bộ ×3, không đặt `LT_PACKS_DIR`. Mốc: 906 + 8 skipped.

Không kết luận đạt hay trượt; S-029 chấm.

## Giao

`results/bench/b022_report.md`, gồm:
- diff order;
- tải nền;
- RAM;
- kết quả D5;
- số tham khảo;
- chỉ mục nhật ký;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` (khi thật cần) và `results/bench/b022_*`.
- Không sửa `engine/`, gói hay hợp đồng.
- Không chỉnh tham số. Không chạy lại vì kết quả.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
