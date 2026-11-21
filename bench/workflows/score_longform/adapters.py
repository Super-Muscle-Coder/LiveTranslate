from __future__ import annotations

import json
import os
from typing import Callable

from .entities import (
    AnswerClip, AnswerKey, ClipOffset, InputInvalid, LogEvent, LongformConfig, NotFound, RefBoundary, RunInfo, Utterance,
    is_int,
)

LABEL_OK = 200
LABEL_NOT_FOUND = 404


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("not a string")
    return value


def _int(value: object) -> int:
    if not is_int(value):
        raise ValueError("not an integer")
    return value  # type: ignore[return-value]


def _exact(raw: object, keys: list[str]) -> dict:
    if not isinstance(raw, dict) or set(raw) != set(keys):
        raise ValueError("keys")
    return raw


class RunSource:
    """Lấy run_manifest chỉ qua `read_run_manifest` của run_replay (callable do Main trao; quy ước 3)."""

    def __init__(self, read_run: Callable[[dict], tuple[int, object]]) -> None:
        self._read_run = read_run

    def read(self, run_dir: str) -> RunInfo:
        try:
            label, body = self._read_run({"run_dir": run_dir})
        except ValueError:
            raise InputInvalid("run manifest is not valid", "run_manifest") from None
        if label == LABEL_NOT_FOUND:
            raise NotFound("run manifest not found", "run_manifest")
        if label != LABEL_OK:
            raise InputInvalid("run manifest cannot be read", f"label {label}")
        try:
            return RunInfo(
                run_id=_str(body["run_id"]), label=_str(body["label"]), dataset_id=_str(body["dataset_id"]),
                clip_offsets=tuple(ClipOffset(_str(o["clip_id"]), _int(o["start_stream_ms"]), _int(o["end_stream_ms"]))
                                   for o in body["clip_offsets"]),
                log_events_path=_str(body["log_events_path"]),
            )
        except (KeyError, TypeError, ValueError):
            raise InputInvalid("run manifest is not valid", "run_manifest") from None


class RunLogFiles:
    """Đọc nhật ký của một lần chạy theo đường dẫn tương đối trong run_manifest. Chỉ giữ trường cần."""

    def __init__(self, config: LongformConfig) -> None:
        self._c = config

    def events(self, run_dir: str, relative_path: str) -> list[LogEvent]:
        path = self._resolve(run_dir, relative_path)
        events: list[LogEvent] = []
        with open(path, encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                    if not isinstance(raw, dict) or not isinstance(raw.get("event"), str):
                        raise ValueError("log event")
                    value = raw.get("value_ms")
                    events.append(LogEvent(
                        event=raw["event"],
                        segment_id=raw["segment_id"] if is_int(raw.get("segment_id")) else None,
                        stream_ms=raw["stream_ms"] if is_int(raw.get("stream_ms")) else None,
                        value_ms=float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None,
                        text=raw["text"] if isinstance(raw.get("text"), str) else None,
                    ))
                except ValueError:
                    raise InputInvalid("log file has a bad line", f"{relative_path}:{number}") from None
        return events

    def _resolve(self, run_dir: str, relative_path: str) -> str:
        if not relative_path or os.path.isabs(relative_path) or ".." in relative_path.replace("\\", "/").split("/"):
            raise InputInvalid("run manifest names a path outside the run directory",
                               relative_path[:self._c.details_max_chars])
        path = os.path.join(run_dir, relative_path)
        if not os.path.isfile(path):
            raise NotFound("run file not found", relative_path[:self._c.details_max_chars])
        return path


class DatasetFiles:
    """Chỉ lấy dataset_id của dataset_manifest.json để đối chiếu với run_manifest và answer_key."""

    def __init__(self, config: LongformConfig) -> None:
        self._c = config

    def dataset_id(self, dataset_dir: str) -> str:
        path = os.path.join(dataset_dir, self._c.manifest_name)
        if not os.path.isfile(path):
            raise NotFound("dataset manifest not found", self._c.manifest_name)
        try:
            with open(path, encoding="utf-8-sig") as handle:
                return _str(json.load(handle)["dataset_id"])
        except (OSError, ValueError, KeyError, TypeError):
            raise InputInvalid("dataset manifest is not valid", self._c.manifest_name) from None


class AnswerKeyFiles:
    """Đọc answer_key.json (storage_layer); hình dạng đúng kiểu longform_answer_key, trường thừa bị từ chối."""

    def __init__(self, keys: dict) -> None:
        self._k = keys

    def read(self, path: str) -> AnswerKey:
        if not os.path.isfile(path):
            raise NotFound("answer key not found", "answer_key")
        try:
            with open(path, encoding="utf-8-sig") as handle:
                raw = json.load(handle)
            raw = _exact(raw, self._k["answer_key_keys"])
            clips = tuple(self._clip(c) for c in raw["clips"])
            return AnswerKey(_str(raw["dataset_id"]), clips)
        except (OSError, ValueError, KeyError, TypeError):
            raise InputInvalid("answer key is not valid", "answer_key") from None

    def _clip(self, raw: object) -> AnswerClip:
        k = self._k
        raw = _exact(raw, k["clip_keys"])
        utterances = []
        for u in raw["utterances"]:
            u = _exact(u, k["utterance_keys"])
            utterances.append(Utterance(_int(u["index"]), _int(u["start_ms"]), _int(u["end_ms"]), _str(u["reference_text"])))
        boundaries = []
        for b in raw["boundaries"]:
            b = _exact(b, k["boundary_keys"])
            boundaries.append(RefBoundary(_int(b["position_ms"]), _int(b["gap_ms"])))
        return AnswerClip(_str(raw["clip_id"]), tuple(utterances), tuple(boundaries))


class ScoreFiles:
    """Ghi longform_score.json vào <output_dir>/<run_id>/."""

    def __init__(self, config: LongformConfig) -> None:
        self._c = config

    def write(self, output_dir: str, run_id: str, body: dict) -> None:
        folder = os.path.join(output_dir, run_id)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, self._c.output_name), "w", encoding="utf-8") as handle:
            json.dump(body, handle, ensure_ascii=False, indent=1)
