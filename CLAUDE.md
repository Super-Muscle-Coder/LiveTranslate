# CLAUDE.md — Live Translate

> Tệp này do Orchestrator sở hữu. Coding agent chỉ đọc, không sửa. Gốc dự án: `E:\LiveTranslate`. Phiên bản 2.0 (chính thức), 04/11/2026 (rút gọn mục 7; thêm nhiều làn); 09/11/2026 sửa mục 1, 4, 7, 8 cho v3; 11/11 sửa mục 1, quy ước 8, điều cấm 5 và 8; 13/11 cập nhật mục 7, 8; 16/11 sửa mục 2, 3, 4, quy ước 6, 13, mục 7, 8 theo rà soát nhất quán wave 45; 30/11 sửa mục 1, 7, 8, 9 sau khi giao 5.0.0.

## 1. Dự án là gì

Live Translate là công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy: nghe qua micro, chuyển thành chữ, dịch sang ngôn ngữ người dùng chọn (hoặc giữ nguyên ngôn ngữ ở chế độ chỉ phụ đề), hiện phụ đề ngay khi người nói đang nói. Từ bản 2.0: một phiên có **N làn** (mỗi làn một ngôn ngữ nghe và các đích dịch), chế độ một chiều hoặc hội thoại nhiều ngôn ngữ; từ bản 4.0 tối đa 3 làn (`max_lanes`). Bản 5.0.0 có 4 ngôn ngữ (vi, en, ru, de) và ghép câu có dấu câu. Không gửi âm thanh hay chữ ra ngoài.

- **Tổng quát, không gắn tình huống:** dùng được cho học tập, thuyết trình, hội thảo, họp, gọi video, trò chuyện, phát trực tiếp, phụ đề hỗ trợ tiếp cận. **Không viết code, trường dữ liệu hay nhánh xử lý dành riêng cho một tình huống nào** (luật chung cuối cùng của hợp đồng).
- **Mục đích (chủ dự án chốt 11/11/2026):** dự án **tự nghiên cứu, học tập và báo cáo thực tập** (TUI Blue), **không thương mại hóa**, không cloud/server/API trả phí, chạy hoàn toàn cục bộ. ITM dùng thử chỉ để đánh giá thực tập. Giấy phép phi thương mại (vd. CC-BY-NC) **được phép**; mỗi mô hình vẫn ghi giấy phép và nguồn vào tài liệu cho minh bạch.
- **Máy mục tiêu (từ v3):** máy của chủ dự án (Windows, i5-12450HX 8 nhân vật lý / 12 luồng, 32 GB RAM), chạy CPU, không cần mạng (ngoại lệ: máy thiếu WebView2 Runtime thì bộ cài chạy bootstrapper của Microsoft, cần mạng; không có mạng thì ứng dụng mở bằng trình duyệt). Máy phổ thông 4-6 nhân / 8-16 GB **không còn là ràng buộc**; ngưỡng tốc độ chỉ giữ vì trải nghiệm phụ đề trực tiếp (`.plans/v3/thresholds.md`).
- **Thứ tự làm:** chuỗi xử lý chạy không giao diện → **ứng dụng web** (engine là dịch vụ cục bộ, giao diện mở trong trình duyệt) → độ bền → **đóng gói thành ứng dụng Windows sau cùng**.
- **Công nghệ chốt:** Python 3.11; sherpa-onnx (VAD Silero + nhận dạng); CTranslate2 (dịch: envit5 int8 cho vi↔en, OPUS-MT cho en↔ru và en↔de); onnxruntime + tokenizers (mô hình dấu câu `horizon_small`, từ v5); sounddevice + soxr; FastAPI cục bộ + WebSocket; pywebview/WebView2; React + TypeScript (Vite); PyInstaller onedir + Inno Setup cài theo người dùng.
- **Ngoài phạm vi bản đầu:** điện thoại/macOS/Linux, GPU, thu âm thanh hệ thống, nhiều micro, phân biệt người nói, tự nhận ngôn ngữ, trên 3 làn, phát phụ đề qua mạng cho máy khác, tải gói qua mạng.
- **Ngôn ngữ làm việc:** trao đổi và tài liệu bằng tiếng Việt; thuật ngữ kỹ thuật, tên biến, tên hàm, thông điệp commit bằng tiếng Anh.

## 2. Kiến trúc và layer

Dự án theo WCA (Workflow-Centric Architecture); giao diện theo iWCA. Skill nằm ở `.claude/skills/` — **đọc skill tương ứng trước khi viết code** (xem điều cấm 1).

| Layer | Thư mục | Ngôn ngữ | Vai trò | Trong bộ cài |
|---|---|---|---|---|
| engine | `engine/` | Python 3.11 | Thu âm, VAD, nhận dạng, dịch, gói ngôn ngữ, kiểm tra máy, nhật ký, phục vụ giao diện | Có |
| ui | `ui/` | React + TypeScript | Phụ đề và hội thoại, mở phiên (một chiều / hội thoại), cài đặt, ngôn ngữ giao diện (menu chỉ có Mở phiên và Cài đặt; trang Gói ngôn ngữ và giấy phép, Chẩn đoán, Kết nối có mã nhưng đang ẩn; kiểm tra máy chạy ngầm, không có màn hình); chạy trong trình duyệt (chế độ web), sau cùng trong cửa sổ pywebview | Có (trang đã biên dịch) |
| bench | `bench/` | Python 3.11 | Phát lại dữ liệu thử, chấm điểm, dịch và chấm văn bản (`text-eval`, `text-score`), tạo gói mô hình; COMET chạy trong venv riêng `bench\comet\.venv` | **Không** |
| (ngoài layer) | `scripts/` | Python | Script khảo sát mô hình, chạy riêng, venv riêng | Không |

- Mỗi layer có một Main (composition root): đọc cấu hình, tạo và ráp các workflow, quản lý vòng đời. Main không chứa logic nghiệp vụ và không gọi workflow lúc chạy, trừ lệnh con chế độ `cli` mà hợp đồng khai báo (Main chuyển thẳng tới Routers).
- Bên trong workflow có năm lớp: Configs, Entities, Adapters, Services, Routers. Quy tắc từng lớp ở skill.
- Layer chỉ nói chuyện với nhau qua điểm giao tiếp đã khai báo trong `.contracts/api_contract.yaml`. ui là bên gọi `external` của engine (127.0.0.1, cổng ngẫu nhiên, token phiên, kiểm Host/Origin/Sec-Fetch-Site ở cổng kiểm chung của máy chủ cục bộ); bench gọi engine bằng tiến trình con (`engine replay`, `engine replay-web`, `engine import-pack`, `engine translate-text`).
- Engine có ba chế độ do Main chọn: `cli` (không giao diện, cho bench), `web` (mặc định: máy chủ cục bộ + mở trình duyệt), `desktop` (cửa sổ pywebview + `native_dialogs`, chỉ từ chặng đóng gói). **Workflow giống hệt nhau ở cả ba chế độ**; chế độ chỉ ảnh hưởng Main và hạ tầng cắt ngang.
- **Engine không bao giờ cần PyTorch.** PyTorch và thư viện chấm điểm chỉ có ở bench và script khảo sát.

**Bố cục engine (chốt 22/10 trước phiên code đầu tiên, giữ nhất quán về sau):**

```
engine/
  main.py                    # Main: tham số dòng lệnh, đọc cấu hình, kiểm cấm PyTorch, ráp nối, chọn chế độ
  configs/                   # cấu hình cấp layer, định dạng TOML (đọc bằng tomllib của Python 3.11)
    engine.toml              #   giá trị environment_config mặc định, phiên bản, mã thoát cli
    shared_values.toml       #   bản sao đúng nguyên văn shared_values của hợp đồng (test đối chiếu)
  workflows/<tên_workflow>/  # theo workflow trước, theo lớp sau
    configs.toml  entities.py  adapters.py  services.py  routers.py   # khối checkpoint ở đầu services.py
  cross_cutting/             # web_server (máy chủ cục bộ, cổng kiểm token/Host/Origin), desktop_shell, native_dialogs, process_qos.py, safe_io.py
  calibration/               # cal_en.wav, cal_vi.wav: đoạn hiệu chuẩn bắt buộc của assess_machine (vào git từ 16/11, ngoại lệ của *.wav)
  tests/                     # pytest; tests/contract/ đối chiếu hình dạng với hợp đồng
  requirements.txt           # thư viện chạy, ghim chính xác (vào bộ cài)
  requirements-dev.txt       # pytest, pyyaml... (không vào bộ cài)
  .venv/                     # môi trường ảo của engine (không vào git)
```

Chạy: `engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...`. `engine/engine.pyproj` là khung Visual Studio (`StartupFile` rỗng; `engine/engine.py` đã xóa ở commit `f1770d4`), không động tới. Workflow nền tảng không có `routers.py`.

## 3. Nguồn sự thật và thứ bậc

Khi hai nguồn mâu thuẫn, nguồn đứng trên thắng:

1. `.contracts/data_schema.yaml` và `.contracts/api_contract.yaml` — bản **2.3.0** (thay đổi phá vỡ gần nhất là 2.0.0 ngày 04/11: nhiều làn trong một phiên; 2.1.0, 2.2.0, 2.3.0 là mở rộng; 2.3.0 ngày 17/11: `max_lanes` 3), `approved`, mọi Điều khoản `locked`. Thay đổi phá vỡ chỉ được làm sau khi Orchestrator mở lại Điều khoản và chủ dự án đồng ý.
2. Plan của phiên (`.plans/<layer>/session<NNN>_plan.md`) — trong phạm vi hợp đồng cho phép.
3. `CLAUDE.md` (tệp này) và các skill ở `.claude/skills/`.
4. `.docs/` — **bản thiết kế nháp**, giải thích ý đồ; không phải nguồn sự thật. Nếu `.docs` mâu thuẫn hợp đồng, hợp đồng đúng; báo Orchestrator.
5. Lời báo cáo của agent là lời khai, không phải bằng chứng: Orchestrator tự chạy lại mọi số đo.

Không bao giờ tự suy diễn một giá trị, một điểm giao tiếp hay một trường mà hợp đồng không có. Cần thì dừng và báo (mục "Dừng và báo" trong plan).

## 4. Bố cục thư mục

Đường dẫn tính từ gốc `E:\LiveTranslate`. **Đọc** = được đọc; **Ghi** = được tạo, sửa, xóa tệp. Mọi thư mục không nằm trong plan của phiên là chỉ đọc.

| Đường dẫn | Nội dung | Ai ghi | Quyền của coding agent |
|---|---|---|---|
| `CLAUDE.md` | Tệp này | Orchestrator | Đọc |
| `README.md` | Giới thiệu repo | Chủ dự án | Đọc |
| `.claude/` | Skill WCA/iWCA, cấu hình agent | Chủ dự án (Orchestrator chỉ đề xuất, chủ dự án duyệt) | Đọc. **Không bao giờ sửa** |
| `.docs/` | Tài liệu thiết kế (nháp, không phải nguồn sự thật): 01 Tổng quan, 02 Kỹ thuật, 03 Quy trình, 04 Phân rã workflow; phiên bản ghi ở đầu từng tệp | Orchestrator | Đọc |
| `.contracts/` | `data_schema.yaml`, `api_contract.yaml`, `tools/check_contract.py` | Orchestrator | Đọc. **Không sửa, kể cả khi thấy lỗi** — báo cáo |
| `.plans/` | Mục lục `.plans/README.md`; `v5_scope.md`, `v5_inputs.md` (v5 đang soạn); `roadmap_v4.md`, `v4_scope.md`, `v4/`, `review_v4/`, `cleanup_v4/` (v4, đã đóng); `v3/` và `history/v1..v3/` (lịch sử, xem bảng dời chỗ trong `.plans/README.md`); `.plans/<layer>/session<NNN>_plan.md`; khung `plan_skeleton.md` và `plan_skeleton_v2.md`; `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml`, `ownership.md` (vận hành song song) | Orchestrator | Đọc plan của phiên mình |
| `.reviews/prompts/<layer>/` | Prompt mở đầu từng phiên | Orchestrator | Đọc |
| `.reviews/audits/<layer>/` | Biên bản audit từng phiên | Orchestrator | Không đọc trước khi phiên kết thúc (tránh viết cho qua audit) |
| `.reviews/orchestrator_reports/` | Báo cáo của Orchestrator cho chủ dự án | Orchestrator | Không đọc |
| `engine/` | Code layer engine (đã đổi tên từ `Backend/` ngày 20/10) | Coding agent engine | **Ghi**, chỉ khi plan của phiên giao layer engine |
| `ui/` | Code layer giao diện (Vite, React, TypeScript; `node_modules/` không vào git) | Coding agent ui | **Ghi**, chỉ khi plan giao layer ui |
| `bench/` | Code layer bench | Coding agent bench | **Ghi**, chỉ khi plan giao layer bench |
| `scripts/` | Mười lăm thư mục con: khảo sát mô hình `survey/` (S-001..S-011, venv `survey\.venv` dùng chung cho `baseline/`, `core_survey/`, `context_survey/`, `survey_review/`, `asr_survey/`), khảo sát tiếng Nga `ru_survey/`, tiếng Đức `de_survey/` (S-021), dấu câu và ghép câu `punct_survey/` (S-022..S-029), bộ lời nói dài `a0_data/` (S-020, S-028), phân tích đổi làn `lane_switch_review/` (S-031), bộ kiểm tra L2-ARCTIC `l2arctic_t7/`, công cụ thu dữ liệu `dataset_tools/` (venv riêng), `log_tools/` và `soak/` (chỉ thư viện chuẩn). Tên phiên tạo từng thư mục ở `.plans/scripts/` | Coding agent khảo sát | **Ghi**, chỉ trong thư mục con mà plan của phiên giao. |
| `packaging/` | Script dựng bộ cài: `engine.spec` (PyInstaller onedir), `build_portable.py`, `build_installer.py`, `installer/` (Inno Setup), `installer_logic.py`, `launcher_desktop.py`, kiểm khói, `portable_kit/` (chỉ cho máy thử), `requirements-build.txt`; đầu ra dựng nằm ngoài kho (`E:\LiveTranslate_build\`) | Coding agent đóng gói | **Ghi**, chỉ khi plan giao (P-001a trở đi) |
| `results/` | Số đo thô (`*.jsonl`, báo cáo) — đầu ra của khảo sát và bench | Agent chạy phép đo; không sửa tay | Ghi thêm tệp mới theo plan; **không sửa hay xóa số đo cũ** |
| `LiveTranslate.slnx`, `engine/engine.pyproj` | Khung Visual Studio | — | Không động tới |
| `.gitignore` | Cấu hình git (mẫu loại trừ) | Orchestrator (commit `OAC:`, quy ước 15) | Đọc |
| `.gitattributes` | Cấu hình git (kết thúc dòng) | Chủ dự án | Đọc |

Hai quy tắc đi kèm:

- **Một phiên, một layer.** Agent chỉ ghi trong thư mục của layer được giao. Cần sửa ngoài phạm vi (đặc biệt `.contracts/`) thì dừng và báo.
- **Dữ liệu thử và mô hình không vào git.** Âm thanh thử, phiếu đồng ý, trọng số mô hình, venv, `build/`, `dist/` nằm ngoài kho (xem `.gitignore` bản 1.0 ngày 20/10). Nếu thấy chúng sắp bị `git add`, dừng và báo.

## 4b. Vận hành song song (từ E-002)

Hai phiên coding có thể chạy cùng lúc, mỗi phiên là một **làn** với tập đường dẫn ghi riêng, không giao nhau. Quy tắc đầy đủ: `.plans/lanes.md`; phân quyền tệp: `.plans/ownership.md`; cấu hình máy đọc: `.plans/lanes.toml`.

- Đang ở trong một làn: chỉ ghi trong `allow` của plan; tệp dùng chung (Main, `requirements*.txt`, `engine/configs/`) chỉ làn chủ được sửa; làn khác ghi "Cần từ làn khác" vào NOTES thay vì tự sửa.
- Chỉ chạy pytest trên thư mục test của làn mình; không `pip install` nếu không phải chủ `requirements`; không dọn dẹp, định dạng lại cả kho hay `git stash/checkout/reset/clean`.
- Không đọc hay sửa thư mục workflow của làn kia khi nó đang chạy.
- Người vận hành chụp `check_scope.py snapshot` trước khi mở hai phiên và chạy `check_scope.py check` sau khi cả hai xong; Orchestrator audit từng làn rồi audit tích hợp.
- Phiên coding mặc định chạy **cục bộ** (Windows Terminal trong `E:\LiveTranslate`). Đám mây chỉ khi chủ dự án báo trước (quy ước 17); `check_scope.py` chỉ dùng được với cây cục bộ.

## 5. Quy ước bắt buộc

| # | Quy ước | Lý do |
|---|---|---|
| 1 | Dựa hợp đồng viết code, không ngược lại; giá trị ranh giới lấy từ `shared_values` | Hợp đồng là nguồn sự thật duy nhất (WCA) |
| 2 | Cấu hình đọc ở Main, chuyển xuống workflow qua Configs; mọi con số có tên | WCA, lớp Configs |
| 3 | Workflow không import code nội bộ của workflow khác; gọi nhau qua Routers đã khai báo | Cô lập workflow |
| 4 | Dữ liệu ra khỏi ranh giới đúng `type` đã khai báo: không gửi trường thừa; nhận input thì từ chối trường thừa; nhận output thì bỏ qua trường thừa | Hợp đồng không có trường tùy chọn |
| 5 | Ngôn ngữ, chiều dịch, mô hình là dữ liệu của gói (`manifest.json`), không ghi cứng trong code | Yêu cầu "lego ngôn ngữ" |
| 6 | Chế độ bình thường: không ghi âm thanh, không ghi chữ nhận dạng/bản dịch ra đĩa hay nhật ký. Ngoại lệ có chủ ý: `engine translate-text` ghi bản dịch ra `output_path` theo đơn của bench (hợp đồng 2.1.0), chỉ dùng khi đo | Tiêu chí 8, Bảng 7.1 tài liệu 02 |
| 7 | Đo thời gian bằng đồng hồ đơn điệu; mốc so với giao diện dùng đồng hồ hệ thống | Đổi giờ máy không làm sai số đo |
| 8 | Mọi phép đo hiệu năng chạy chỉ bằng CPU, ghi phiên bản thư viện, CPU, RAM vào nhật ký; số đo giả lập (giới hạn nhân) phải ghi rõ là giả lập | Truy vết số đo (từ 11/11/2026 máy đo chuẩn là máy chủ dự án) |
| 9 | Engine dùng venv sạch chỉ chứa thư viện đã ghim; bench và khảo sát dùng venv riêng | PyInstaller gom mọi thứ import được; PyTorch lọt vào làm bộ cài phình hàng trăm MB |
| 10 | Mỗi phiên kết thúc bằng khối checkpoint (giao thức 07) và báo cáo đúng khuôn của plan | Bàn giao giữa các phiên |
| 11 | Chỉ báo "xong" khi đã tự chạy lệnh kiểm trong plan và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm" | Lời báo cáo là lời khai |
| 12 | Giao diện không lưu cấu hình bằng localStorage; dùng `manage_settings` của engine. Token giữ trong sessionStorage | Cổng cục bộ đổi mỗi lần chạy nên origin đổi, localStorage mất |
| 13 | Mọi điểm giao tiếp HTTP/WebSocket kiểm token, Host, Origin (và Sec-Fetch-Site) ở cổng kiểm chung của máy chủ cục bộ (`engine/cross_cutting/web_server`), trước khi tới Routers; chỉ bind 127.0.0.1 | Ở chế độ web, trang web lạ trong cùng trình duyệt có thể gọi vào máy chủ cục bộ |
| 14 | Code chạy được ở chế độ `web` không được phụ thuộc pywebview hay `native_dialogs`; tệp đi qua tải lên/tải về | Web làm trước, đóng gói sau cùng; chế độ ứng dụng chỉ thêm vỏ |
| 15 | **Commit do chủ dự án làm, sau khi phiên coding xong và Orchestrator audit xong.** Mỗi phiên tối đa hai commit: `CAC: <tóm tắt>` (thư mục agent ghi: `engine/`, `ui/`, `bench/`, `scripts/`, `results/`) rồi `OAC: <tóm tắt>` (thư mục Orchestrator ghi: `.contracts/`, `.plans/`, `.reviews/`, `.docs/`, `CLAUDE.md`, `.gitignore`). Tiền tố: CAC = Coding Agent Commit, OAC = Orchestrator Agent Commit. Agent không `git add`/`commit`/`push` | Mốc git sạch sau mỗi lần audit; lịch sử tách rõ ai viết gì; phục vụ truy vết |
| 16 | Cài thư viện vào venv bằng pip của Python hệ thống, đích là venv: `py -3.11 -m pip --python <venv>\Scripts\python.exe install -r <requirements>`. Riêng `engine/requirements-nodeps.txt` (từ v5: `tokenizers`) cài thêm cờ `--no-deps` sau `requirements.txt`, để không kéo `huggingface_hub`. Không dùng `--trusted-host`, không tắt kiểm chứng chỉ | Diệt virus trên máy phát triển chặn HTTPS bằng chứng chỉ riêng; pip cũ trong venv báo `CERTIFICATE_VERIFY_FAILED` (E-001, S-003) |
| 17 | Phiên coding mặc định chạy **cục bộ** trên máy Windows của chủ dự án (Windows Terminal trong `E:\LiveTranslate`), kết quả nằm trong cây làm việc. Chạy trên đám mây chỉ khi **chủ dự án báo trước** để Orchestrator chuẩn bị: prompt ghi rõ môi trường, agent push nhánh phụ `claude/...` (không đụng `master`), Orchestrator audit trên nhánh rồi ghi mã đã audit vào cây cục bộ, chủ dự án chạy lại test trên Windows trước khi commit `CAC:` | S-004: agent chạy trên Linux/Python 3.13 trong container ngoài kế hoạch, mã không có trên máy; chủ dự án chốt 23/10 cách phối hợp khi dùng cloud |

## 6. Điều cấm

| # | Điều cấm | Nguồn gốc |
|---|---|---|
| 1 | Viết code sản phẩm khi hợp đồng không ở `approved`, hoặc ngoài phạm vi plan; viết code mà chưa đọc skill WCA/iWCA tương ứng | Quy trình 2.1; skill |
| 2 | Sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md` | Phân quyền mục 4 |
| 3 | Tự bịa giá trị, điểm giao tiếp, mã lỗi chưa có trong hợp đồng | WCA, quay lui về Giai đoạn 2 |
| 4 | Fabricate dữ liệu thử, số đo, kết quả chạy, hay đoạn âm thanh "mô phỏng" thay cho dữ liệu thật | Quy trình Phần 4; audit bước "tự chạy lại" |
| 5 | ~~Dùng thành phần có giấy phép không cho doanh nghiệp dùng làm mặc định~~ **Bỏ 11/11/2026** (chủ dự án: dự án không thương mại). Thay bằng: dùng mô hình mà không ghi giấy phép và nguồn vào tài liệu của phiên | Quyết định chủ dự án 11/11/2026 |
| 6 | Dùng GPU, CUDA, `torch`, `faster-whisper`/Whisper làm lõi engine; PyInstaller `--onefile` hay UPX; bind địa chỉ khác 127.0.0.1 | Tài liệu 02, mục 4.3, 4.8 và 4.12 |
| 7 | Cài thư viện vào Python toàn cục; chạy `pip install` ngoài venv của chính layer | Quy ước 9; tài liệu 02 mục 5.2 |
| 8 | Tải mô hình hay dữ liệu từ nguồn không được plan nêu. (Từ 11/11/2026: bản chuyển đổi của bên thứ ba **được dùng** nếu plan nêu rõ kho, commit và băm tệp) | Tài liệu 02, mục 4.6; nới 11/11/2026 |
| 9 | `git commit`, `git push`, `git add` thay chủ dự án | Chủ dự án commit |
| 10 | Xóa hoặc sửa số đo cũ trong `results/` | Tính truy vết |
| 11 | Sửa test hoặc ngưỡng để làm test qua; nới ngưỡng ở Bảng 7.2 | Tính trung thực của audit |
| 12 | Gửi âm thanh, chữ, nhật ký ra ngoài máy (dịch vụ đám mây) trừ khi plan ghi tường minh | Mục tiêu cốt lõi của dự án |
| 13 | Thêm trường, mã lỗi, điểm giao tiếp hay nhánh xử lý dành riêng cho một tình huống ứng dụng (ví dụ "chế độ họp") | Luật chung của hợp đồng; tài liệu 01 mục 3.5 |

## 7. Hiện trạng

> Mục duy nhất cập nhật mỗi phiên. Ngắn: chỉ trạng thái hiện hành và số tự chạy lại. Lịch sử v1 ở `.plans/history/v1/`; v2 ở `.plans/history/v2/` và `orchestrator_report_v2.md`; v3 ở `.plans/history/v3/` và `.plans/v3/`; v4 ở `.plans/roadmap_v4.md` và `orchestrator_report_v4.md`; v5 ở `.plans/roadmap_v5.md`, `.plans/v5/` và `.plans/v5/debt_5_0_final.md`.

- **Ngày:** 30/11/2026.
- **Bản đã giao:** **5.0.0** (P-015, commit `a96f555`)
  - Bộ cài: `E:\LiveTranslate_build\p015\LiveTranslate-Setup-a96f555-20261129.exe`, 2 205 968 052 B, SHA-256 `c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6`.
  - Nội dung: vi/en/ru/de, 11 gói, ghép câu A2 bật mặc định, giao diện sáng/tối, logo, bộ đệm trước 600 ms khi đổi làn (D19).
  - Kiểm: cài ×5 PASSED; cài đè từ 4.0.1 và từ 593c16c PASSED; `/KEEPDATA` giữ nguyên dữ liệu.
  - Nghiệm thu: chủ dự án đạt toàn bộ trên web (W1–W11) và trên app (A1–A8) ngày 30/11. ITM nhận bộ cài qua Google Drive.
  - Bản trước: 4.0.1 (`9f9f53e`).
- **Hợp đồng:** `data_schema` và `api_contract` **2.8.0**, có các lần làm rõ không đổi số phiên bản, gần nhất ngày 28/11: bộ đệm trước của làn đóng cổng. 21 workflow, 66 điểm giao tiếp, 136 kiểu; `check_contract`: 0 lỗi.
- **Số kiểm thử gần nhất** (Windows, gói thật, ×3 sau lần sửa cuối):
  - engine **2788 passed + 6 skipped** (E-034, 28/11; `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all`, `LT_MODELS_DIR=E:\LiveTranslate_models`; khoảng 33 phút mỗi lần). 3 skip là đo D19 tùy chọn, bật bằng `LT_D19_MEASURE=1`.
  - ui **1729 passed** (U-026).
  - bench **909 + 8 skipped** (B-024b; chạy với `LT_PACKS_DIR` **không** đặt).
  - scripts **403** (S-031).
  - packaging **183** (P-014/P-015).
- **Giới hạn đã biết của 5.0.0:** L1–L11 trong `.plans/v5/debt_5_0_final.md`, tóm tắt trong release notes `.plans/v5/release_notes_5_0_0.md`.
- **Nghiệm thu phần B** (máy ITM, máy Lễ tân): chủ dự án quyết ngày 30/11 **không** đo cấu hình hay RAM từng máy. Chỉ đo khi máy nào chạy bất ổn hoặc người dùng phản hồi không tốt. Ngưỡng Bảng 7.2 trên máy tối thiểu thật vì vậy vẫn **chưa kiểm**.
- **Quy trình:**
  - Không chạy test nạp mô hình song song với làn khác (bài học wave 94).
  - Đóng app đã cài khi chạy test engine.
  - Bench chạy với `LT_PACKS_DIR` không đặt; `packs_all` chỉ chứa zip.
  - Bản dựng `--release` chỉ chạy trên cây sạch. Phiên dựng không sửa mã; sửa mã đặt ở phiên trước, commit rồi mới dựng.
  - `check_scope.py --lanes-file .plans\lanes\<đợt>.toml snapshot` khi cây sạch, trước mọi phiên.
  - Ảnh chụp không vào kho. Không `git worktree`. Không ghi đè log.
- **Git:** quy ước commit ở mục 5 số 15; mốc sạch kiểm bằng `git status --short` trống.
- **Orchestrator:** v1 đóng 04/11, v2 đóng 09/11, v3 đóng 15/11, v4 đóng 20/11, **v5 phát hành 5.0.0 ngày 30/11**. Báo cáo v5 sẽ viết khi chốt tài liệu.

## 8. Bản đồ tài liệu

| Tệp | Nội dung | Khi nào đọc |
|---|---|---|
| `.docs/LiveTranslate_01_TongQuan.md` | Vấn đề, mục tiêu, phạm vi, máy mục tiêu | Lần đầu vào dự án |
| `.docs/LiveTranslate_02_KyThuat.md` | Công nghệ từng khâu, ngưỡng (Bảng 7.2), giấy phép | Khi plan nhắc mục cụ thể |
| `.docs/LiveTranslate_03_QuyTrinh.md` | Lịch, máy thử, dữ liệu thử, cách đo, quy tắc chọn | Khi làm bench, khảo sát, đo |
| `.docs/LiveTranslate_04_PhanRaWorkflow.md` | Phân rã workflow, phân loại, ba chế độ chạy, quyết định đã chốt | Trước khi nhận phiên đầu tiên của một layer |
| `.contracts/*.yaml` | Hợp đồng tối cao | Mỗi phiên, **việc 0** |
| `.plans/roadmap_v5.md`, `.plans/v5_scope.md` (mục 8: kết quả) | Lộ trình và phạm vi v5 (đóng 30/11, đã giao 5.0.0) | Biết dự án đang ở đâu |
| `.plans/v5/debt_5_0_final.md`, `.plans/v5/release_notes_5_0_0.md` | Nợ cuối, giới hạn đã biết L1–L11, release notes | Trước khi mở bản sau |
| `.plans/roadmap_v4.md`, `.plans/v4_scope.md`, `.plans/v4/` | Lộ trình, phạm vi, khảo sát, ngưỡng đã khóa của v4 (đã đóng 20/11) | Khi cần quyết định v4 |
| `.plans/README.md` | Mục lục `.plans/` và bảng dời chỗ tài liệu cũ (`history/v1..v3/`) | Khi tìm tài liệu cũ |
| `.reviews/orchestrator_reports/` | Báo cáo tổng kết của Orchestrator | Orchestrator mới vào dự án |
| `.plans/<layer>/session<NNN>_plan.md` | Việc của phiên | Mỗi phiên |
| `.reviews/prompts/<layer>/session<NNN>_opening_prompt.md` | Lời mở đầu phiên | Đầu phiên |
| `.claude/skills/wca-implementation/` (`SKILL.md`, `00`-`08`) | Quy trình WCA, checkpoint (07), vận hành (08) | Trước khi viết code |
| `.claude/skills/iwca-implementation/` | Quy trình giao diện | Khi làm layer ui |

## 9. Bài học cấp dự án

- **Số đo trên máy phát triển mạnh không đại diện** máy tính phổ thông. Bản trước (Whisper large-v3, GPU) cho độ trễ đẹp nhưng không dùng được trên máy mục tiêu; đó là lý do chuyển sang mô hình chuyên ngôn ngữ chạy CPU. Luôn ghi máy đo và số nhân.
- **Cổng cục bộ ngẫu nhiên làm mất localStorage** → cấu hình giao diện lưu phía engine (quy ước 12).
- **Phạm vi bị bó vào một tình huống làm thiết kế hẹp đi** (bản nháp đầu gắn với cuộc họp) → sản phẩm tổng quát, mọi tình huống chỉ là ví dụ ứng dụng (điều cấm 13).
- **PyInstaller gom mọi thư viện import được**: chỉ một import gián tiếp là PyTorch vào bộ cài → venv sạch cho bản phát hành (quy ước 9).
- **Audit trên cây lấy thẳng từ máy không thấy tệp bị `.gitignore` bỏ qua**: mẫu chung `packs/`, `models/` đã giữ mã của U-003 và B-001 ngoài git suốt nhiều ngày → từ đợt 8, audit dựng cây từ commit (`git archive`) rồi phủ tệp của làn, và so tổng số test với số agent khai.
- **Thiết kế phải đi từ kịch bản sử dụng và đếm số thao tác**: v1 ghi "đổi chiều theo lượt nói" ở tình huống trò chuyện nhưng không ai đếm thao tác (ba thao tác mỗi lượt), người dùng thật phát hiện; cửa sổ phụ đề riêng và trang kiểm tra máy cũng làm xong rồi mới bỏ (tài liệu 01 mục 5.4).
- **Tính năng mới lộ lỗi ngủ sẵn**: lỗi đệm số 0 của `stream_ms` chỉ lộ khi nhận dạng bắt đầu giữa dòng; mỗi thay đổi cách dùng phải có test ở tình huống "bắt đầu giữa chừng" và "chồng nhau".
- **Không xóa cây làm việc tạm (`git worktree remove --force`) khi bên trong còn junction** (17/11): trên Windows git đi xuyên junction và xóa nội dung thư mục đích; `engine\.venv` thật đã mất và phải dựng lại. Luôn `rmdir <junction>` (không `/s`) trước, rồi `git worktree remove` không `--force`.
- **Một giọng ở bộ phát triển có thể chọn sai mô hình** (v4 S5-A, 17/11): Parakeet Unified hơn 2 điểm WER trên giọng chủ dự án nhưng kém hơn trên bộ kiểm tra bốn giọng; WER giữa hai người nói tiếng Việt chênh tới ba lần. Bộ phát triển phải có nhiều giọng trước khi chọn mô hình nhận dạng.
- **Tài nguyên máy cũng là phạm vi dùng chung** (wave 94, 27/11): các làn có tập đường dẫn riêng vẫn làm hết RAM của nhau khi cùng chạy test nạp mô hình thật. App đã cài và engine web cũng ghi vào thư mục dữ liệu thật. Làn có test nạp mô hình phải chạy một mình; đóng app khi chạy test engine.
- **Phép đo phải đúng tình huống dùng thật** (D19, 28/11): G1 chỉ đổi làn ở quãng lặng nên 173/173 đúng làn, nhưng người dùng thật bấm đổi làn sau khi người kia đã nói, và mất đầu câu. Một phân tích chỉ đọc (S-031) rồi một phép đo rẻ (E-033) phát hiện ra trước khi sửa (E-034).
- **Trình điều khiển đo của agent cũng là lời khai** (P-015, 29/11): một lần "trượt" D19 trên bản cài hóa ra là đồng hồ của trình điều khiển lệch khoảng 0,4 s. Đối chiếu với `stream_ms` trong nhật ký engine trước khi coi là lỗi sản phẩm.
- **Người vừa phát triển vừa đánh giá dễ chấm cao hơn thực tế** → phần chọn lựa (60%) và phần kiểm tra (40%) tách theo người nói; phần kiểm tra chỉ dùng một lần.

## Cập nhật mỗi phiên

> Sau khi audit có kết luận: chỉ ghi đè mục 7; sửa mục khác khi hợp đồng đổi, có quy ước hoặc điều cấm mới, hoặc đổi cấu trúc dự án. Chỉ ghi số tự chạy lại. Đọc lại tệp sau khi ghi.
