from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from typing import Callable

from .entities import (
    DatasetClip,
    DatasetInfo,
    LogEvent,
    ResourceRow,
    RunInfo,
    RunInvalid,
    RunMissing,
    ScoreRunConfig,
    TermRef,
    _is_int,
    _is_number,
)

LABEL_OK = 200
LABEL_NOT_FOUND = 404
COMET_INPUT_NAME = "comet_job.json"
COMET_OUTPUT_NAME = "comet_scores.json"
COMET_TEMP_PREFIX = "lt-bench-comet-"
STDERR_TAIL_CHARS = 400


class RunSource:
    """Lấy run_manifest chỉ qua `read_run_manifest` của run_replay (callable do Main trao; quy ước 3)."""

    def __init__(self, read_run: Callable[[dict], tuple[int, object]]) -> None:
        self._read_run = read_run

    def read(self, run_dir: str) -> RunInfo:
        try:
            label, body = self._read_run({"run_dir": run_dir})
        except ValueError:
            raise RunInvalid("run manifest is not valid", "run_manifest") from None
        if label == LABEL_NOT_FOUND:
            raise RunMissing("run manifest not found", "run_manifest")
        if label != LABEL_OK:
            raise RunInvalid("run manifest cannot be read", f"label {label}")
        return RunInfo.from_manifest(body)


class DatasetFiles:
    """Đọc dataset_manifest.json của bộ dữ liệu (storage_layer); hình dạng phải đúng kiểu hợp đồng."""

    def __init__(self, config: ScoreRunConfig) -> None:
        self._c = config

    def read(self, dataset_dir: str) -> DatasetInfo:
        path = os.path.join(dataset_dir, self._c.manifest_name)
        if not os.path.isfile(path):
            raise RunMissing("dataset manifest not found", self._c.manifest_name)
        try:
            with open(path, encoding="utf-8-sig") as handle:
                raw = json.load(handle)
            return self._parse(raw)
        except (OSError, ValueError, KeyError, TypeError):
            raise RunInvalid("dataset manifest is not valid", self._c.manifest_name) from None

    def _parse(self, raw: object) -> DatasetInfo:
        c = self._c
        if not isinstance(raw, dict) or set(raw) != set(c.manifest_keys) or not isinstance(raw["dataset_id"], str) \
                or not isinstance(raw["clips"], list):
            raise ValueError("manifest keys")
        clips: dict[str, DatasetClip] = {}
        for entry in raw["clips"]:
            if not isinstance(entry, dict) or set(entry) != set(c.clip_keys):
                raise ValueError("clip keys")
            terms = []
            for term in entry["terms"]:
                if not isinstance(term, dict) or set(term) != set(c.term_keys) or not isinstance(term["term"], str) \
                        or not isinstance(term["acceptable_translations"], list) \
                        or not all(isinstance(x, str) for x in term["acceptable_translations"]):
                    raise ValueError("term keys")
                terms.append(TermRef(term["term"], tuple(term["acceptable_translations"])))
            for key in ("clip_id", "speaker_id", "language"):
                if not isinstance(entry[key], str):
                    raise ValueError(key)
            for key in ("reference_text", "reference_translation", "translation_target_lang"):
                if entry[key] is not None and not isinstance(entry[key], str):
                    raise ValueError(key)
            if not isinstance(entry["expect_silence"], bool) or entry["clip_id"] in clips:
                raise ValueError("clip values")
            clips[entry["clip_id"]] = DatasetClip(
                entry["clip_id"], entry["speaker_id"], entry["language"], entry["reference_text"],
                entry["reference_translation"], entry["translation_target_lang"], tuple(terms), entry["expect_silence"],
            )
        return DatasetInfo(raw["dataset_id"], clips)


class RunLogFiles:
    """Đọc nhật ký và mẫu tài nguyên của một lần chạy, theo đường dẫn tương đối trong run_manifest."""

    def __init__(self, config: ScoreRunConfig) -> None:
        self._c = config

    def events(self, run_dir: str, relative_path: str) -> list[LogEvent]:
        path = self._resolve(run_dir, relative_path)
        events = []
        with open(path, encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    events.append(LogEvent.from_json_line(line))
                except ValueError:
                    raise RunInvalid("log file has a bad line", f"{relative_path}:{number}") from None
        return events

    def process_events(self, run_dir: str) -> list[LogEvent]:
        """Sự kiện của mọi nhật ký tiến trình (`engine-*.jsonl`) mà `bench run-ui` chép vào thư mục lần chạy."""
        c = self._c
        events: list[LogEvent] = []
        names = sorted(n for n in os.listdir(run_dir) if n.startswith(c.process_log_prefix)
                       and n.endswith(c.process_log_suffix) and os.path.isfile(os.path.join(run_dir, n)))
        for name in names:
            events.extend(self.events(run_dir, name))
        return events

    def samples(self, run_dir: str, relative_path: str) -> list[ResourceRow]:
        path = self._resolve(run_dir, relative_path)
        rows = []
        with open(path, encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                    if not isinstance(raw, dict) or not _is_number(raw.get("cpu_percent")) \
                            or not _is_number(raw.get("rss_mb")) or not _is_int(raw.get("wall_ms")):
                        raise ValueError("resource_sample")
                except ValueError:
                    raise RunInvalid("resource samples have a bad line", f"{relative_path}:{number}") from None
                rows.append(ResourceRow(float(raw["cpu_percent"]), float(raw["rss_mb"])))
        return rows

    def _resolve(self, run_dir: str, relative_path: str) -> str:
        if not relative_path or os.path.isabs(relative_path) or ".." in relative_path.replace("\\", "/").split("/"):
            raise RunInvalid("run manifest names a path outside the run directory", relative_path[:self._c.details_max_chars])
        path = os.path.join(run_dir, relative_path)
        if not os.path.isfile(path):
            raise RunMissing("run file not found", relative_path[:self._c.details_max_chars])
        return path


class ErrorCounter:
    """Đếm lỗi (thay + xóa + chèn) bằng jiwer. jiwer nạp lười; đầu vào đã chuẩn hóa."""

    def word_errors(self, reference: list[str], hypothesis: list[str]) -> int:
        return self._count(" ".join(reference), " ".join(hypothesis), len(reference), len(hypothesis), characters=False)

    def char_errors(self, reference: str, hypothesis: str) -> int:
        return self._count(reference, hypothesis, len(reference), len(hypothesis), characters=True)

    @staticmethod
    def _count(reference: str, hypothesis: str, ref_size: int, hyp_size: int, characters: bool) -> int:
        if ref_size == 0:
            return hyp_size
        if hyp_size == 0:
            return ref_size
        import jiwer

        output = jiwer.process_characters(reference, hypothesis) if characters else jiwer.process_words(reference, hypothesis)
        return output.substitutions + output.deletions + output.insertions


class ChrfScorer:
    """chrF++ (word_order=2) mức câu bằng sacrebleu, thang 0-100. sacrebleu nạp lười."""

    def __init__(self, word_order: int) -> None:
        self._word_order = word_order
        self._metric = None

    def sentence(self, hypothesis: str, reference: str) -> float:
        if self._metric is None:
            from sacrebleu.metrics import CHRF

            self._metric = CHRF(word_order=self._word_order)
        return float(self._metric.sentence_score(hypothesis, [reference]).score)


class CometScorer:
    """Chấm COMET trong tiến trình con của venv riêng (bench\\comet\\.venv), chỉ CPU; vào/ra là tệp JSON trong thư mục tạm."""

    def __init__(self, python: str, script: str, comet_dir: str, batch_size: int, threads: int, timeout_s: float) -> None:
        self._python, self._script, self._comet_dir = python, script, comet_dir
        self._batch_size, self._threads, self._timeout_s = batch_size, threads, timeout_s

    def scores(self, items: list[dict]) -> list[float]:
        """`items`: {"src", "mt", "ref"} từng phần tử; trả điểm cùng thứ tự."""
        if not items:
            return []
        if not os.path.isdir(self._comet_dir):
            raise RunMissing("COMET model directory not found", "comet_model_dir")
        with tempfile.TemporaryDirectory(prefix=COMET_TEMP_PREFIX) as work:
            job_path = os.path.join(work, COMET_INPUT_NAME)
            out_path = os.path.join(work, COMET_OUTPUT_NAME)
            with open(job_path, "w", encoding="utf-8") as handle:
                json.dump({"comet_dir": self._comet_dir, "batch_size": self._batch_size, "threads": self._threads,
                           "items": items}, handle, ensure_ascii=False)
            result = subprocess.run([self._python, self._script, job_path, out_path], stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=self._timeout_s)
            if result.returncode != 0 or not os.path.isfile(out_path):
                tail = (result.stderr or "")[-STDERR_TAIL_CHARS:].strip()
                raise RuntimeError(f"COMET child failed (exit {result.returncode}): {tail}")
            with open(out_path, encoding="utf-8") as handle:
                scores = json.load(handle)["scores"]
        if len(scores) != len(items):
            raise RuntimeError("COMET child returned a different number of scores")
        return [float(x) for x in scores]


class Notifier:
    """Dòng cảnh báo cho người chạy, ra stderr (stdout chỉ dành cho kết quả JSON của Main)."""

    def note(self, message: str) -> None:
        sys.stderr.write(message + "\n")
        sys.stderr.flush()
