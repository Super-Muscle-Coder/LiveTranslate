# Audit wave 96: U-025, B-024, P-013, S-031

> Orchestrator, 27/11/2026. Căn cứ: `.plans/v5/debt_5_0_final.md` và `.plans/v5/cleanup_policy_v5.md`. HEAD trước đợt: OAC kế hoạch wave 96.

## 1. Mtime và log

| Làn | Tệp nguồn sửa cuối (UTC) | Log chạy cuối hợp lệ | Kết luận |
|---|---|---|---|
| U-025 | `ui/README_dev.md` 09:09:36; mã `ui/src` 09:04:48 | Chu kỳ `u025_last_*` (09:11–09:14) và `u025_retry_test_*` (09:15–09:16) | Hợp lệ. Chu kỳ `final_*` (09:05) chạy trước khi sửa README; README không phải đầu vào của test |
| B-024 | `bench/README_dev.md` 09:05:37 | `b024_final_r2_1..3` (09:15–09:18) | Hợp lệ |
| P-013 | `packaging/tests/test_p013.py` 09:05:05 | `p013_unittest_1..3` (09:05:58–09:07:22) | Hợp lệ |
| S-031 | `scripts/survey/README_survey.md` 09:06:47 | `s031_final_run1..3` (09:10–09:16) | Hợp lệ |

## 2. Từng làn

### U-025: đạt, còn chờ chủ dự án chạy lại khi máy yên

**D1 (N7) đã đúng iWCA.**
- `mic_access.ts` và `session_clock.ts` đã chuyển sang `choose_session`: kiểu vào `entities.ts`, hàm vào `services.ts`.
- `routers.ts` thêm 7 method mỏng chỉ gọi thẳng xuống Services.
- Screens gọi qua `useLogic().chooseSession`. Main không đổi.
- Test giả của screens lấy rule thật từ `src/tests/mic_rules_support.ts`, nằm ngoài `screens/` nên không vi phạm R8.
- `record_state.ts` giữ ở screens, có lý do: tệp ánh xạ sang kiểu của kit, mà R1 cấm logic import kit.
- `lint:deps` xanh. Số test 1721 → 1723 (+2 test router), không xóa test nào. Chỉ đổi đường dẫn import, không đổi kỳ vọng.
- `useReducer(chooseSession.micFactsReducer, undefined, chooseSession.initialMicFacts)` tương đương với bản cũ.

**Test chập chờn.**
- Trong 9 lần chạy đầy đủ có 3 lần đỏ, mỗi lần đúng 1 test, đều do quá thời gian chờ 5 s.
- Test đỏ: `main_u007b` một lần, `subtitle_board` "500 draws" hai lần.
- Cả hai đều là test nặng về thời gian, và lúc đó bốn làn đang chạy song song. `main_u007b` chạy riêng thì xanh 10/10.
- Chưa chứng minh được nguyên nhân là máy bận. **Chủ dự án chạy lại ×3 khi máy yên** (mục 4). Nếu còn đỏ thì mở một phiên ui riêng để sửa test. Không nới thời gian chờ.

**D5 làm một phần.** Mới tìm bằng grep có chủ đích, sửa được câu "twelve fields". `manage_packs_ui` chưa có mục cho U-020, `manage_settings_ui` chưa có mục cho U-019B.
- Quyết định: chấp nhận phần đã làm. Hai mục còn thiếu chỉ là lịch sử, không phải câu sai sự thật, nên ghi vào nợ tài liệu (L9b).

**D2–D4 xong.** Băm `ui/dist` là `8e5c0954…1160`, giống nhau sau mọi lần build. P-014 sẽ đối chiếu băm này.

### B-024: đạt, còn **một chỗ lệch hợp đồng phải sửa**

- D6: khối checkpoint `score_longform` có 15 mục EVIDENCE, tất cả trỏ tới tệp có thật.
- D7: README thêm mục `longform-score`.
- D8: khi không đặt `LT_PACKS_DIR`, test bỏ qua với lý do rõ ràng. Khi đặt `packs_release_v5_byid` thì 18 passed. Phép cắn dùng thư mục rỗng thì đỏ.
- D9: xóa 9 import thừa; sửa một câu sai trong checkpoint `build_pack`.
- **Lỗi plan của Orchestrator:** `packs_all` chứa tệp zip, không chứa gói đã giải nén. Engine đọc được zip, nhưng `bench/tests/models` cần thư mục gói đã giải nén (`packs_release_v5_byid`). Agent đã phát hiện và dùng đúng thư mục.
- **Test chập chờn:** `test_rr_ui.py::test_a_browser_that_cannot_launch_is_502_with_a_browser_prefix` đỏ một lần ở đợt đầu. Chạy riêng 5 lần thì đỏ 1 lần. Lần chạy lại ×3 thì xanh cả ba. Cùng xử lý như ui: chủ dự án chạy lại khi máy yên.
- **Lệch hợp đồng (phát hiện mới, có thật):**
  - `data_schema.yaml` dòng 526 (làm rõ ngày 21/11, v2.4.0) ghi: `punctuation` là null khi chữ chốt của ASR **hoặc đáp án** không có dấu câu.
  - Mã `_punctuation` của `score_longform` chỉ xét chữ chốt của ASR. Hệ quả: bộ en-l2vi, có đáp án không dấu, nhận về danh sách điểm 0 thay vì null.
  - Bench không vào bộ cài, và các khóa G1–G11 không dùng F1 dấu câu của en-l2vi: G3 là F1 mức chữ.
  - Hợp đồng là tối cao, nên **phải sửa mã cho theo hợp đồng**. Việc này giao cho phiên nhỏ B-024b, trước wave 97.

### P-013: đạt

- D10: thêm checkpoint cho 7 tệp. `probe.spec` vẫn qua `ast.parse`.
- D11: dùng chuỗi `r"""`, sửa luôn được `\a` là ký tự chuông. Cả 22 tệp `.py` qua `-W error::SyntaxWarning`.
- D12: thêm `--prefix`, mặc định `p010`; 5 test mới.
- D13: không có gói thừa. `pefile` và `pyinstaller-hooks-contrib` là phụ thuộc bắt buộc của PyInstaller 6.22.3.
- Số test: 169 OK ×3, không bỏ qua test nào.
- **Chấp nhận:** cách agent hiểu D12, cho `p010_upgrade_check.py --out` thành tùy chọn và mặc định ghi vào `results/packaging/<prefix>_upgrade_<phase>_<stamp>.json`. Truyền `--out` thì vẫn chạy như cũ.

### S-031: đạt

- A: README và K5. 5 khóa chưa thấy chỗ đọc; vì so khớp theo tên nên mới là ứng viên, chỉ báo cáo. Test 403 ×3.
- B, phân tích chuyển làn:
  - **Không mất đoạn nào, không mất bản dịch nào.** Ở mọi lần chạy, số final = số đoạn dịch, id liền nhau, 0 chunk rớt.
  - Đoạn tiếng Đức vào làn en là lỗi lịch của kịch bản kiểm khói: tác giả tưởng clip en dài 60 s, thật ra chỉ 45,8 s. Đây là trường hợp (a), sản phẩm làm đúng hợp đồng.
  - Chỉnh cách đọc của S-031: tệp `p010_app_lanes3_20261127_*` **chính là lần chạy của P-012**, bị ghi sai tiền tố (lỗi D12). Vậy có hai lần chạy độc lập: P-010 ngày 26/11 và P-012 ngày 27/11. Không lần nào bị đếm hai lần.
  - **Phát hiện mới:** làn vừa được chuyển sang không nhận phần âm thanh nói trước lệnh chuyển. Lý do là làn đang đóng cổng sẽ bỏ âm thanh ngay khi tới (`recognize_speech/services.py:795`). Bằng chứng mới là suy ra từ số từ: cùng một clip, lệnh đến sau 0,16 s thì ra 11 từ, đến sau 0,36 s thì ra 9 từ. **Chưa có phép đo nào cho việc chuyển làn giữa lúc đang nói** (G1 chỉ đổi làn ở quãng nghỉ).
  - Hướng xử lý: xem mục 3.

## 3. Quyết định cần chủ dự án: âm thanh trước lệnh chuyển làn (D19)

Đây là hành vi sản phẩm, không phải nợ mã.

Ở chế độ hội thoại, người dùng thường bấm chuyển làn **sau** khi người kia đã mở miệng, vì phản xạ chậm khoảng 0,3–1 s. Nếu mỗi lần như vậy mất vài từ đầu thì chất lượng hội thoại bị ảnh hưởng thật.

Ba hướng:

| Hướng | Việc | Thời gian |
|---|---|---|
| **(1) Đo trước, rẻ** | Một phiên bench hoặc engine-replay: phát lại clip, gửi lệnh chuyển ở các mốc +0,1 / +0,3 / +0,6 / +1,0 s sau khi tiếng nói bắt đầu, đếm số từ bị mất. Đọc thêm event log của engine để có thời gian thật, thay vì suy từ số từ | 1–2 giờ |
| (2) Sửa ngay trong 5.0.0 (F1, bộ đệm trước) | Làn đang đóng cổng vẫn giữ khoảng N ms âm thanh gần nhất; khi mở cổng thì nạp phần đó vào. S-031 cho rằng không phải đổi hợp đồng, nhưng cần kiểm câu chữ hợp đồng về cổng làn, và xử lý chuyện làn cũ đã nhận cùng đoạn âm thanh đó. Sau đó đo lại G1 cộng phép đo ở hướng (1) | 1 ngày |
| (3) Ghi giới hạn | Ghi vào release notes: "bấm chuyển làn trước khi người kia nói" | 0 |

Đề xuất: làm **(1) trước**, rồi theo số đo mà chọn (2) hoặc (3).

## 4. Chủ dự án chạy lại khi máy yên

Không chạy gì khác cùng lúc, và đóng app.

```powershell
cd E:\LiveTranslate\ui
1..3 | % { npm test -- --run 2>&1 | Select-String 'Tests ' | Select-Object -Last 1 }
cd E:\LiveTranslate
1..3 | % { bench\.venv\Scripts\python -m pytest bench\tests -q -p no:cacheprovider 2>&1 | Select-Object -Last 1 }
```

Kỳ vọng: ui 1723 ×3, bench 906 + 8 ×3. Nếu còn đỏ thì đó là test chập chờn thật, cần một phiên riêng để sửa test.

## 5. Kết luận tạm

- U-025, B-024, P-013, S-031: **đạt**, sau khi chạy lại ở mục 4 cho kết quả xanh.
- Việc mới:
  - **B-024b**: sửa `punctuation` theo hợp đồng;
  - **D19**: chờ chủ dự án quyết.
- Wave 97 (E-033) mở sau khi B-024b xong và đã được commit.

## 6. Chủ dự án chạy lại khi máy yên (27/11, 17:03–17:31)

- bench: 906 passed + 8 skipped, ×3. Lần đầu ra "1 failed, 7 skipped" ×3 vì cửa sổ PowerShell còn giữ `LT_PACKS_DIR=packs_all` từ lần chạy engine trước đó. Thư mục này chỉ chứa zip, nên test `test_packs_dir_has_at_least_one_pack` đỏ, đúng như phép cắn D8 dự kiến. Xóa biến rồi chạy lại thì xanh.
- ui: 1723 passed, ×3 (chạy với `NO_COLOR=1`).
- Kết luận: các lần đỏ trong lúc chạy làn đều do máy bận. **Wave 96 đạt.**
- D19: chủ dự án chưa chọn hướng. Orchestrator chọn **(1) đo trước**: việc này không đổi sản phẩm và rẻ. Phần đo gộp vào E-033 làm phần B, chạy lúc máy yên. Chủ dự án có thể đổi hướng.
