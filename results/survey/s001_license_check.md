# S-001 — Đối chiếu giấy phép gốc (Việc 3)

Ngày đối chiếu: 20/10/2026. Agent chỉ ghi **khớp / không khớp / không đọc được** giữa Bảng 6.1 tài liệu 02 và văn bản gốc lấy từ kho của nhà phát hành; **không kết luận pháp lý**. URL, mã băm SHA-256 và giờ tải từng tệp nằm trong `meta.json` cạnh mỗi bản chụp.

## Mục cần chú ý (đưa lên đầu)

| Thành phần | Vấn đề |
|---|---|
| Zipformer-vi 20/04/2025 | **Không đọc được** văn bản giấy phép: kho HF nguồn `zzasdf/viet_iter3_pseudo_label` (commit `e827965a…`) chỉ có `README.md` 31 byte, nội dung duy nhất là thẻ `license: apache-2.0`; không có tệp `LICENSE`. README trong gói sherpa-onnx cũng không nêu giấy phép. Bản chụp `apache-2.0.txt` trong thư mục là văn bản Apache-2.0 chuẩn lấy từ apache.org, **không phải** văn bản do nhà phát hành mô hình công bố. |
| envit5-translation | **Không đọc được** văn bản OpenRAIL: kho HF `VietAI/envit5-translation` (commit `840bc881…`) chỉ có thẻ `license: openrail` trong `README.md`, không có `LICENSE` hay danh sách hạn chế sử dụng. "openrail" là nhãn họ giấy phép của Hugging Face, không xác định một văn bản cụ thể. Plan yêu cầu "chép nguyên mục hạn chế sử dụng": **chưa làm được**. Đã lưu thêm trang tài liệu HF về giấy phép và trang licenses.ai làm tham chiếu (không phải văn bản của VietAI). |

Không có thành phần nào ở trạng thái **không khớp**.

## Bảng đối chiếu

| Thành phần | Giấy phép ghi trong tài liệu 02 (Bảng 6.1) | Giấy phép đọc được từ văn bản gốc | Kết quả | Bản chụp (`results/survey/licenses/…/2026-10-20/`) |
|---|---|---|---|---|
| sherpa-onnx (tag v1.13.8) | Apache-2.0 | `LICENSE` của kho `k2-fsa/sherpa-onnx` là Apache License 2.0 (11358 byte) | khớp | `sherpa-onnx/LICENSE` |
| CTranslate2 (tag v4.8.3) | MIT | `LICENSE` của `OpenNMT/CTranslate2`: MIT, bản quyền SYSTRAN và OpenNMT Authors | khớp | `ctranslate2/LICENSE` |
| Silero VAD | MIT | `LICENSE` của `snakers4/silero-vad` (nhánh master): MIT, Silero Team. Chưa xác định được phiên bản chính xác của `silero_vad.onnx` kèm sherpa-onnx | khớp (theo nhánh master) | `silero-vad/LICENSE` |
| Zipformer-vi 20/04/2025 | Apache-2.0 | Chỉ thẻ model card `apache-2.0`; không có văn bản | **không đọc được** | `zipformer-vi/README.md`, `zipformer-vi/apache-2.0.txt` (chuẩn, apache.org) |
| Parakeet TDT 0.6B v2 | CC-BY-4.0 | Model card gốc `nvidia/parakeet-tdt-0.6b-v2` (commit `ae9ad070…`) ghi `license: cc-by-4.0`; thẻ trong bản chuyển đổi sherpa (`csukuangfj/…`, commit `1ab93235…`) cũng `cc-by-4.0`. Kèm văn bản pháp lý CC BY 4.0 từ creativecommons.org | khớp | `parakeet-tdt-0.6b-v2/README_nvidia.md`, `README_sherpa_conversion.md`, `cc-by-4.0-legalcode.txt` |
| envit5-translation | OpenRAIL | Chỉ thẻ model card `openrail`; không có văn bản | **không đọc được** | `envit5-translation/README.md` + hai trang tham chiếu |
| OPUS-MT en-vi | Apache-2.0 | Model card (commit `989c9fb9…`) ghi `license: apache-2.0`; kho không có `LICENSE` riêng. Kèm văn bản Apache-2.0 chuẩn từ apache.org | khớp (mức thẻ model card) | `opus-mt-en-vi/README.md`, `apache-2.0.txt` |
| OPUS-MT vi-en | Apache-2.0 | Model card (commit `c8d2853e…`) ghi `license: apache-2.0`; kho không có `LICENSE` riêng. Kèm văn bản Apache-2.0 chuẩn | khớp (mức thẻ model card) | `opus-mt-vi-en/README.md`, `apache-2.0.txt` |
| PhoWhisper-small | BSD-3-Clause | Model card (commit `a86b604c…`) ghi `license: bsd-3-clause`; `LICENSE` của `VinAIResearch/PhoWhisper` là BSD 3-Clause, Copyright 2024 VinAI | khớp | `phowhisper-small/README.md`, `LICENSE_github` |
| Moonshine v1 tiny-en và base-en (int8, gói sherpa-onnx) | MIT (tài liệu 02 mục "phương án thay thế" ghi MIT) | `LICENSE` trong cả hai tarball: MIT, Copyright 2024 Useful Sensors. `LICENSE` hiện tại của kho `moonshine-ai/moonshine` (nhánh main) nêu rõ mô hình tiếng Anh Tiny và Base là MIT; chỉ các mô hình không streaming cho ngôn ngữ khác tiếng Anh (có tiếng Việt) thuộc Moonshine Community License | khớp | `moonshine-tiny-en-v1/`, `moonshine-base-en-v1/` (`LICENSE_from_tarball`, `LICENSE_upstream_usefulsensors_main`) |

## Chưa đối chiếu trong phiên này

- ONNX Runtime (nằm trong sherpa-onnx, Bảng 6.1 ghi MIT): không nằm trong danh sách mục tiêu của plan; chưa tải văn bản gốc.
- Các thành phần Bảng 6.1 chỉ dùng ở bộ cài hoặc công cụ (PyInstaller, pywebview, FastAPI, sounddevice, WebView2, Visual C++…) và Qwen3-ASR: ngoài phạm vi phiên này.
- Moonshine v1: tên kho trong README của tarball là `usefulsensors/moonshine`; kho hiện ở `moonshine-ai/moonshine`. Văn bản hiện hành đã chụp; bản của tarball cũng đã chụp, hai bản khác nhau về nội dung (hiện hành dài hơn, mô tả thêm phạm vi).
