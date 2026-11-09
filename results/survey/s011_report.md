# S-011 report

**Kết luận:** Đã thêm ghi chú đầu docstring `scripts/survey/convert_ct2.py` (lịch sử S-001, không dùng dựng gói; bản gốc là `bench/workflows/build_pack/convert_ct2.py`). Không đổi dòng mã nào. Mô tả ở "Bối cảnh" khớp với mã.

## Diff
```
@@ -1,4 +1,9 @@
-"""Convert HF models to CTranslate2 int8 in a separate process (torch allowed here only).
+"""NOTE: one-off script of survey session S-001, kept as history. Do NOT use it to build packs.
+The pack-building path is bench/workflows/build_pack/convert_ct2.py (SentencePiece shim, bench
+`build-pack`). Despite the shared file name these are two different tools. Behavior here is
+intentionally left unchanged.
+
+Convert HF models to CTranslate2 int8 in a separate process (torch allowed here only).
```

## Kiểm
- `py -3.11 -m py_compile scripts\survey\convert_ct2.py`: exit 0.
- `git status --short`: chỉ ` M scripts/survey/convert_ct2.py`.
- `check_scope.py --lanes-file .plans\lanes\wave35.toml check`: `ok: true`, S-011 = 1 tệp, không ngoài làn/cấm.

## Chưa kiểm
Không chạy tập lệnh (theo plan). Tệp báo cảnh báo LF→CRLF của git (không do thay đổi này gây ra).
