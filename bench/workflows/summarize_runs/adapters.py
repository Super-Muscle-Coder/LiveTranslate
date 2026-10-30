from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Callable

from .entities import (
    ClipStat,
    Percentiles,
    RunInvalid,
    RunMeta,
    RunNotFound,
    RunRecord,
    SummarizeConfig,
)

LABEL_OK = 200
LABEL_NOT_FOUND = 404
LABEL_DATASET_INVALID = 422


def _percentiles(raw: dict) -> Percentiles:
    return Percentiles(float(raw["median"]), float(raw["p95"]), int(raw["sample_count"]))


def _record_from_score(body: dict) -> RunRecord:
    """Đọc run_score (bỏ qua trường thừa). Sai hình dạng là lỗi lập trình của bên gửi: ValueError."""
    try:
        latency, resources = body["latency"], body["resources"]
        clips = tuple(
            ClipStat(c["clip_id"], c["speaker_id"], c["ref_words"], c["asr_errors"], c["ref_chars"], c["asr_char_errors"],
                     c["chrf_plus_plus"], c["comet"], c["terms_total"], c["terms_correct"], c["subtitles_generated"])
            for c in body["clip_scores"]
        )
        return RunRecord(
            run_id=body["run_id"], label=body["label"], source_lang=body["direction"]["source_lang"],
            target_lang=body["direction"]["target_lang"], clips=clips,
            first_text=_percentiles(latency["first_text_ms"]), finalize=_percentiles(latency["finalize_ms"]),
            translation=_percentiles(latency["translation_ms"]), translate_only=_percentiles(latency["translate_only_ms"]),
            asr_rtf_median=float(latency["asr_rtf_median"]), cpu_p95_percent=float(resources["cpu_p95_percent"]),
            rss_peak_mb=float(resources["rss_peak_mb"]), rss_last_mb=float(resources["rss_last_mb"]),
            flicker_ratio=float(body["flicker_ratio"]), mean_revisions_per_segment=float(body["mean_revisions_per_segment"]),
            placeholders_broken=int(body["placeholders_broken"]), chunks_dropped=int(body["chunks_dropped"]),
            reading_speed_over_limit_ratio=body["reading_speed_over_limit_ratio"],
            finalize_decode=_percentiles(latency["finalize_decode_ms"]), unassigned_segments=int(body["unassigned_segments"]),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("score_run returned a body that is not a run_score") from exc


class ScoreCaller:
    """Gọi score_run qua điểm giao tiếp in_process đã khai báo (callable do Main trao); đổi nhãn lỗi thành lỗi của workflow này."""

    def __init__(self, score_run: Callable[[dict], tuple[int, object]]) -> None:
        self._score_run = score_run

    def score(self, run_dir: str, dataset_dir: str) -> RunRecord:
        label, body = self._score_run({"run_dir": run_dir, "dataset_dir": dataset_dir})
        if label == LABEL_OK:
            return _record_from_score(body)
        name = os.path.basename(os.path.normpath(run_dir))
        message = body.get("message", "score_run failed") if isinstance(body, dict) else "score_run failed"
        details = body.get("details") if isinstance(body, dict) else None
        text = f"{name}: {details}" if details else name
        if label == LABEL_NOT_FOUND:
            raise RunNotFound(message, text)
        if label == LABEL_DATASET_INVALID:
            raise RunInvalid(message, text)
        raise RuntimeError(f"score_run returned label {label}")


class RunMetaFiles:
    """Đọc từ thư mục lần chạy phần mà run_score không mang: dataset_id, cpu_core_limit (run_manifest.json) và `detail` của
    session_start (nhật ký). Chỉ đọc."""

    def __init__(self, config: SummarizeConfig) -> None:
        self._c = config

    def read(self, run_dir: str) -> RunMeta:
        manifest_path = os.path.join(run_dir, self._c.run_manifest_name)
        if not os.path.isfile(manifest_path):
            raise RunNotFound("run manifest not found", os.path.basename(os.path.normpath(run_dir)))
        try:
            with open(manifest_path, encoding="utf-8-sig") as handle:
                manifest = json.load(handle)
            dataset_id, limit, log_name = manifest["dataset_id"], manifest["cpu_core_limit"], manifest["log_events_path"]
            ui_client_id, ui_browser = manifest["ui_client_id"], manifest["ui_browser"]
            if not isinstance(dataset_id, str) or not isinstance(log_name, str) \
                    or (limit is not None and (not isinstance(limit, int) or isinstance(limit, bool))) \
                    or any(x is not None and not isinstance(x, str) for x in (ui_client_id, ui_browser)):
                raise ValueError("types")
        except (OSError, ValueError, KeyError, TypeError):
            raise RunInvalid("run manifest is not valid", self._c.run_manifest_name) from None
        return RunMeta(dataset_id, limit, self._session_detail(run_dir, log_name), ui_client_id, ui_browser)

    def _session_detail(self, run_dir: str, log_name: str) -> str | None:
        if not log_name or os.path.isabs(log_name) or ".." in log_name.replace("\\", "/").split("/"):
            return None
        path = os.path.join(run_dir, log_name)
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict) and event.get("event") == self._c.session_start_event:
                    detail = event.get("detail")
                    return detail if isinstance(detail, str) else None
        return None


class ReportFiles:
    """Ghi báo cáo. Không bao giờ ghi đè một báo cáo có sẵn."""

    def write(self, output_dir: str, file_name: str, text: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        stem, suffix = os.path.splitext(file_name)
        for attempt in range(1, 1000):
            name = file_name if attempt == 1 else f"{stem}-{attempt}{suffix}"
            path = os.path.join(output_dir, name)
            try:
                with open(path, "x", encoding="utf-8", newline="\n") as handle:
                    handle.write(text)
            except FileExistsError:
                continue
            return os.path.abspath(path)
        raise FileExistsError("too many reports with the same timestamp")


class Clock:
    def utc_stamp(self, fmt: str) -> str:
        return datetime.now(timezone.utc).strftime(fmt)
