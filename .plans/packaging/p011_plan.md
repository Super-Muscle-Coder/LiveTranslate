# Plan P-011: packaging, TRÊN MÁY (P-011: dọn dẹp packaging; biểu tượng logo cho bộ cài và ứng dụng)

Mã: P-011 (v5, đợt dọn dẹp) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn P-011 (`.plans/lanes/wave94.toml`; năm làn chạy song song: E-032, U-024, B-023, S-030, P-011).

**Không cần máy yên.** Đọc và làm đúng `.plans/v5/cleanup_policy_v5.md`; mọi quy tắc ở đó áp cho phiên này.

## Đọc trước
- `CLAUDE.md`;
- `.plans/v5/cleanup_policy_v5.md`;
- `.plans/v5/release_5_0_plan.md`;
- `.plans/v5/brand/README.md`;
- `results/packaging/p010_report.md`.

## Việc riêng của làn
1. **Biểu tượng (N19)** lấy từ `.plans/v5/brand/livetranslate.ico`, sao chép vào vùng packaging (ví dụ `packaging/installer/livetranslate.ico`):
   - Inno: `SetupIconFile` và `UninstallDisplayIcon`;
   - PyInstaller: `icon=` cho `LiveTranslate.exe`, và cho `engine.exe` nếu hợp lý;
   - lối tắt Start Menu và Desktop dùng biểu tượng của `LiveTranslate.exe`;
   - cửa sổ desktop: biểu tượng của pywebview (`launcher_desktop.py`) nếu API hỗ trợ trên Windows. Không hỗ trợ thì ghi rõ.

   Test: `.iss` và `.spec` khai biểu tượng; tệp tồn tại; `build_installer` dừng nếu thiếu.
2. **Không hiển thị số phiên bản trong app** (chủ dự án quyết ngày 27/11). Không thêm vào tiêu đề cửa sổ.
3. **Dọn `packaging/`** theo quy tắc chung:
   - mã chết trong `build_*.py` và `installer_logic.py`;
   - cờ cũ không còn dùng;
   - script `p010_*` thử nghiệm: giữ nếu báo cáo P-010 dẫn tới;
   - `spikes/`: giữ cái nào có báo cáo dẫn tới.
4. **Không dựng bộ cài.** P-012 dựng lại sau khi đợt 94 commit xong.

## Kiểm cuối
- **Mốc:** `packaging/tests` một lần (mốc 159).
- **Kiểm cuối:** ×3, sau lần sửa cuối.

## Giao
`results/packaging/p011_report.md`, theo mục 5 của quy tắc chung.

## Vùng ghi
Chỉ ghi: `packaging/**` và `results/packaging/p011_*`. Không ghi vào vùng của làn khác. Không `pip install` hay `npm install`.
