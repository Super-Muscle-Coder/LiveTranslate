from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from typing import Callable

from .entities import InputInvalid, NotFound, RunInfo, ScoreTextConfig

LABEL_OK = 200
LABEL_NOT_FOUND = 404
COMET_INPUT_NAME = "comet_job.json"
COMET_OUTPUT_NAME = "comet_scores.json"
COMET_TEMP_PREFIX = "lt-bench-comet-"
STDERR_TAIL_CHARS = 400
REVISION_CHARS = 40


class ManifestSource:
    """Lấy text_eval_manifest chỉ qua `read_text_eval_manifest` của run_text_eval (callable do Main trao; quy ước 3)."""

    def __init__(self, config: ScoreTextConfig, read_manifest: Callable[[dict], tuple[int, object]]) -> None:
        self._c = config
        self._read_manifest = read_manifest

    def read(self, run_dir: str) -> RunInfo:
        code = self._c.codes["manifest_shape"]
        try:
            label, body = self._read_manifest({"run_dir": run_dir})
        except ValueError:
            raise InputInvalid("text eval manifest is not valid", code) from None
        if label == LABEL_NOT_FOUND:
            raise NotFound("text eval manifest not found", "text_eval_manifest")
        if label != LABEL_OK:
            raise InputInvalid("text eval manifest cannot be read", f"{code} label {label}")
        try:
            direction = body["direction"]
            return RunInfo(
                run_id=_str(body["run_id"]), label=_str(body["label"]), source_lang=_str(direction["source_lang"]),
                target_lang=_str(direction["target_lang"]), sentences_path=_str(body["sentences_path"]),
                sentence_ids=tuple(_str(x) for x in _list(body["sentence_ids"])), result_path=_str(body["result_path"]),
            )
        except (KeyError, TypeError, ValueError):
            raise InputInvalid("text eval manifest is not valid", code) from None


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("not a string")
    return value


def _list(value: object) -> list:
    if not isinstance(value, list):
        raise ValueError("not a list")
    return value


class ScoreFiles:
    """Hành động hệ tệp. Không quyết định gì: Services chọn đường dẫn và trình tự."""

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def read_bytes(self, path: str) -> bytes | None:
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()

    def write_json_replacing(self, path: str, data: dict) -> None:
        """Ghi tạm cạnh đích rồi đổi tên; ghi đè tệp cũ."""
        directory = os.path.dirname(path)
        handle, temp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=directory)
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
                json.dump(data, out, ensure_ascii=False, indent=2)
                out.write("\n")
            os.replace(temp_path, path)
        except BaseException:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise


class ChrfScorer:
    """chrF++ (word_order=2) mức câu bằng sacrebleu, thang 0-100 (như score_run). sacrebleu nạp lười."""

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

    def __init__(self, config: ScoreTextConfig, python: str, script: str, comet_dir: str) -> None:
        self._c = config
        self._python, self._script, self._comet_dir = python, script, comet_dir

    def model_label(self) -> str:
        """`<tên>@<commit>`; commit là dòng đầu tệp siêu dữ liệu của mô hình đã tải, không đọc được thì chỉ tên."""
        c = self._c
        path = os.path.join(self._comet_dir, c.comet_model_dir_name, *c.comet_revision_file_parts)
        try:
            with open(path, encoding="utf-8") as handle:
                revision = handle.readline().strip()
        except OSError:
            return c.comet_model_name
        if len(revision) != REVISION_CHARS or any(ch not in "0123456789abcdef" for ch in revision):
            return c.comet_model_name
        return f"{c.comet_model_name}@{revision}"

    def check_available(self) -> None:
        if not os.path.isdir(self._comet_dir):
            raise NotFound("COMET model directory not found", "comet_model_dir")

    def scores(self, items: list[dict]) -> list[float]:
        """`items`: {"src", "mt", "ref"} từng phần tử; trả điểm cùng thứ tự, cả lô một lần."""
        if not items:
            return []
        self.check_available()
        c = self._c
        with tempfile.TemporaryDirectory(prefix=COMET_TEMP_PREFIX) as work:
            job_path = os.path.join(work, COMET_INPUT_NAME)
            out_path = os.path.join(work, COMET_OUTPUT_NAME)
            with open(job_path, "w", encoding="utf-8") as handle:
                json.dump({"comet_dir": self._comet_dir, "batch_size": c.comet_batch_size, "threads": c.comet_threads,
                           "items": items}, handle, ensure_ascii=False)
            result = subprocess.run([self._python, self._script, job_path, out_path], stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=c.comet_timeout_s)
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
