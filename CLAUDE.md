# CLAUDE.md — Live Translate

> Tệp này do Orchestrator sở hữu. Coding agent chỉ đọc, không sửa. Gốc dự án: `E:\LiveTranslate`. Phiên bản 1.0 (chính thức), 20/10/2026.

## 1. Dự án là gì

Live Translate là công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy: nghe qua micro, chuyển thành chữ, dịch sang ngôn ngữ người dùng chọn (hoặc giữ nguyên ngôn ngữ ở chế độ chỉ phụ đề), hiện phụ đề ngay khi người nói đang nói. Không gửi âm thanh hay chữ ra ngoài.

- **Tổng quát, không gắn tình huống:** dùng được cho học tập, thuyết trình, hội thảo, họp, gọi video, trò chuyện, phát trực tiếp, phụ đề hỗ trợ tiếp cận. **Không viết code, trường dữ liệu hay nhánh xử lý dành riêng cho một tình huống nào** (luật chung cuối cùng của hợp đồng).
- **Người dùng:** cá nhân hoặc tổ chức; phát miễn phí, phi thương mại (đồ án thực tập, TUI Blue).
- **Máy mục tiêu:** Windows 10/11, máy tính phổ thông chỉ có CPU (4-6 nhân, 8-16 GB RAM), không card đồ họa, không quyền admin, có thể không có mạng.
- **Thứ tự làm:** chuỗi xử lý chạy không giao diện → **ứng dụng web** (engine là dịch vụ cục bộ, giao diện mở trong trình duyệt) → độ bền → **đóng gói thành ứng dụng Windows sau cùng**.
- **Công nghệ chốt:** Python 3.11; sherpa-onnx (VAD Silero + nhận dạng); CTranslate2 (dịch, envit5 int8); sounddevice + soxr; FastAPI cục bộ + WebSocket; pywebview/WebView2; React + TypeScript (Vite); PyInstaller onedir + Inno Setup cài theo người dùng.
- **Ngoài phạm vi bản đầu:** điện thoại/macOS/Linux, GPU, thu âm thanh hệ thống, nhiều micro, phân biệt người nói, tự nhận ngôn ngữ, ngôn ngữ thứ ba, phát phụ đề qua mạng cho máy khác, tải gói qua mạng.
- **Ngôn ngữ làm việc:** trao đổi và tài liệu bằng tiếng Việt; thuật ngữ kỹ thuật, tên biến, tên hàm, thông điệp commit bằng tiếng Anh.

## 2. Kiến trúc và layer

Dự án theo WCA (Workflow-Centric Architecture); giao diện theo iWCA. Skill nằm ở `.claude/skills/` — **đọc skill tương ứng trước khi viết code** (xem điều cấm 1).

| Layer | Thư mục | Ngôn ngữ | Vai trò | Trong bộ cài |
|---|---|---|---|---|
| engine | `engine/` | Python 3.11 | Thu âm, VAD, nhận dạng, dịch, gói ngôn ngữ, kiểm tra máy, nhật ký, phục vụ giao diện | Có |
| ui | `ui/` | React + TypeScript | Phụ đề, cài đặt, quản lý gói, kiểm tra máy, giấy phép; chạy trong trình duyệt (chế độ web), sau cùng trong cửa sổ pywebview | Có (trang đã biên dịch) |
| bench | `bench/` | Python 3.11 | Phát lại dữ liệu thử, chấm điểm, tạo gói mô hình | **Không** |
| (ngoài layer) | `scripts/` | Python | Script khảo sát mô hình, chạy riêng, venv riêng | Không |

- Mỗi layer có một Main (composition root): đọc cấu hình, tạo và ráp các workflow, quản lý vòng đời. Main không chứa logic nghiệp vụ và không gọi workflow lúc chạy.
- Bên trong workflow có năm lớp: Configs, Entities, Adapters, Services, Routers. Quy tắc từng lớp ở skill.
- Layer chỉ nói chuyện với nhau qua điểm giao tiếp đã khai báo trong `.contracts/api_contract.yaml`. ui là bên gọi `external` của engine (127.0.0.1, cổng ngẫu nhiên, token phiên, kiểm Host/Origin); bench gọi engine bằng tiến trình con (`engine replay`, `engine replay-web`, `engine import-pack`).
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
  cross_cutting/             # native_dialogs (chặng 4)
  tests/                     # pytest; tests/contract/ đối chiếu hình dạng với hợp đồng
  requirements.txt           # thư viện chạy, ghim chính xác (vào bộ cài)
  requirements-dev.txt       # pytest, pyyaml... (không vào bộ cài)
  .venv/                     # môi trường ảo của engine (không vào git)
```

Chạy: `engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...`. `engine/engine.py` và `engine/engine.pyproj` là khung Visual Studio, không động tới. Workflow nền tảng không có `routers.py`.

## 3. Nguồn sự thật và thứ bậc

Khi hai nguồn mâu thuẫn, nguồn đứng trên thắng:

1. `.contracts/data_schema.yaml` và `.contracts/api_contract.yaml` — bản **1.2.0** (duyệt 26/10, thay đổi mở rộng của 1.1.0), `approved`, mọi Điều khoản `locked`. Thay đổi phá vỡ chỉ được làm sau khi Orchestrator mở lại Điều khoản và chủ dự án đồng ý.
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
| `.docs/` | Tài liệu thiết kế bản 1.1: 01 Tổng quan, 02 Kỹ thuật, 03 Quy trình; 04 Phân rã workflow bản 1.0 | Orchestrator | Đọc |
| `.contracts/` | `data_schema.yaml`, `api_contract.yaml`, `tools/check_contract.py` | Orchestrator | Đọc. **Không sửa, kể cả khi thấy lỗi** — báo cáo |
| `.plans/` | `roadmap.md`; `.plans/<layer>/session<NNN>_plan.md`; khung `plan_skeleton.md` và `plan_skeleton_v2.md`; `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml`, `ownership.md` (vận hành song song) | Orchestrator | Đọc plan của phiên mình |
| `.reviews/prompts/<layer>/` | Prompt mở đầu từng phiên | Orchestrator | Đọc |
| `.reviews/audits/<layer>/` | Biên bản audit từng phiên | Orchestrator | Không đọc trước khi phiên kết thúc (tránh viết cho qua audit) |
| `.reviews/orchestrator_reports/` | Báo cáo của Orchestrator cho chủ dự án | Orchestrator | Không đọc |
| `engine/` | Code layer engine (đã đổi tên từ `Backend/` ngày 20/10) | Coding agent engine | **Ghi**, chỉ khi plan của phiên giao layer engine |
| `ui/` | Code layer giao diện (Vite, React, TypeScript; `node_modules/` không vào git) | Coding agent ui | **Ghi**, chỉ khi plan giao layer ui |
| `bench/` | Code layer bench | Coding agent bench | **Ghi**, chỉ khi plan giao layer bench |
| `scripts/` | Script khảo sát mô hình (`scripts/survey/`) và công cụ thu dữ liệu thử (`scripts/dataset_tools/`), mỗi thư mục một venv riêng | Coding agent khảo sát | **Ghi**, chỉ trong thư mục con mà plan của phiên giao. |
| `packaging/` | Script dựng bản chạy di động/bộ cài (PyInstaller spec, kiểm khói, `portable_kit/`, `requirements-build.txt`); đầu ra dựng nằm ngoài kho (`E:\LiveTranslate_build\`) | Coding agent đóng gói | **Ghi**, chỉ khi plan giao (P-001a trở đi) |
| `results/` | Số đo thô (`*.jsonl`, báo cáo) — đầu ra của khảo sát và bench | Agent chạy phép đo; không sửa tay | Ghi thêm tệp mới theo plan; **không sửa hay xóa số đo cũ** |
| `LiveTranslate.slnx`, `engine/engine.pyproj` | Khung Visual Studio | — | Không động tới |
| `.gitignore`, `.gitattributes` | Cấu hình git | Chủ dự án | Đọc |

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
| 6 | Chế độ bình thường: không ghi âm thanh, không ghi chữ nhận dạng/bản dịch ra đĩa hay nhật ký | Tiêu chí 8, Bảng 7.1 tài liệu 02 |
| 7 | Đo thời gian bằng đồng hồ đơn điệu; mốc so với giao diện dùng đồng hồ hệ thống | Đổi giờ máy không làm sai số đo |
| 8 | Mọi phép đo hiệu năng chạy chỉ bằng CPU, ghi phiên bản thư viện, CPU, RAM vào nhật ký; số đo giả lập (giới hạn nhân) phải ghi rõ là giả lập | Số đo trên máy phát triển mạnh không đại diện máy tính phổ thông |
| 9 | Engine dùng venv sạch chỉ chứa thư viện đã ghim; bench và khảo sát dùng venv riêng | PyInstaller gom mọi thứ import được; PyTorch lọt vào làm bộ cài phình hàng trăm MB |
| 10 | Mỗi phiên kết thúc bằng khối checkpoint (giao thức 07) và báo cáo đúng khuôn của plan | Bàn giao giữa các phiên |
| 11 | Chỉ báo "xong" khi đã tự chạy lệnh kiểm trong plan và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm" | Lời báo cáo là lời khai |
| 12 | Giao diện không lưu cấu hình bằng localStorage; dùng `manage_settings` của engine. Token giữ trong sessionStorage | Cổng cục bộ đổi mỗi lần chạy nên origin đổi, localStorage mất |
| 13 | Mọi điểm giao tiếp HTTP/WebSocket kiểm token, Host và Origin ở Routers; chỉ bind 127.0.0.1 | Ở chế độ web, trang web lạ trong cùng trình duyệt có thể gọi vào máy chủ cục bộ |
| 14 | Code chạy được ở chế độ `web` không được phụ thuộc pywebview hay `native_dialogs`; tệp đi qua tải lên/tải về | Web làm trước, đóng gói sau cùng; chế độ ứng dụng chỉ thêm vỏ |
| 15 | **Commit do chủ dự án làm, sau khi phiên coding xong và Orchestrator audit xong.** Mỗi phiên tối đa hai commit: `CAC: <tóm tắt>` (thư mục agent ghi: `engine/`, `ui/`, `bench/`, `scripts/`, `results/`) rồi `OAC: <tóm tắt>` (thư mục Orchestrator ghi: `.contracts/`, `.plans/`, `.reviews/`, `.docs/`, `CLAUDE.md`, `.gitignore`). Tiền tố: CAC = Coding Agent Commit, OAC = Orchestrator Agent Commit. Agent không `git add`/`commit`/`push` | Mốc git sạch sau mỗi lần audit; lịch sử tách rõ ai viết gì; phục vụ truy vết |
| 16 | Cài thư viện vào venv bằng pip của Python hệ thống, đích là venv: `py -3.11 -m pip --python <venv>\Scripts\python.exe install -r <requirements>`. Không dùng `--trusted-host`, không tắt kiểm chứng chỉ | Diệt virus trên máy phát triển chặn HTTPS bằng chứng chỉ riêng; pip cũ trong venv báo `CERTIFICATE_VERIFY_FAILED` (E-001, S-003) |
| 17 | Phiên coding mặc định chạy **cục bộ** trên máy Windows của chủ dự án (Windows Terminal trong `E:\LiveTranslate`), kết quả nằm trong cây làm việc. Chạy trên đám mây chỉ khi **chủ dự án báo trước** để Orchestrator chuẩn bị: prompt ghi rõ môi trường, agent push nhánh phụ `claude/...` (không đụng `master`), Orchestrator audit trên nhánh rồi ghi mã đã audit vào cây cục bộ, chủ dự án chạy lại test trên Windows trước khi commit `CAC:` | S-004: agent chạy trên Linux/Python 3.13 trong container ngoài kế hoạch, mã không có trên máy; chủ dự án chốt 23/10 cách phối hợp khi dùng cloud |

## 6. Điều cấm

| # | Điều cấm | Nguồn gốc |
|---|---|---|
| 1 | Viết code sản phẩm khi hợp đồng không ở `approved`, hoặc ngoài phạm vi plan; viết code mà chưa đọc skill WCA/iWCA tương ứng | Quy trình 2.1; skill |
| 2 | Sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md` | Phân quyền mục 4 |
| 3 | Tự bịa giá trị, điểm giao tiếp, mã lỗi chưa có trong hợp đồng | WCA, quay lui về Giai đoạn 2 |
| 4 | Fabricate dữ liệu thử, số đo, kết quả chạy, hay đoạn âm thanh "mô phỏng" thay cho dữ liệu thật | Quy trình Phần 4; audit bước "tự chạy lại" |
| 5 | Dùng thành phần có giấy phép không cho doanh nghiệp dùng làm mặc định: Zipformer-vi 30M, moonshine-base-vi, ChunkFormer, NLLB-200 (chỉ so sánh trong bench), TEN VAD, VinAI Translate | Tài liệu 02, Bảng 6.1 |
| 6 | Dùng GPU, CUDA, `torch`, `faster-whisper`/Whisper làm lõi engine; PyInstaller `--onefile` hay UPX; bind địa chỉ khác 127.0.0.1 | Tài liệu 02, mục 4.3, 4.8 và 4.12 |
| 13 | Thêm trường, mã lỗi, điểm giao tiếp hay nhánh xử lý dành riêng cho một tình huống ứng dụng (ví dụ "chế độ họp") | Luật chung của hợp đồng; tài liệu 01 mục 3.5 |
| 7 | Cài thư viện vào Python toàn cục; chạy `pip install` ngoài venv của chính layer | Quy ước 9; tài liệu 02 mục 5.2 |
| 8 | Tải mô hình hay dữ liệu từ nguồn không được plan nêu; dùng bản chuyển đổi mô hình của cá nhân trên mạng | Tài liệu 02, mục 4.6 |
| 9 | `git commit`, `git push`, `git add` thay chủ dự án | Chủ dự án commit |
| 10 | Xóa hoặc sửa số đo cũ trong `results/` | Tính truy vết |
| 11 | Sửa test hoặc ngưỡng để làm test qua; nới ngưỡng ở Bảng 7.2 | Tính trung thực của audit |
| 12 | Gửi âm thanh, chữ, nhật ký ra ngoài máy (dịch vụ đám mây) trừ khi plan ghi tường minh | Mục tiêu cốt lõi của dự án |

## 7. Hiện trạng

> Mục duy nhất cập nhật mỗi phiên. Chỉ ghi số tự chạy lại.

- **Ngày:** 02/11/2026.
- **Hợp đồng:** `data_schema` 1.3.0, `api_contract` 1.3.0 (**chủ dự án duyệt 02/11**, chỉ mở rộng của 1.2.0: `session_transcript` + `GET /subtitles/transcript`; bỏ khóa fragment `view=subtitles_only`; `assess_machine` đo lại một lần khi `below_minimum`) — `approved`, mọi Điều khoản `locked`. 18 workflow, 58 điểm giao tiếp, 103 kiểu. `check_contract.py`: 0 lỗi. Test đối chiếu hợp đồng của engine và ui **đỏ có chủ đích** ở phần 1.3.0 cho tới khi E-012, U-006e xong. (1.2.0: duyệt 26/10, quyết định từng mục `.plans/contract_1_2/decisions.md`.)
- **Chặng:** 0 → 1. Cổng 0a (kỹ thuật) **đạt 22/10**; Cổng 0b (mô hình, O-3) chờ D-1a và S-002. Code engine bắt đầu với bộ mô hình tạm (roadmap 1.1). Thứ tự chặng: chuỗi xử lý → ứng dụng web → độ bền → đóng gói và phát hành.
- **Số kiểm thử:**
  - engine 2021 + 34 bỏ qua (sau E-009b, Linux, tự chạy lại 3/3, 30/10; tổng 2056 = số agent trên Windows). Còn 1 test đỏ chỉ do Linux (`test_web_engine_process_end_to_end`, F1). Đầu-cuối mô hình thật 21/21.
  - ui 944 (sau U-004, `npm run check` ×3, 30/10; cần 4 tệp `ui/src/screens/pages/packs/` trước đây bị `.gitignore` bỏ qua).
  - bench 606 + 12 bỏ qua (sau B-004, tự chạy lại 3/3 trên Linux, 30/10; tổng 618 = số agent); công cụ thu dữ liệu 43 (tự chạy lại 3/3 trên Python 3.11, 23/10).
- **E-009e (30/10): audit Đạt** (`audit_engine_session014.md`). `engine/cross_cutting/process_qos.py`: engine tự tắt điều tiết thực thi (EcoQoS) của chính nó lúc khởi động, Main gọi một lần; `apply_to_parent=false` (không cần). Tôi tự chạy: 26 test qua trên Linux, 12/12 phép cắn bị bắt. Chủ dự án thử tay 8 lượt (cạnh nhau, Edge che, Notepad che), không `apply_m1.py`: cả 8 `recommended`, chốt câu 820-867 ms, trung vị `decode` en 281-313 ms ở mọi lượt (trước: 1150-1700 ms khi bị che). Nguyên nhân gốc lỗi đo sai: Windows hạ tốc độ tiến trình khi cửa sổ cmd chạy nó bị che. Agent vá test (hạn chờ e2e 120→300 s; test đường dẫn `skipif` ngoài Windows) và khai e2e 21/21; chờ Orchestrator chạy lại khi commit. Chưa kiểm: kiểu chạy từ `engine.exe` (E-010/P-001).
- **31/10:** O-3 chủ dự án duyệt (`.plans/o3/decision.md`): giữ Zipformer-vi, Parakeet, envit5; không thêm mô hình dấu câu; WER en 14,2% **chưa đạt** ngưỡng 12% (một giọng không bản ngữ; chọn (a): giữ ngưỡng, đối chiếu thêm bộ thử công khai sau); bộ nhớ đỉnh engine chưa đo (ước lượng 2,3 GB > 2 GB mức tối thiểu); Cổng 0b đạt có điều kiện. Hợp đồng giữ 1.2.0, mục 22-24 hoãn vào U-006. Bỏ D-1b (một giọng). **P-001a audit Đạt** (`audit_packaging_p001a.md`): tôi tự kiểm zip (SHA-256 khớp, không tệp cấm, một onnxruntime, đủ VC++), test frozen 7 passed, 5/6 phép cắn bị bắt (M5 tương đương). F1: dịch hỏng khi thư mục dữ liệu có dấu (sentencepiece) → E-009f. Máy thử: máy công ty, phiếu `.plans/owner/gate2_checklist.md`.
- **Đợt 13 (31/10): E-009f ∥ S-005 ∥ S-006, cả ba Đạt.** E-009f (`audit_engine_session015.md`): `translate_text` nạp SentencePiece bằng `model_proto` (bytes); e2e vi→en, en→vi dưới `data_root` có dấu và dấu cách; bộ engine 2100 passed + 2 skipped ×3 trên Windows (lời khai); tôi tự chạy test giả ×3 và 6/6 phép cắn bị bắt. F1 thấp: một test cũ đỏ trên console cp1258 (cần `PYTHONUTF8=1`). S-005 (`audit_scripts_session008.md`): `scripts/log_tools/latency_from_log.py` (thư viện chuẩn); tôi chạy trên nhật ký B-004 thật, trùng từng số bảng bench (384/727, 759/1169, 1211/2823 ms); 7/8 phép cắn bị bắt (1 tương đương). Ở máy thử: ≥ 20 câu mỗi phiên, ghi tay chiều dịch (đã ghi vào `gate2_checklist.md`). S-006 (`audit_scripts_session009.md`): Parakeet trên LibriSpeech test-clean **1,93 %** [1,78; 2,09] (thẻ NVIDIA 1,69 %), tôi tái lập đúng 1015/52 576 bằng mã riêng; chuỗi chấm S-002 không lỗi hệ thống. Dạng rút gọn chỉ giải thích 1,2 điểm (D-1a 14,2 → 13,0 %). Khoảng D-1a [10,2; 18,4] chứa 12 %: "chưa đạt" là ước lượng điểm, một giọng.
- **Bộ nhớ engine (đo tay 31/10, máy 32 GB, còn trống ~15 GB):** đỉnh RAM **1894 MB** (< 2048, dư ~7 %), RAM hiện tại 1331 MB, bộ nhớ giữ chỗ 4094 MB (bộ chuyển tiếp venv 5 MB là tiến trình cha). Không mở E-009g bắt buộc (ưu tiên thấp). **Đợt 14 (31/10): S-007 Đạt** (`audit_scripts_session010.md`): công cụ cho B-005 (`scripts/soak/`); 40 test ×3 và 10/10 phép cắn của tôi; bộ dữ liệu 3,14 giờ kiểm trực tiếp (0 đoạn `test`, 210 tệp âm thanh trùng byte). Lượt 3 giờ do chủ dự án chạy (4 nhân giả lập, vi→en); chú ý F1: bench chỉ đo phiên `cli` một chiều (~600 MB), nên R3 chỉ chứng minh không rò rỉ, không chứng minh ngưỡng 2 GB.
- **B-005 lượt 3 giờ (31/10, 14:40-17:48): Đạt** (`audit_b005_soak_run.md`). Máy phát triển, 4 nhân giả lập, vi→en, `cli`, mã `ac4f12d`. Tôi tính lại độc lập từ nhật ký thô, trùng công cụ: p95 chốt câu 625 → 656 ms (×1,05), p95 dịch 750 → 766 ms (×1,02), median RSS 670 → 698 MB (×1,04, bão hòa, không rò rỉ), 0 chunk mất, 0 lỗi, 11 091 mẫu, CPU p95 14 %. Chưa kiểm: máy mức tối thiểu thật; mã thoát bench chưa ghi (bằng chứng gián tiếp là 0); bộ nhớ web hai chiều 3 giờ; bài thử nhiễu và hai thanh RAM (phần còn lại của B-005).
- **Việc vừa xong:** tài liệu 01-03 bản 1.1; tài liệu 04 bản 1.0; hợp đồng 1.0.0; roadmap 1.0; phiên khảo sát S-001 (agent xong 20/10: 300 + 24 + 12 dòng đo, 15 mô hình, bản chụp giấy phép). Audit S-001 **bản cuối (21/10): Đạt có điều kiện**. Chạy lại 3 lần: 7/11 ô lệch ≤15%; 4 ô vượt đã giải thích hoặc đặt ngoặc trong bảng sửa số (audit mục 9.3, trích số theo bảng đó); quá tải luồng tái lập và nặng hơn lần đầu. Điều kiện giấy phép (Zipformer-vi, envit5) đã đóng bằng quyết định 22/10: chấp nhận theo thẻ model card, không hỏi tác giả (doc 04 Phần 5 số 13).
- **S-001b (22/10):** đo xong 100 dòng (ASR 37, dịch 33, đồng thời 30) trên 5 bộ nhân giả lập. Audit cuối **Đạt có điều kiện**; chạy lại 10 ô × 3 lần: 7/10 lệch ≤15%, 3 ô đã giải thích (audit `audit_scripts_s001b.md` mục 3, trích số theo bảng errata). Quy tắc chia luồng (R1-R6, mục 5 audit): nhận dạng 1 luồng khi chạy cùng dịch, dịch ≤ min(3, CPU logic − 1) cùng nhận dạng, dịch riêng ≤ 4, không tắt chờ bận. Giới hạn: đo ở tải bão hòa, bộ nhân giả lập.
- **Tồn đọng chính:** dữ liệu thử thật (D-1); máy thử; O-3 (mô hình mặc định). Rủi ro chấp nhận: giấy phép Zipformer-vi và envit5 chỉ theo thẻ, xác minh lại trước phát hành doanh nghiệp. Đã xong (21/10): đổi tên `.reviews/*/backend` thành `engine`; gỡ `.venv/` khỏi git và khỏi lịch sử GitHub; dọn di sản GPU (`scripts/*.py|txt` cũ, `results/vram.jsonl`); chuyển `claude_md_skeleton.md` vào `.plans/`.
- **Git:** nhánh `master` = `origin/master`; quy ước commit ở mục 5 số 15 (`CAC:`/`OAC:`); mỗi lần commit sau audit, mốc sạch kiểm bằng `git status --short` trống. Sau S-001: 1 commit `CAC` và các commit `OAC`.
- **E-001 và S-003 (22/10):** chạy song song lần đầu, không xung đột. Audit: E-001 **Đạt** (`audit_engine_session001.md`; F1-F3 chuyển phiên sau: nhật ký không được làm sập chuỗi xử lý khi lỗi đĩa, test khóa luồng, bench gọi `--mode cli`); S-003 **Đạt có điều kiện** (`audit_scripts_session005.md`; điều kiện: micro phải thu được tiếng khi nói, đỉnh ≥ −30 dBFS).
- **D-1a (22/10 16:09):** kịch bản 200 câu (`.plans/owner/d001_script.jsonl`) chủ dự án đã duyệt; thu **một người nói, nhiều sắc thái** (kế hoạch D-1 mục 11); phần chọn lựa/kiểm tra tách theo câu. Kết luận O-3 sẽ chỉ chắc cho một giọng (rủi ro trong roadmap, D-1b thu thêm người).
- **S-004 (23/10):** audit **Đạt** (`audit_scripts_session006.md`): 43 test ×3 trên Python 3.11, số liệu chia 60/40 tự tính lại khớp, 11/14 phép cắn bị bắt (F-a, F-b nhẹ). Agent chạy ở đám mây; chủ dự án cho push nhánh phụ `claude/dataset-tools-session-006-7ftabi`; Orchestrator ghi 6 tệp đã audit vào cây cục bộ. Quy ước 17 từ đây.
- **O-6 (23/10):** khung vận hành song song xong: `.plans/lanes.md`, `lanes.toml`, `ownership.md`, `plan_skeleton_v2.md`, prompt và audit khung v2, công cụ `.reviews/tools/check_scope.py` (12 test, 3 phép cắn bị bắt). Mục 4b.
- **S-004 đã commit và push (23/10)**; pytest trên Windows: 43 passed. Chủ dự án chốt: lần sau chạy cục bộ; cloud khi nào dùng sẽ báo trước.
- **E-002 ∥ E-003 (23/10):** chạy song song cục bộ lần đầu. Audit: E-003 **Đạt** (`audit_engine_session003.md`); E-002 **Đạt có điều kiện** (`audit_engine_session002.md`: F1 gói đã gỡ sống lại sau khởi động lại, F2 zip có mục thư mục bị từ chối — đã tái hiện); tích hợp **Đạt có điều kiện** (`audit_engine_integration_e002_e003.md`). Tự chạy lại: E-002 260 ×3, E-003 136 + 2 skipped ×3, cả bộ 408 + 2 skipped; `engine import-pack` thật chạy được; 34 phép cắn Orchestrator: 30 bị bắt, 4 sống sót (đã phân loại).
- **E-002b (23/10):** audit **Đạt** (`audit_engine_session002b.md`): F1 và F2 đóng; tự chạy lại cả bộ ×3 = 437 passed + 2 skipped; 10/12 phép cắn bị bắt, 2 sống sót đều tương đương; `import-pack` thật với zip có mục thư mục chạy được. Điều kiện của E-002 hết hiệu lực.
- **Soạn trước chặng 1 (23/10, chủ dự án yêu cầu):** plan + prompt B-001, E-004 (đợt 1), E-005, B-002 (đợt 2), E-006, B-003 (đợt 3), S-002, P-000; lịch đợt ở roadmap 1.2. Orchestrator đã chạy thật sherpa-onnx 1.13.8 với Zipformer-vi, Parakeet, Silero trong sandbox: `model_type` mặc định `'transducer'` làm Parakeet hủy tiến trình, phải truyền `model_type=""`; `max_speech_duration` của VAD không cắt cứng; numpy 1.26.4 dùng được (ghi trong plan E-004).
- **Đợt 1 (23/10): B-001 ∥ E-004.** Audit: B-001 **Đạt** (`audit_bench_session001.md`: 163 + 6 bỏ qua ×3; dựng lại độc lập trên Linux ra **cùng sha256 zip**; bốn gói nhập được và chạy được); E-004 **Đạt** (`audit_engine_session004.md`: 96 + 5 ×3, test mô hình thật 5/5 với chữ và mốc trùng từng ms bản Windows; 20/20 phép cắn bị bắt); tích hợp **Đạt** (`audit_engine_integration_wave1.md`: engine 529 + 7, bench 163 + 6). F1: test `capture_audio` 48 kHz chập chờn từ E-003 (test sai, mã đúng) — giao E-005 Việc 6b. Luật L10 (không giết tiến trình theo mẫu) thêm vào `lanes.md`.
- **Đợt 2 (23/10): E-005 ∥ B-002.** Audit: E-005 **Đạt** (`audit_engine_session005.md`: 186 + 6 ×3, test mô hình thật 6/6 với gói `mt-envit5`, thí nghiệm ký hiệu `TERM{n}` 30/30 hai chiều tái lập, 18/18 phép cắn của Orchestrator bị bắt, test chập chờn F1 sửa: bản cũ 25/30, bản mới 30/30); B-002 **Đạt** (`audit_bench_session002.md`: 319 + 10 ×3, chạy thật `bench run` qua Main với engine giả trên bộ dữ liệu do `dt.py` sinh, mốc `clip_offsets` trùng WAV ghép từng ms, 17/21 phép cắn bị bắt, 4 sống sót nhẹ); tích hợp **Đạt** (`audit_engine_integration_wave2.md`: engine 715 + 13, hợp đồng 0 lỗi). Giao B-003 Việc 0b: `cpu_percent` chia theo nhân giả lập (lỗi của plan R6), bảng biến `LT_*`, `build_pack` kiểm tệp từ vựng, test khoảng lặng cuối. Hai điểm hợp đồng (gói dự phòng, `glossary_enabled`) vào `.plans/contract_1_2_backlog.md`. Chưa kiểm: `venv\Scripts` + affinity trên Windows, `bench run` với `engine replay` thật (sau E-006).
- **Đợt 3 (23/10): E-006 ∥ B-003.** Audit: E-006 **Đạt** (`audit_engine_session006.md`: làn 192 ×3, cả bộ 875 + 17 ×3; `engine replay` đầu-cuối thật vi→en, vi→vi, `log_text=false` do Orchestrator tự viết và chạy; 25/28 phép cắn bị bắt, C5 và C6 sống → điều kiện E-007); B-003 **Đạt** (`audit_bench_session003.md`: 503 + 11 ×3; chuỗi thật `bench run` → `engine replay` → `bench summarize` lần đầu, WER 2/26 và CER 6/87 khớp tính tay, `cpu_percent` 99,7 % ở giả lập 1 nhân; 19/20 phép cắn bị bắt, B16 sống); tích hợp **Đạt** (`audit_engine_integration_wave3.md`). Lỗi ranh giới do plan B-002 của Orchestrator: `run_manifest.engine_version` nuốt cả `session_start.detail` → phiên B-003b (`.plans/bench/session003b_plan.md`) sửa trước khi đo bench thật. Backlog 1.2.0 thêm 3 mục. Chưa kiểm: en→vi Parakeet, COMET thật, Ctrl+C và affinity trên Windows.
- **24/10:** đợt 3 đã commit và push. **B-003b: Đạt** (`audit_bench_session003b.md`: bench 509 + 11 ×3 tự chạy lại; 6/7 phép cắn bị bắt, M7 tương đương; chuỗi thật với engine E-006: `engine_version = 0.1.0`, báo cáo "không rõ người nói"). Orchestrator tách E-007 thành **E-007a** (máy chủ web + HTTP + `manage_settings`; plan `.plans/engine/session007_plan.md`, prompt xong) và **E-007b** (WebSocket phụ đề; plan soạn sau audit E-007a). Lưu ý thiết kế: `start_session` trả 503 cho tới khi E-008 làm hồ sơ máy, nên engine web chạy thật chưa bắt đầu được phiên.
- **E-007a (24/10):** audit **Đạt** (`audit_engine_session007.md`): làn 610 ×3, cả bộ 1348 + 20 ×3, hợp đồng 0 lỗi; máy chủ thật (`--mode web`) thăm dò 401/404/traversal/thân quá lớn/tải lên/SIGINT và SIGTERM thoát 0/cài đặt còn sau khởi động lại; Chromium thật: gọi chéo origin kèm token và iframe đều bị chặn; 33 phép cắn, 28 bị bắt, 5 sống đã phân loại; khóa C5/C6 của E-006 bị bắt (điều kiện E-007 đóng). F1 (thư viện kéo theo chưa ghim) và F2 (certifi dev) chuyển E-007b. `POST /session/start` trả 503 cho tới E-008 (đúng thiết kế). Chưa kiểm (Windows): `SO_EXCLUSIVEADDRUSE` với cổng bận thật, mở trình duyệt thật, Ctrl+Break.
- **E-007b (24/10):** audit **Đạt** (`audit_engine_session008.md`): làn 768 ×3, cả bộ 1475 + 21 ×3, hợp đồng 0 lỗi; venv sạch khớp ghim (`wsproto 1.3.2`, không `websockets`); WS thật (bắt tay, 400/403 trước accept, trần 16, thay cùng `client_id`, 1009, ack, tắt 1001) và Chromium thật chặn chéo origin; F4 đo lại: người nhận chậm không kéo thời gian phát (p99 vài ms, cùng bậc đối chứng); 22/26 phép cắn bị bắt, 4 sống đã phân loại (W02/W06/L03 dư thừa có chủ đích, ghép bị bắt; L04 nén chưa khóa → F2). F1 README hỏng, F2 test nén chuyển E-008. Chưa kiểm (Windows/mô hình thật): e2e mô hình thật, cổng bận, trình duyệt thật, Ctrl+Break.
- **Đợt 5 (24/10): E-008 ∥ U-001.** Audit: E-008 **Đạt có điều kiện** (`audit_engine_session009.md`: cả bộ 1703 + 25 ×3, 26/27 phép cắn; máy chủ web thật: start 503 → assess không đoạn mẫu 404 → assess 200 sau 47 s (2 nhân, `minimum`) → dùng lại hồ sơ 0,0 s → phiên 200 → assess khi đang phiên 409. **Điều kiện C1:** hiệu chuẩn gộp bằng trung vị của 2 câu/đoạn nên dễ dãi hơn p95 của Bảng 7.2 (đo thật: en finalize {1714, 948} → 1331 thay vì 1714, đổi mức máy); lỗi plan của Orchestrator → E-009 sửa); U-001 **Đạt** (`audit_ui_session001.md`: `npm ci` + `npm run check` ×3, 166 test, 13/15 phép cắn; F1 lint cho `localStorage` trong adapters, F2, F3 → U-002); tích hợp **Đạt** (`audit_engine_integration_wave5.md`: engine web thật + `ui/dist` trong Chromium thật: fragment xóa, chỉ `sessionStorage`, phiên vi→en 23 khung = 23 `ui_rendered`, token không có trong nhật ký/console). `check_scope.py` sửa in UTF-8 (console cp1258). Backlog 1.2.0 thêm mục 10-14.
- **D-1a (25/10):**
  - Đã thu: `ds-clean` 200 câu (120 `selection` / 80 `test`, 17,5 phút), `ds-terms` 50, `ds-calibration` 2.
  - Orchestrator kiểm hình dạng bằng `validate_dataset` của bench: ok.
  - Điều kiện thu: micro laptop Realtek 44,1 kHz, ngồi cách 30 cm, âm lượng thu 85%, đỉnh khoảng -15 đến -9 dBFS.
  - Còn lại: 6 bộ thử khó, `ds-silence`, và hai đoạn hiệu chuẩn của engine.
- **Đợt 6 (25/10): E-009 ∥ U-002.**
  - E-009 **Đạt** (`audit_engine_session010.md`). C1 của E-008 đóng: phép gộp lấy giá trị lớn nhất, kiểm trên mô hình thật (vi {574, 528}, en {1482, 538}). Chẩn đoán không có chữ, không có token. 19/22 phép cắn bị bắt.
  - Sửa lời audit E-008: chênh của lần dịch đầu là do độ dài câu, không do mô hình nguội.
  - U-002 **Đạt** (`audit_ui_session002.md`): 507 test; 15/18 phép cắn bị bắt. Phát hiện: F2 của U-001 khai đã có test nhưng chưa có; đường khởi động có thể đo lại máy mà không test nào đỏ.
  - Tích hợp **Đạt** (`audit_engine_integration_wave6.md`): hai thẻ trong Chromium thật, 23/23 `ui_rendered` mỗi thẻ, ack sau khi vẽ 22-51 ms.
  - Backlog 1.2.0 thêm mục 15-19; mục 18 chặn B-004.
- **O-7 (26/10): hợp đồng 1.2.0, đã duyệt và kích hoạt** (chép vào `.contracts/` 26/10 sau khi U-003 audit Đạt). Chủ dự án cũng đồng ý: đợt 8 ba làn, B-004 dùng `playwright` với Edge có sẵn.
  - `check_contract.py`: 0 lỗi, 18 workflow, 57 điểm (+4), 102 kiểu (+5). Chỉ có thay đổi mở rộng.
  - Bộ kiểm thêm một luật (input phải khớp kiểu output của bên gửi). Cắn thử 6 lần: luật mới bắt cả 6, bộ cũ bỏ lọt 2.
  - 17/21 mục backlog vào 1.2.0 (20, 21 thêm sau audit U-003); 3, 8 đóng; 7 hoãn tới E-010; 14 hoãn (Orchestrator tự tính hai cách ở audit đợt 8).
- **Đợt 8 soạn xong (26/10): E-009b ∥ U-004 ∥ B-004** (ba làn, `.plans/lanes/wave8.toml`, `ownership.md` mục 2g). Plan: `.plans/engine/session011_plan.md`, `.plans/ui/session004_plan.md` (rà lại sau audit U-003), `.plans/bench/session004_plan.md`; ba prompt ở `.reviews/prompts/`. Lệnh mới `engine replay-web` là giao diện E-009b → B-004, chốt ở plan E-009b R1-R7 và chép nguyên vào plan B-004.
- **U-003 (26/10): Đạt** (`audit_ui_session003.md`).
  - 785 test ×3; 22/22 phép cắn của Orchestrator bị bắt, cộng 2/3 biến thể qua mặt `tsc`/`eslint` (sống: ghi thuật ngữ ra console, test console chỉ tìm token → U-004 D1).
  - Chạy thật trong Chromium: bốn gói thật tải lên **qua hộp chọn tệp thật**, gỡ/thêm lại, kiểm toàn vẹn, cài đặt giữ `glossary_enabled`, engine từ chối cỡ chữ > 3,0, thuật ngữ lưu và còn sau tải lại.
  - **Lỗi thật của engine:** trong lúc có phiên vẫn gỡ được cả ba gói đang dùng (200; hợp đồng khai 409). Đưa vào 1.2.0 (mục 20) và E-009b A11. Thêm mục 21 (`session_started.log_text`).
  - Plan U-004 lên bản 1.1 (H6, H7, bảng "Dọn U-003" D1-D4).
- **D-1a xong (28/10):** đủ 6 bộ thử khó (40 câu mỗi bộ: `ds-quiet`, `ds-slow`, `ds-fast`, `ds-loud`, `ds-disfluent`, `ds-mispron`), `ds-silence` (3 đoạn nhiễu 60 s), hai đoạn mẫu hiệu chuẩn của engine (`engine\calibration\cal_vi.wav`, `cal_en.wav`, 44,1 kHz, 13 s, đỉnh -12,4/-11,2 dBFS; **không vào git**). `validate-dataset` ok cả 7 bộ (Orchestrator đọc kết quả). Orchestrator kiểm mức âm: `ds-loud` không vỡ (3 đoạn chạm trần 1-6 mẫu), `ds-quiet` không đều (10/40 đoạn đỉnh trên -18 dBFS). `ds-disfluent`: 40/40 đáp án trùng kịch bản, từ đệm không ghi trong đáp án (S-002 bỏ từ đệm khi chấm).
- **Đợt 8 (26-30/10): E-009b ∥ U-004 ∥ B-004.**
  - E-009b **Đạt** (`audit_engine_session011.md`): 17/18 phép cắn của Orchestrator, 1 tương đương; `replay-web` thật với giao diện thật; 409 gói đang dùng đã đóng (lỗi tìm thấy ở audit U-003); `session_stopped` đúng thứ tự. F1 (test Linux), F2 (403 thay 1013) → E-009c.
  - U-004 **Đạt** (`audit_ui_session004.md`): 13/14 phép cắn; tải chẩn đoán thật qua trình duyệt; `replaced`, 409, `session_stopped`, 1001 chạy thật. Chủ dự án kiểm tay M2 a-c trên Windows: thấy cả ba.
  - B-004 **Đạt** (`audit_bench_session004.md`): 11/13 phép cắn; Bảng U do Orchestrator tự tính trùng số bench trên Edge/Windows (384/759/1211 ms) và Chromium/Linux (386/713/1168 ms); mốc giao diện chậm hơn mốc engine 25-38 ms.
  - Tích hợp **Đạt có điều kiện** (`audit_engine_integration_wave8.md`). **C1:** `.gitignore` 1.1 (`packs/`, `models/`) đã bỏ qua mã nguồn: `ui/src/screens/pages/packs/` (U-003) và `bench/tests/models/test_installed_packs.py` (B-001) chưa từng lên GitHub; sửa bằng `.gitignore` 1.2 và commit đợt 8. **C2:** phép đo máy dao động mạnh: 7 lần trên máy chủ dự án ra cả ba mức; phần giải mã tiếng Anh chậm 5-8 lần ở vài lần đo. Phải sửa (E-009c) trước Cổng chặng 2.
  - `asr_rtf` đo hai cách (backlog 14): engine 0,72-0,78, bench 0,043, khác nhau 16-30 lần → backlog 24, chủ dự án quyết ở 1.3.0.
- **Góp ý UI/UX của chủ dự án (30/10):** bố cục bỏ trống hai bên (trang thường rộng tối đa 720px), nhiều thông tin thừa với người dùng thường. Ghi ở `.plans/ui_ux_polish_backlog.md` → phiên U-006 trước đóng gói.
- **Đợt 9 (30/10): E-009c → S-002 ∥ P-000** (mở E-009c trước, một mình; hai làn kia sau dòng `CỔNG YÊN LẶNG: XONG`).
  - E-009c **Đạt có điều kiện** (`audit_engine_session012.md`). Thí nghiệm 5 điều kiện × 8 lần đo; Orchestrator tính lại `S` và tỷ lệ khớp G0/G1/G2: trùng. Chọn theo bảng: không áp thiết lập tiến trình, phép gộp **G2** (3 lượt, trung vị của giá trị lớn nhất từng lượt); đo máy ~80 s (trước ~28 s); xác nhận 8/8 `recommended`. **Nhưng** thí nghiệm không tái hiện dao động của 28/10 ở `default` (chỉ thấy ở `high_priority`), và máy chủ dự án chỉ cách ngưỡng khuyến nghị 4-15 %. R2 của đợt 8 **đóng một phần**. Điều kiện: C1 thêm ≥ 15 lần đo `default` rải nhiều giờ (cùng B-005); C2 chủ dự án bấm "Đo lại máy" trên giao diện một lần (~80 s) xem không hết hạn. Test engine 2029 + 32 ×3 trên Windows là lời khai (Orchestrator chưa chạy lại).
  - S-002 **Đạt** (`audit_scripts_session007.md`). Orchestrator tính lại WER và COMET từ số thô: trùng. Zipformer-vi WER 3,5 % < PhoWhisper 5,7 % (khoảng tin cậy sát 0); Parakeet 14,2 % < Moonshine 34-36 %; envit5 COMET 0,899 / 0,942 > OPUS-MT 0,846 / 0,874. WER tiếng Anh cao do phát âm của người nói: thứ hạng đúng, chất lượng en tuyệt đối chưa đo được. 0 đoạn `test` bị nạp.
  - P-000 **Đạt** (`audit_packaging_p000.md`). PyInstaller 6.22.3 onedir 159 MB (zip 57 MB), không PyTorch, chạy đúng 2(a)-(g) từ `dist`. Cho P-001/E-010: giao diện đặt ở `<cài>\ui\dist`; Main nhận biết `sys.frozen`; ghim `PyYAML`. `GET /` kèm token trả 404 là đúng thiết kế. Chưa kiểm: Defender, máy sạch.
- **Phát hiện chiều 30/10 (chủ dự án thử tay trên giao diện):** khi cmd chạy engine bị cửa sổ khác che, đo máy ra `below_minimum` (chốt câu 4196 ms, `asr_rtf` 1,31, `decode_ms` en 1000-1780 ms so với ~300 ms); khi hai cửa sổ cạnh nhau, 3/3 `recommended` (821-883 ms). Nhật ký 15:37 và 15:40 xác nhận (lượt en chậm kéo dài; một lượt chuyển từ nhanh sang chậm giữa đoạn). Thí nghiệm E-009c chạy engine dùng chung console của agent nên không thấy. Lỗi thật của sản phẩm (phần mềm luôn ở nền khi dùng), **chặn Cổng chặng 2**. Đo máy lúc đó mất 105-107 s. Giả thuyết hàng đầu: Windows hạ tốc độ (EcoQoS) tiến trình có cửa sổ bị che; chưa kết luận.
- **Đợt 10 (30/10): E-009d Đạt (dừng đúng plan)** (`audit_engine_session013.md`). Công cụ che cửa sổ (Windows Terminal, console cổ điển, hiện/che/thu nhỏ) không tái hiện được lỗi trong 30 lần đo không có người thao tác; phát hiện `python.exe` của venv là bộ chuyển tiếp (cha-con), nên thí nghiệm E-009c chưa từng áp thiết lập lên engine thật. Chủ dự án tái hiện bằng tay (nhật ký): cmd bị che chậm 6/7 lần (`decode` en 1100-1800 ms, `below_minimum`), cạnh nhau nhanh 5/5; sau khi chạy script `apply_m1.py` (tắt `ProcessPowerThrottling` EXECUTION_SPEED trên cả hai tiến trình Python) và cmd vẫn bị che: **3/3 nhanh** (`decode` ~300 ms, chốt câu 837-883 ms). Khi chậm, cả ba lượt đều chậm: phép gộp nhiều lượt không cứu được.
- **Việc kế tiếp:**
  - **01/11 chiều:** E-011 **Đạt** (`audit_engine_session018.md`; engine 2156 passed + 37 skipped, 0 error). U-006 tách hai phiên: **U-006a Đạt** (`audit_ui_session006.md`; ui 61 tệp/1098 test ×3, build sạch, check_scope ok; nhìn thật bằng engine `web` ở 900/1280/1920 và chữ 150%). Việc kế: chủ dự án commit U-006a (`CAC:` rồi `OAC:`), snapshot `wave19`, chạy **U-006b** (`session007_plan.md`: Cài đặt, xuất báo lỗi một bước, lớp phủ mất kết nối, câu chữ, F-1..F-3). Rồi dựng lại `--release` từ cây sạch, kiểm tay rút gọn, giao ITM; rồi rà soát toàn bộ mã. B3 (cửa sổ phụ đề thứ hai) chưa quyết.
  - **01/11 tối (chốt 21:56): U-006c Đạt** (`audit_ui_session008.md`; ui 73 tệp/1300 test ×3, build sạch, check_scope ok 71 tệp; xem bằng engine `web`: V5 ba chủ đề, tiêu điểm lớp phủ). Hai vòng vá cùng phiên (V1-V7); đã chặn hai lỗi mà test jsdom không bắt được (mất nền xem trước, tiêu điểm lớp phủ). Việc kế: chủ dự án commit `CAC:` U-006b và U-006c, `OAC:`; dựng lại `--release`, kiểm tay rút gọn, giao ITM; rồi rà soát mã.
  - **02/11 tối: bản 1.0.0 giao ITM** (`9e9f46e`, `LiveTranslate-Setup-9e9f46e-20261102.exe`, SHA-256 `c6bdfd0746a46134ed4233772e8b7efd2d023cf16b6253ed540c68a522dfcf7e`; smoke PASSED 14:06, chủ dự án thử tay đạt, ITM cài và dùng được). Phản hồi ITM: giao diện gọn/mượt; đề xuất giao diện tiếng Anh; thiếu hai chiều dịch cùng lúc; lo gói lỗi thời. **Bản 2.0** (`.plans/v2_scope.md`, nháp): hội thoại hai chiều trong một phiên (hai làn, một dòng thời gian chung, đổi làn một cú nhấp) bắt đầu bằng E-013 thăm dò; ngôn ngữ giao diện chọn được; không cloud (trái cam kết cốt lõi), gói không tự cập nhật là giới hạn đã biết.
  - **02/11 chiều (13:41): E-012 Đạt, U-006e Đạt** (`audit_engine_session019.md`, `audit_ui_session010.md`; engine 2197 passed + 38 skipped, ui 74 tệp/1289 test; chủ dự án thử engine thật + giao diện thật: F5 giữ đủ phụ đề, sao chép, Xóa phụ đề, phiên mới đều đúng; đo máy và cửa sổ phụ đề biến mất khỏi giao diện). Lỗi bắt khi audit: hai test 3000 dòng quá 5000 ms khi cmd bị che (Windows hạ tốc độ), sửa bằng `HEAVY_TEST_TIMEOUT_MS = 60000`. Việc kế: commit `CAC:`/`OAC:`, dựng `--release`, smoke, thử tay; đạt thì phát hành 1.0.0.
  - **02/11 trưa: bản `bd4bcd5` (sau U-006d) dựng `--release`, smoke đạt** (AVG chặn nhầm bộ cài chưa ký, khôi phục và đối chiếu SHA-256). Chủ dự án thử tay: còn thông báo "bị chặn" sai khi mở cửa sổ phụ đề (vỏ desktop chuyển `window.open` sang trình duyệt nên trả `null`) và cửa sổ đó thiếu câu cũ. **Quyết định (11:15-11:39):** gỡ cửa sổ phụ đề lớn; đo máy ngầm hoàn toàn, không hiện kết quả; giữ, đọc lại, sao chép mọi câu của phiên → hợp đồng 1.3.0, đợt 22 **E-012 ∥ U-006e**. `bd4bcd5` **không giao ITM**.
  - **02/11 sáng: bản `8f2c5b4` dựng `--release` sạch (1069,6 MB), smoke cài đặt đạt** (sau khi dọn thư mục thử bẩn từ lần chạy dở; smoke ghi cứng `unins000.exe`, điểm yếu nhỏ). Chủ dự án thử tay: phiên, lưu tệp báo lỗi, ngủ/thức (E-011) đạt; Cài đặt và thông báo micro/cửa sổ có lỗi trạng thái. **U-006d Đạt** (`audit_ui_session009.md`; ui 74 tệp/1327 test ×3 tự chạy lại, build sạch, check_scope ok 41 tệp; xem bằng engine `web` với quyền micro tắt: một thẻ ở cả hai thứ tự, Cài đặt hai hàng, 300% không cắt). Còn: cửa sổ phụ đề báo chặn dù đã mở (chưa tái hiện, đã vá điều kiện xóa; chủ dự án kiểm trên bản mới); cấp quyền lại ngoài đời thật. Việc kế: commit `CAC:` rồi `OAC:`; dựng lại `--release` một lần; kiểm tay; giao ITM; rồi rà soát mã.
  - **01/11 tối (trước đó):** U-006b **Đạt có điều kiện** (`audit_ui_session007.md`; ui 67 tệp/1177 test ×3, build sạch, check_scope ok 65 tệp; Cài đặt kiểm bằng engine `web`; chủ dự án kiểm tay phiên và lớp phủ: ổn). Điều kiện C-1: bỏ số đếm "câu đã chốt". Chủ dự án duyệt bản thiết kế chuốt hình (`.plans/ui/u006c_design/`): bớt chữ, trạng thái trực quan, không thêm thư viện. Plan **U-006c** (`session008_plan.md`, đợt 20) đã soạn; hợp đồng 1.2.0 không có luồng mức tiếng trong phiên nên thanh là chỉ báo có tiếng nói. Việc kế: chủ dự án commit U-006b (`CAC:`) và các `OAC:`, snapshot `wave20`, chạy U-006c; rồi dựng lại `--release`, kiểm tay, giao ITM; rồi rà soát mã.
  - Chủ dự án commit S-007 và audit B-005 (`CAC:` rồi `OAC:`).
  - Orchestrator: sửa tài liệu 02/04 theo O-3; chọn phiên tiếp (P-001: F3/F4/F5; U-006 + hợp đồng 1.2.1/1.3.0; E-010; E-009g ưu tiên thấp); giao bản chạy cho máy công ty khi bạn sẵn sàng (không phiếu đo).
  - **01/11: bản giao ứng viên `70147a1`** (`LiveTranslate-Setup-70147a1-20261101.exe`, SHA-256 `6a905677…0c1a`, 1,07 GB): dựng `--release` từ cây sạch, cài thử 77/0, unittest packaging 117 OK, chủ dự án kiểm tay 13 mục: **Đạt có điều kiện** (`audit_release_candidate_20261101.md`). Đợt 16 đã commit (`5fb25e7` CAC, `70147a1` OAC): P-002b **Đạt**, E-009g **Đạt** (`OPENBLAS_NUM_THREADS=1`, đỉnh commit 4128 → 3776 MB). Chưa giao ITM: chủ dự án chọn **vá lỗi (đợt 17: E-011, F-1 cảnh báo micro sau ngủ/thức) → U-006 cải tạo giao diện theo bản thiết kế của chủ dự án → dựng lại, kiểm lại → rà soát toàn bộ mã**. Việc mở: `.plans/open_items_20261101.md`.
  - **Đợt 16 (31/10 tối):** U-005 **Đạt** (1027 test); P-002 bản thử **Đạt có điều kiện** (bộ cài 1,07 GB dựng được, cài/gỡ thử đạt; C1 DLL VC++ lẫn phiên bản, C2 gỡ cài có thể xóa nhầm → P-002b); E-009g **chưa xong** (Việc A đạt kiểm; còn A/B MKL/OpenBLAS, bảng quy trách nhiệm, test ×3). Chưa commit đợt 16.
  - **Đợt 15 đã commit (31/10):** `aef1683` CAC, `21a921b` OAC. Chủ dự án tự chạy trên Windows: e2e `desktop` 1 passed, unittest packaging 55 OK, giao diện cửa sổ mượt, AVG/RAV không cảnh báo; chưa mở phiên được vì máy chưa có gói. **Đợt 16** soạn xong (plan U-005, P-002, E-009g + Việc A, `wave16.toml`, prompt): chờ chủ dự án commit, cài Inno Setup 6, quyết N2 (giọng đi cùng bộ cài, mặc định có).
  - **P-001b (31/10) Đạt** (`audit_packaging_p001b.md`): `--clean` an toàn (một hàm xóa, marker, danh sách thư mục), `index.jsonl` chỉ thêm, PATH tối thiểu + nguồn DLL VC++ từ `COLLECT-00.toc`, `npm` trong script; 9/9 phép cắn của Orchestrator bắt. Ghi chú: DLL VC++ lẫn phiên bản (P-002 xử lý), N2 `cal_*.wav` cần quyết định.
  - **E-010 (31/10) Đạt có điều kiện** (`audit_engine_session016.md`): chế độ `desktop` chạy thật, tắt êm; engine 2111 passed (Orchestrator tự chạy lại ở Linux, 42 skipped), 9/9 phép cắn bắt. Điều kiện C1: cầu nối kiểm nguồn cửa sổ (đợt 16, Việc A plan 017). P-001b đang chạy.
  - **Ưu tiên bộ cài exe (31/10, chủ dự án chốt):** đợt 15 = E-010 (chế độ `desktop`, plan 016) ∥ P-001b (plan P-001b); đợt 16 = U-005 ∥ P-002 (bộ cài) ∥ E-009g (plan 017, thấp). Không ký số. Zip chỉ còn nội bộ. Plan và lane của đợt 15 chờ chủ dự án commit.
  - **Nguyên tắc 31/10 (chủ dự án):** thực dụng, không kịch bản đo trên máy thử; bảo đảm ~80-90% tình huống phổ biến theo `.plans/owner/common_cases.md` (tiêu chí nghiệm thu bộ cài), phần hiếm chờ người dùng thật; chủ dự án tự kiểm tay ngắn gọn; chuốt giao diện (U-006: gọn, bỏ thông tin thừa) sau khi có bộ cài.
  - **Cổng chặng 2 đã bỏ (31/10, chủ dự án):** máy công ty là máy người dùng thật, giao bản chạy rồi để họ dùng tự do, lỗi phát sinh thì sửa; không kịch bản đo, không thu số trên máy đó. Trước khi giao: kiểm tay tinh gọn `.plans/owner/manual_checks_dev.md`. Ngưỡng Bảng 7.2 trên máy tối thiểu thật là **chưa kiểm**, không ghi đạt.
  - Tồn: P-001 (F3/F4/F5 của P-001a, N2 đồng ý phân phối đoạn hiệu chuẩn), U-006 (hợp đồng 1.2.1/1.3.0), E-010, P-002, O-4; sửa tài liệu 02/04 theo O-3.
  - Khi chủ dự án báo đóng phiên Orchestrator: viết báo cáo tổng hợp vào `.reviews/orchestrator_reports/`.

## 8. Bản đồ tài liệu

| Tệp | Nội dung | Khi nào đọc |
|---|---|---|
| `.docs/LiveTranslate_01_TongQuan.md` | Vấn đề, mục tiêu, phạm vi, máy mục tiêu | Lần đầu vào dự án |
| `.docs/LiveTranslate_02_KyThuat.md` | Công nghệ từng khâu, ngưỡng (Bảng 7.2), giấy phép | Khi plan nhắc mục cụ thể |
| `.docs/LiveTranslate_03_QuyTrinh.md` | Lịch, máy thử, dữ liệu thử, cách đo, quy tắc chọn | Khi làm bench, khảo sát, đo |
| `.docs/LiveTranslate_04_PhanRaWorkflow.md` | Phân rã workflow, phân loại, ba chế độ chạy, quyết định đã chốt | Trước khi nhận phiên đầu tiên của một layer |
| `.contracts/*.yaml` | Hợp đồng tối cao | Mỗi phiên, **việc 0** |
| `.plans/roadmap.md` | Lộ trình các phiên | Biết phiên mình nằm đâu |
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
- **Người vừa phát triển vừa đánh giá dễ chấm cao hơn thực tế** → phần chọn lựa (60%) và phần kiểm tra (40%) tách theo người nói; phần kiểm tra chỉ dùng một lần.

## Cập nhật mỗi phiên

> Sau khi audit có kết luận: chỉ ghi đè mục 7; sửa mục khác khi hợp đồng đổi, có quy ước hoặc điều cấm mới, hoặc đổi cấu trúc dự án. Chỉ ghi số tự chạy lại. Đọc lại tệp sau khi ghi.
