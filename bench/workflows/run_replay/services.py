# ===WCA-CHECKPOINT-START===
# workflow: run_replay
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-10-24#003b
# last_updated_at: 2026-10-24T09:00:00+07:00
#
# EXPERIENCES:
#   - id: run_replay-EXP-001
#     content: >
#       Trên Windows, venv\Scripts\python.exe là trình khởi chạy sinh một tiến trình con là interpreter thật. Popen.pid
#       là trình khởi chạy: lấy mẫu CPU/RSS chỉ của nó ra gần 0, Popen.kill() không giết tiến trình con, và cpu_affinity
#       đặt sau Popen có thể đến sau khi con đã sinh. Vì vậy adapters lấy mẫu CẢ CÂY (psutil children recursive), giết
#       cả cây khi hết hạn, và đặt affinity lặp lại trong cửa sổ affinity_settle_ms rồi mỗi lần lấy mẫu.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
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
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import PureWindowsPath

from .adapters import ClipAudioStore, Clock, EngineProcess, EngineRunner, Notifier, RunFiles
from .entities import (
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
    """R1-R11. Dựng dữ liệu riêng cho mỗi lần lặp, chạy engine ở chế độ cli, ghi run_manifest."""

    def __init__(self, config: RunReplayConfig, files: RunFiles, audio: ClipAudioStore, engine: EngineRunner,
                 clock: Clock, notifier: Notifier) -> None:
        self._c = config
        self._files = files
        self._audio = audio
        self._engine = engine
        self._clock = clock
        self._notify = notifier
        self._id_re = config.id_regex()

    # ------------------------------------------------------------------ điểm vào
    def run(self, order: ReplayOrder) -> list[RunManifest]:
        self._check_order(order)
        dataset = self._load_dataset(order.dataset_dir)
        clips = self._select(dataset, order.clip_ids)
        audio = self._load_audio(order.dataset_dir, clips)
        parts, offsets, total_samples = self._plan(clips, audio)
        duration_s = total_samples / self._c.sample_rate_hz
        manifests: list[RunManifest] = []
        for repeat_index in range(order.repeat_count):
            try:
                manifests.append(self._run_once(order, dataset, offsets, parts, duration_s, repeat_index))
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
                  duration_s: float, repeat_index: int) -> RunManifest:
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
        try:
            for archive in order.pack_archives:
                self._import_pack(data_root, archive)
            wav_path = os.path.join(temp_dir, c.composed_wav_name)
            self._audio.write_wav(wav_path, parts, c.sample_rate_hz)
            request_path = os.path.join(temp_dir, c.request_name)
            self._files.write_text(request_path, json.dumps(self._request(order, wav_path)))
            started_wall_ms, summary, samples = self._replay(order, data_root, request_path, duration_s)
            log_path = os.path.join(run_dir, c.log_events_name)
            self._copy_log(data_root, summary, log_path)
            samples_path = os.path.join(run_dir, c.resource_samples_name)
            self._files.write_text(samples_path, "".join(json.dumps(asdict(s)) + "\n" for s in samples))
            manifest = RunManifest(
                run_id=run_id, label=order.label, dataset_id=dataset.dataset_id, direction=order.direction,
                repeat_index=repeat_index, cpu_core_limit=order.cpu_core_limit, tuning=order.tuning,
                engine_version=self._engine_version(log_path), started_wall_ms=started_wall_ms,
                clip_offsets=offsets, log_events_path=c.log_events_name, resource_samples_path=c.resource_samples_name,
                session=summary,
            )
            self._files.write_text(os.path.join(run_dir, c.run_manifest_name),
                                   json.dumps(asdict(manifest), ensure_ascii=False, indent=2) + "\n")
            return manifest
        except BaseException:
            self._files.remove_tree(run_dir)
            raise
        finally:
            self._files.remove_tree(temp_dir)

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
