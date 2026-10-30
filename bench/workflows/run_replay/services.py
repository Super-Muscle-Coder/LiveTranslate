# ===WCA-CHECKPOINT-START===
# workflow: run_replay
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-10-27#004
# last_updated_at: 2026-10-27T11:45:00+07:00
#
# EXPERIENCES:
#   - id: run_replay-EXP-001
#     content: >
#       Trên Windows, venv\Scripts\python.exe là trình khởi chạy sinh một tiến trình con là interpreter thật. Popen.pid
#       là trình khởi chạy: lấy mẫu CPU/RSS chỉ của nó ra gần 0, Popen.kill() không giết tiến trình con, và cpu_affinity
#       đặt sau Popen có thể đến sau khi con đã sinh. Vì vậy adapters lấy mẫu CẢ CÂY (psutil children recursive), giết
#       cả cây khi hết hạn, và đặt affinity lặp lại trong cửa sổ affinity_settle_ms rồi mỗi lần lấy mẫu.
#   - id: run_replay-EXP-002
#     content: >
#       Đọc stdout/stderr của engine bằng communicate() chỉ sau khi đã chờ tệp sẵn sàng thì ống 4 KB đầy sẽ chặn engine khi nó ghi stderr trước lúc sẵn sàng. EngineProcess nay có hai luồng đọc liên tục (_Drain) ngay từ lúc khởi động; wait() chờ tiến trình rồi gom hai luồng. import-pack vẫn dùng communicate (chạy-đến-khi-xong).
#   - id: run_replay-EXP-003
#     content: >
#       Trên Windows với venv, tiến trình gốc (trình khởi chạy) thoát trước tiến trình con vài mili-giây sau kill_tree: psutil.pid_exists của con còn True ngay sau abort(). Test chờ có hạn thay vì khẳng định ngay; mã vẫn giết cả cây rồi mới đóng trình duyệt.
#   - id: run_replay-EXP-004
#     content: >
#       Thông điệp lỗi của Playwright chứa URL (và vì vậy token trong fragment). BrowserSession chỉ chuyển tên lớp lỗi vào BrowserUnavailable.reason (từ None để cắt chuỗi ngữ cảnh); details của 502 là "browser: <tên lớp>".
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Chuỗi bench run-ui chạy thật với engine replay-web thật và Edge thật (kiểm chức năng, KHÔNG phải số đo chính thức: máy không yên).
#     how: >
#       bench\.venv\Scripts\python bench\main.py run-ui --input <replay_order> trên ds-clean, vi->en, 10 đoạn selection đầu, repeat_count 1, không giới hạn nhân; rồi bench run cùng tập; rồi run-ui với cpu_core_limit 4.
#     result: >
#       Windows 11, Edge 156.0.4314.42 headless, engine 0.1.0, máy không yên (3 phiên cùng chạy). run-ui không giới hạn nhân: exit 0, ui_client_id 1 giá trị, ui_browser 'msedge 156.0.4314.42 headless', 10 final_emitted, 113 message_sent = 113 ui_rendered (0 bản tin không xác nhận), 5 tệp engine-*.jsonl được chép (4 import-pack + 1 replay-web, lượt hỏi giờ session_id null nằm ở tệp cuối). bench run cùng tập: exit 0, hai khóa mới null. run-ui cpu_core_limit 4: exit 0, ui_browser '... headless pinned=9', 141 ui_rendered. Đã chạy tay test Edge thật LT_BENCH_BROWSER_TEST=1: 1 passed (mở trang tĩnh, ghim affinity [0], đóng hết tiến trình).
#     recorded_at: 2026-10-27T11:45:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định R1-R11 của plan B-002, làm đúng như plan. Chỗ plan để mở, đã chọn: (a) `--mode cli` do Services thêm
#       (cấu hình engine_mode) chứ không do Main chèn, để mọi lời gọi (import-pack lẫn replay) và test dùng cùng một chỗ;
#       Main chỉ trao phần chạy được của lệnh engine. (b) clip_ids tường minh giữ đúng thứ tự người gọi đưa; trùng
#       clip_id bị Routers từ chối. (c) manifest thiếu -> 404 (dataset_dir cũng 404); manifest có nhưng sai hình dạng,
#       đoạn trống, WAV thiếu/sai định dạng/đường dẫn sai -> 422 với details '<mã> <clip_id>'. (d) lấy mẫu CPU bỏ lần
#       đọc mồi; chạy ngắn hơn sample_interval_ms thì resource_samples.jsonl rỗng (vẫn là tệp hợp lệ). (e) lần lặp lỗi:
#       thư mục out_dir/<run_id> của lần đó bị xóa (chưa có run_manifest), thư mục data_root của engine được giữ để
#       chẩn đoán, ghi stderr số lần đã xong; các lần đã xong còn nguyên. (f) log_path của session_summary tương đối thì
#       hiểu so với data_root của lần chạy. (g) timeout_factor/timeout_margin_s lấy từ configs; hết hạn giết cả cây.
#       (h) Tuning kiểm: số luồng >= 1, khoảng chữ tạm >= 0 và min <= max (hợp đồng không nêu miền giá trị).
#     written_at: 2026-10-23
#   - content: >
#       R6 sửa theo audit B-002 (đặc tả đổi, B-003 Việc 0b): cpu_percent là phần trăm của MÁY ĐƯỢC ĐO, chia tổng CPU của cây tiến trình
#       cho số nhân giả lập (len(cpus), tức cpu_core_limit) khi có giới hạn, ngược lại cho số CPU logic. Trước đó luôn chia cho số CPU
#       logic nên giả lập 2 nhân chạy kín chỉ hiện ~17% trên máy 12 luồng, so với ngưỡng Bảng 7.2 (60% / 40% của máy mục tiêu) quá
#       lạc quan. Test mới dùng psutil giả (không cần nhiều nhân). Thêm test khẳng định dòng ghép kết thúc bằng đúng gap_ms im lặng
#       sau đoạn cuối và audio_duration_ms = lead + tổng(đoạn + gap); mã không phải sửa.
#     written_at: 2026-10-23
#   - content: >
#       B-003b F1: session_start.detail thật là 'engine_version=<x>;app_version=<y>;tier=...'. _engine_version tách theo
#       engine_version_separator (configs) và lấy phần tử đầu có tiền tố engine_version=; rỗng/không có -> unknown + cảnh báo.
#       Kiểu run_manifest không đổi.
#     written_at: 2026-10-24
#   - content: >
#       B-004 Q1-Q8 + bổ sung 27/10, làm đúng như plan. Chỗ plan để mở, đã chọn: (a) tệp web_replay_order nằm trong thư mục tạm của lần chạy (cùng chỗ với WAV ghép), không có token; tệp sẵn sàng ở thư mục tạm riêng lt-bench-ready-*, ngoài out_dir và engine_data_root. (b) ready_poll: đọc tệp rồi xóa ngay trong finally (cả khi sai); kiểm "engine đã thoát" TRƯỚC khi đọc tệp để không bỏ lỡ tệp ghi ngay trước khi thoát. (c) details của 502: "ui: ready_timeout", "ui: ready_file_invalid", "ui: engine_exited <mã>", "ui: ERR_NOT_READY" (engine thoát 503 vì không giao diện nào kết nối), "ui: <n> client_id", "browser: <tên lớp lỗi>"; lỗi khác của replay-web giữ dạng của bench run. (d) Trình duyệt tạo qua BrowserFactory.new() ngay sau khi khởi động engine và luôn đóng trong finally, sau abort()/wait() của engine. (e) pinned=<n> là số tiến trình trình duyệt đã ghim được (khác nhau) tính tới cuối lần chạy, lấy trước lúc đóng. (f) Mẫu tài nguyên chỉ của cây engine và bắt đầu từ lúc khởi động engine (gồm cả thời gian chờ sẵn sàng), không gồm trình duyệt. (g) Nhật ký tiến trình: chép MỌI <data-root>\logs\engine-*.jsonl (kể cả của import-pack) giữ nguyên tên; Q7 đọc client_id ở cả nhật ký phiên lẫn các tệp ấy. (h) Test B-003 cũ đổi vì 1.2.0: test_ui_rendered_events_are_not_supported_yet -> test_ui_rendered_events_are_ignored_when_the_run_has_no_ui_client (Q9); test_a_sentence_outside_every_window_is_ignored_with_a_warning -> ..._counted_in_unassigned_segments (Q11, không còn dòng stderr); test_command_table_is_the_four_bench_commands -> ..._five_... (thêm run-ui); sr_support.write_run thêm hai khóa manifest mới; bench/configs/shared_values.toml cập nhật theo 1.2.0.
#     written_at: 2026-10-27
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict
from pathlib import PureWindowsPath

from .adapters import BrowserFactory, ClipAudioStore, Clock, EngineProcess, EngineRunner, Notifier, RunFiles
from .entities import (
    BrowserUnavailable,
    ClipAudio,
    ClipOffset,
    ClipRef,
    ClipUnreadable,
    DatasetInfo,
    DatasetInvalid,
    EngineFailed,
    EngineResult,
    OrderInvalid,
    ReplayOrder,
    ResourceSample,
    RunManifest,
    RunNotFound,
    RunReplayConfig,
    SessionSummary,
)

MS_PER_SECOND = 1000


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class RunReplayService:
    """R1-R11 (B-002) và Q1-Q8 (B-004). Dựng dữ liệu riêng cho mỗi lần lặp, chạy engine ở chế độ cli, ghi run_manifest.

    `run(order, ui=True)` là `bench run-ui`: cùng trình tự, nhưng gọi `engine replay-web` và mở giao diện bằng trình duyệt.
    """

    def __init__(self, config: RunReplayConfig, files: RunFiles, audio: ClipAudioStore, engine: EngineRunner,
                 clock: Clock, notifier: Notifier, browsers: BrowserFactory | None = None) -> None:
        self._c = config
        self._files = files
        self._audio = audio
        self._engine = engine
        self._clock = clock
        self._notify = notifier
        self._browsers = browsers
        self._id_re = config.id_regex()
        self._token_re = re.compile(config.web.token_pattern)

    # ------------------------------------------------------------------ điểm vào
    def run(self, order: ReplayOrder, ui: bool = False) -> list[RunManifest]:
        if ui and self._browsers is None:
            raise RuntimeError("run-ui needs a browser factory")
        self._check_order(order)
        dataset = self._load_dataset(order.dataset_dir)
        clips = self._select(dataset, order.clip_ids)
        audio = self._load_audio(order.dataset_dir, clips)
        parts, offsets, total_samples = self._plan(clips, audio)
        duration_s = total_samples / self._c.sample_rate_hz
        manifests: list[RunManifest] = []
        for repeat_index in range(order.repeat_count):
            try:
                manifests.append(self._run_once(order, dataset, offsets, parts, duration_s, repeat_index, ui))
            except BaseException:
                self._notify.note(f"repeat {repeat_index} failed; {len(manifests)} finished repeat(s) remain in "
                                  f"{order.out_dir}")
                raise
        return manifests

    def read_run_manifest(self, run_dir: str) -> RunManifest:
        raw = self._files.read_bytes(os.path.join(run_dir, self._c.run_manifest_name))
        if raw is None:
            raise RunNotFound("run manifest not found", self._c.run_manifest_name)
        return RunManifest.from_dict(json.loads(raw.decode("utf-8-sig")), self._c.ended_reasons)

    # ------------------------------------------------------------------ R1, R2
    def _check_order(self, order: ReplayOrder) -> None:
        if not self._files.is_dir(order.dataset_dir):
            raise RunNotFound("dataset directory not found", "dataset_dir")
        for archive in order.pack_archives:
            if not self._files.is_file(archive):
                raise RunNotFound("pack archive not found", os.path.basename(archive))
        limit = order.cpu_core_limit
        if limit is not None and not 1 <= limit <= self._engine.cpu_count():
            raise OrderInvalid("cpu_core_limit is outside 1..logical CPU count", "cpu_core_limit")

    def _load_dataset(self, dataset_dir: str) -> DatasetInfo:
        c = self._c
        raw = self._files.read_bytes(os.path.join(dataset_dir, c.manifest_name))
        if raw is None:
            raise RunNotFound("dataset manifest not found", c.manifest_name)
        try:
            manifest = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            raise DatasetInvalid("dataset manifest is not valid", c.code_manifest_shape) from None
        if not isinstance(manifest, dict) or set(manifest) != set(c.manifest_keys) \
                or not isinstance(manifest["dataset_id"], str) or not isinstance(manifest["clips"], list):
            raise DatasetInvalid("dataset manifest is not valid", c.code_manifest_shape)
        if not self._id_re.match(manifest["dataset_id"]):
            raise DatasetInvalid("dataset manifest is not valid", c.code_id_format)
        seen: set[str] = set()
        clips = []
        for clip in manifest["clips"]:
            if not isinstance(clip, dict) or set(clip) != set(c.clip_keys) or not isinstance(clip["clip_id"], str) \
                    or not isinstance(clip["audio_file"], str) or not _is_int(clip["duration_ms"]):
                raise DatasetInvalid("dataset manifest is not valid", c.code_manifest_shape)
            if not self._id_re.match(clip["clip_id"]):
                raise DatasetInvalid("dataset manifest is not valid", f"{c.code_id_format} {clip['clip_id']}"[:c.details_max_chars])
            if clip["clip_id"] in seen:
                raise DatasetInvalid("dataset manifest is not valid", f"{c.code_duplicate_clip_id} {clip['clip_id']}")
            seen.add(clip["clip_id"])
            clips.append(ClipRef(clip["clip_id"], clip["audio_file"]))
        return DatasetInfo(manifest["dataset_id"], tuple(clips))

    def _select(self, dataset: DatasetInfo, clip_ids: tuple[str, ...]) -> list[ClipRef]:
        if not clip_ids:
            selected = list(dataset.clips)
        else:
            by_id = {clip.clip_id: clip for clip in dataset.clips}
            for clip_id in clip_ids:
                if clip_id not in by_id:
                    raise RunNotFound("clip_id is not in the dataset", clip_id[:self._c.details_max_chars])
            selected = [by_id[clip_id] for clip_id in clip_ids]
        if not selected:
            raise DatasetInvalid("dataset has no clips to replay", self._c.code_manifest_shape)
        return selected

    def _load_audio(self, dataset_dir: str, clips: list[ClipRef]) -> list[ClipAudio]:
        c = self._c
        loaded = []
        for clip in clips:
            path = PureWindowsPath(clip.audio_file)
            if not clip.audio_file or path.is_absolute() or path.drive or path.root or ".." in path.parts:
                raise DatasetInvalid("audio_file path is not allowed", f"{c.code_audio_path} {clip.clip_id}")
            try:
                loaded.append(self._audio.load(os.path.join(dataset_dir, clip.audio_file), c.sample_rate_hz))
            except ClipUnreadable as exc:
                code = c.code_audio_missing if exc.reason == "missing" else c.code_audio_format
                raise DatasetInvalid("audio file cannot be used", f"{code} {clip.clip_id}") from None
        return loaded

    # ------------------------------------------------------------------ R3
    def _ms(self, samples: int) -> int:
        rate = self._c.sample_rate_hz
        return (samples * 2 * MS_PER_SECOND + rate) // (2 * rate)

    def _samples(self, ms: int) -> int:
        return ms * self._c.sample_rate_hz // MS_PER_SECOND

    def _plan(self, clips: list[ClipRef], audio: list[ClipAudio]) -> tuple[list, tuple[ClipOffset, ...], int]:
        lead, gap = self._samples(self._c.lead_silence_ms), self._samples(self._c.gap_ms)
        parts: list = [lead]
        offsets = []
        position = lead
        for clip, data in zip(clips, audio):
            end = position + data.sample_count
            offsets.append(ClipOffset(clip.clip_id, self._ms(position), self._ms(end)))
            parts += [data, gap]
            position = end + gap
        return parts, tuple(offsets), position

    # ------------------------------------------------------------------ R4-R8
    def _run_once(self, order: ReplayOrder, dataset: DatasetInfo, offsets: tuple[ClipOffset, ...], parts: list,
                  duration_s: float, repeat_index: int, ui: bool = False) -> RunManifest:
        c = self._c
        run_id = f"{order.label}-r{repeat_index}-{self._clock.utc_stamp()}"
        data_root = os.path.join(order.engine_data_root, run_id)
        run_dir = os.path.join(order.out_dir, run_id)
        self._files.make_dirs(order.engine_data_root)
        self._files.make_dirs(order.out_dir)
        try:
            self._files.make_new_dir(data_root)
            self._files.make_new_dir(run_dir)
        except FileExistsError:
            raise OrderInvalid("run directory already exists", run_id) from None
        temp_dir = self._files.make_temp_dir(c.temp_dir_prefix)
        ready_dir = self._files.make_temp_dir(c.web.ready_dir_prefix) if ui else None     # Q2: ngoài thư mục lần chạy
        ui_client_id = ui_browser = None
        try:
            for archive in order.pack_archives:
                self._import_pack(data_root, archive)
            wav_path = os.path.join(temp_dir, c.composed_wav_name)
            self._audio.write_wav(wav_path, parts, c.sample_rate_hz)
            request = self._request(order, wav_path)
            log_path = os.path.join(run_dir, c.log_events_name)
            if ui:
                order_path = os.path.join(temp_dir, c.web.order_name)
                self._files.write_text(order_path, json.dumps(self._web_order(request)))
                ready_path = os.path.join(ready_dir, c.web.ready_file_name)
                started_wall_ms, summary, samples, ui_browser = self._replay_web(order, data_root, order_path,
                                                                                 ready_path, duration_s)
                self._copy_log(data_root, summary, log_path)
                ui_client_id = self._ui_client_id(log_path, self._copy_process_logs(data_root, run_dir))
            else:
                request_path = os.path.join(temp_dir, c.request_name)
                self._files.write_text(request_path, json.dumps(request))
                started_wall_ms, summary, samples = self._replay(order, data_root, request_path, duration_s)
                self._copy_log(data_root, summary, log_path)
            samples_path = os.path.join(run_dir, c.resource_samples_name)
            self._files.write_text(samples_path, "".join(json.dumps(asdict(s)) + "\n" for s in samples))
            manifest = RunManifest(
                run_id=run_id, label=order.label, dataset_id=dataset.dataset_id, direction=order.direction,
                repeat_index=repeat_index, cpu_core_limit=order.cpu_core_limit, tuning=order.tuning,
                engine_version=self._engine_version(log_path), started_wall_ms=started_wall_ms,
                clip_offsets=offsets, log_events_path=c.log_events_name, resource_samples_path=c.resource_samples_name,
                session=summary, ui_client_id=ui_client_id, ui_browser=ui_browser,
            )
            self._files.write_text(os.path.join(run_dir, c.run_manifest_name),
                                   json.dumps(asdict(manifest), ensure_ascii=False, indent=2) + "\n")
            return manifest
        except BaseException:
            self._files.remove_tree(run_dir)
            raise
        finally:
            self._files.remove_tree(temp_dir)
            if ready_dir is not None:
                self._files.remove_tree(ready_dir)

    def _mode_arguments(self) -> list[str]:
        return ["--mode", self._c.engine_mode]

    def _short(self, text: str) -> str:
        return text[:self._c.details_max_chars]

    def _failure_code(self, result: EngineResult) -> str:
        if result.body is not None and isinstance(result.body.get("code"), str):
            return result.body["code"]
        return "cannot_start" if result.returncode is None else f"exit_{result.returncode}"

    def _import_pack(self, data_root: str, archive: str) -> None:
        arguments = self._mode_arguments() + ["--data-root", data_root, "import-pack", "--archive_path", archive]
        result = self._engine.run_to_completion(arguments, self._c.import_timeout_s)
        name = os.path.basename(archive)
        if result.timed_out:
            raise EngineFailed("engine import-pack timed out", self._short(f"timeout {name}"))
        if result.returncode != 0:
            raise EngineFailed("engine import-pack failed", self._short(f"{self._failure_code(result)} {name}"))

    def _request(self, order: ReplayOrder, wav_path: str) -> dict:
        c = self._c
        return {
            "source": {"kind": c.source_kind_file, "device_name": None, "host_api": None, "file_path": wav_path,
                       "realtime_factor": c.realtime_factor},
            "direction": asdict(order.direction),
            "log_text": True,
            "tuning": asdict(order.tuning),
        }

    def _replay(self, order: ReplayOrder, data_root: str, request_path: str,
                duration_s: float) -> tuple[int, SessionSummary, list[ResourceSample]]:
        c = self._c
        arguments = self._mode_arguments() + ["--data-root", data_root, "replay", "--input", request_path]
        timeout_s = duration_s * c.timeout_factor + c.timeout_margin_s
        try:
            process: EngineProcess = self._engine.start(arguments)
        except OSError:
            raise EngineFailed("engine cannot start", "cannot_start") from None
        try:
            if order.cpu_core_limit is not None:
                cpus = list(range(order.cpu_core_limit))
                process.limit_cores(cpus, c.affinity_settle_ms, c.affinity_poll_ms)
                self._notify.note(f"giả lập {order.cpu_core_limit} nhân (cpu_affinity {cpus})")
            process.start_sampling(c.sample_interval_ms, c.bytes_per_mb)
            result = process.wait(timeout_s)
        except BaseException:
            process.abort()
            process.stop_sampling()
            raise
        samples = process.stop_sampling()
        if result.timed_out:
            raise EngineFailed("engine replay timed out", f"timeout {int(timeout_s)} s")
        if result.returncode != 0:
            raise EngineFailed("engine replay failed", self._short(self._failure_code(result)))
        try:
            summary = SessionSummary.from_dict(result.body, c.ended_reasons)
        except ValueError:
            raise EngineFailed("engine replay returned no session_summary", "bad_summary") from None
        return process.started_wall_ms, summary, samples

    # ------------------------------------------------------------------ Q2-Q7: bench run-ui
    def _web_order(self, request: dict) -> dict:
        return {"session": request, "ui_wait_ms": self._c.web.ui_wait_ms, "ui_linger_ms": self._c.web.ui_linger_ms}

    def _redact(self, text: str) -> str:
        return self._token_re.sub(self._c.web.token_replacement, text)

    def _note_engine_stderr(self, result: EngineResult | None) -> None:
        if result is not None and result.stderr_tail:
            self._notify.note("engine stderr (token redacted): " + self._redact(result.stderr_tail)[-self._c.web.stderr_note_chars:])

    def _replay_web(self, order: ReplayOrder, data_root: str, order_path: str, ready_path: str,
                    duration_s: float) -> tuple[int, SessionSummary, list[ResourceSample], str]:
        c, w = self._c, self._c.web
        arguments = self._mode_arguments() + ["--data-root", data_root, w.command, "--input", order_path,
                                              "--ready-file", ready_path]
        timeout_s = duration_s * c.timeout_factor + c.timeout_margin_s + w.ui_wait_ms / MS_PER_SECOND
        browser = self._browsers.new()
        try:
            process: EngineProcess = self._engine.start(arguments)
        except OSError:
            raise EngineFailed("engine cannot start", "cannot_start") from None
        cpus = list(range(order.cpu_core_limit)) if order.cpu_core_limit is not None else None
        try:
            if cpus is not None:
                process.limit_cores(cpus, c.affinity_settle_ms, c.affinity_poll_ms)
                self._notify.note(f"giả lập {order.cpu_core_limit} nhân (cpu_affinity {cpus})")
            process.start_sampling(c.sample_interval_ms, c.bytes_per_mb)
            url = self._await_ready(process, ready_path)
            self._open_browser(browser, url, cpus, process)
            result = process.wait(timeout_s)
            label = self._browser_label(browser, cpus)
        except BaseException:
            self._note_engine_stderr(process.abort())
            process.stop_sampling()
            raise
        finally:
            browser.close()                 # sau khi engine đã thoát (hoặc đã bị giết), cả khi lỗi (Q4)
        samples = process.stop_sampling()
        if result.timed_out:
            self._note_engine_stderr(result)
            raise EngineFailed("engine replay-web timed out", f"timeout {int(timeout_s)} s")
        if result.returncode != 0:
            self._note_engine_stderr(result)
            code = self._failure_code(result)
            raise EngineFailed("engine replay-web failed", self._short(f"{w.prefix_ui} {code}" if code == w.code_not_ready else code))
        try:
            summary = SessionSummary.from_dict(result.body, c.ended_reasons)
        except ValueError:
            raise EngineFailed("engine replay-web returned no session_summary", "bad_summary") from None
        return process.started_wall_ms, summary, samples, label

    def _await_ready(self, process: EngineProcess, ready_path: str) -> str:
        """Q3: hỏi tệp sẵn sàng; đọc xong xóa ngay (cả khi sai); dừng sớm nếu engine đã thoát."""
        w = self._c.web
        deadline = self._clock.monotonic() + w.ready_timeout_s
        while True:
            exited = process.exited()
            raw = self._files.try_read(ready_path)
            if raw is not None:
                try:
                    return self._ready_url(raw)
                finally:
                    self._files.remove_file(ready_path)
            if exited:
                code = self._failure_code(process.wait(w.exit_collect_s))
                raise EngineFailed("engine replay-web exited before the UI address was ready",
                                   self._short(f"{w.prefix_ui} engine_exited {code}"))
            if self._clock.monotonic() >= deadline:
                raise EngineFailed("engine replay-web wrote no ready file in time", f"{w.prefix_ui} ready_timeout")
            self._clock.sleep_ms(w.ready_poll_ms)

    def _ready_url(self, raw: bytes) -> str:
        w = self._c.web
        try:
            body = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            body = None
        url = body.get("ui_url") if isinstance(body, dict) and set(body) == {"ui_url"} else None
        if not isinstance(url, str) or not url.startswith(w.ready_url_prefix) or "#" not in url:
            raise EngineFailed("ready file is not a web_ready_info", f"{w.prefix_ui} ready_file_invalid")
        return url

    def _open_browser(self, browser, url: str, cpus: list[int] | None, process: EngineProcess) -> None:
        """Q4, Q6: trình duyệt mới, ghim cả cây vào đúng tập nhân của engine, mở giao diện chỉ phụ đề, không thao tác thêm."""
        c, w = self._c, self._c.web
        try:
            browser.launch()
            if cpus is not None:
                browser.pin(cpus, c.affinity_settle_ms, c.affinity_poll_ms)
                process.set_tick(lambda: browser.repin(cpus))
            browser.open_page(url + w.view_fragment)
            if cpus is not None:
                browser.pin(cpus, c.affinity_settle_ms, c.affinity_poll_ms)
        except BrowserUnavailable as exc:
            raise EngineFailed("browser cannot open the UI", self._short(f"{w.prefix_browser} {exc.reason}")) from None

    def _browser_label(self, browser, cpus: list[int] | None) -> str:
        """Q5: '<kênh> <phiên bản> <headless|headed>' cộng ' pinned=<n>' hoặc ' unpinned' khi có giới hạn nhân."""
        w = self._c.web
        label = f"{w.browser_channel} {browser.version} {'headless' if w.headless else 'headed'}"
        if cpus is None:
            return label
        if browser.pinned_count > 0:
            return f"{label} pinned={browser.pinned_count}"
        self._notify.note("giả lập một phần: trình duyệt không bị giới hạn nhân")
        return f"{label} unpinned"

    def _copy_process_logs(self, data_root: str, run_dir: str) -> list[str]:
        """Lượt hỏi giờ của giao diện đến TRƯỚC phiên nên nằm ở nhật ký tiến trình, không ở nhật ký phiên: chép giữ nguyên tên."""
        w = self._c.web
        source_dir = os.path.join(data_root, w.process_log_dir)
        names = self._files.list_files(source_dir, w.process_log_prefix, w.process_log_suffix)
        for name in names:
            self._files.copy_file(os.path.join(source_dir, name), os.path.join(run_dir, name))
        return [os.path.join(run_dir, name) for name in names]

    def _ui_client_id(self, session_log: str, process_logs: list[str]) -> str:
        """Q7: đúng một client_id trong lượt hỏi giờ và xác nhận vẽ của cả hai nhật ký; không thì lần chạy hỏng."""
        w = self._c.web
        ids: set[str] = set()
        for path in [session_log] + process_logs:
            for line in self._files.read_lines(path):
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict) and event.get("event") in w.client_events \
                        and isinstance(event.get("client_id"), str):
                    ids.add(event["client_id"])
        if len(ids) != 1:
            raise EngineFailed("run did not see exactly one UI client", f"{w.prefix_ui} {len(ids)} client_id")
        return next(iter(ids))

    def _copy_log(self, data_root: str, summary: SessionSummary, destination: str) -> None:
        source = summary.log_path if os.path.isabs(summary.log_path) else os.path.join(data_root, summary.log_path)
        if not self._files.is_file(source):
            raise EngineFailed("engine session log is missing", "log_missing")
        self._files.copy_file(source, destination)

    def _engine_version(self, copied_log: str) -> str:
        c = self._c
        for line in self._files.read_lines(copied_log):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            detail = event.get("detail") if isinstance(event, dict) else None
            if isinstance(event, dict) and event.get("event") == c.engine_version_event \
                    and isinstance(detail, str):
                for part in detail.split(c.engine_version_separator):
                    part = part.strip()
                    if part.startswith(c.engine_version_prefix):
                        version = part[len(c.engine_version_prefix):].strip()
                        if version:
                            return version
                        break
        self._notify.note(f"warning: no '{c.engine_version_prefix}<x>' in the {c.engine_version_event} event; "
                          f"engine_version recorded as '{c.unknown_engine_version}'")
        return c.unknown_engine_version
