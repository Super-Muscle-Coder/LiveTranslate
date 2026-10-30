from __future__ import annotations

from .entities import (
    CLIP_SCORE_KEYS,
    ERR_DATASET_INVALID,
    ERR_NOT_FOUND,
    LATENCY_KEYS,
    PERCENTILE_KEYS,
    QUERY_KEYS,
    RESOURCE_KEYS,
    RUN_SCORE_KEYS,
    ClipScore,
    RunScore,
    ScoreError,
)
from .services import ScoreRunService

LABEL_OK = 200
LABEL_NOT_FOUND = 404
LABEL_DATASET_INVALID = 422
LABELS_BY_CODE = {ERR_NOT_FOUND: LABEL_NOT_FOUND, ERR_DATASET_INVALID: LABEL_DATASET_INVALID}

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def _clip_dict(clip: ClipScore) -> dict:
    data = {key: getattr(clip, key) for key in CLIP_SCORE_KEYS}
    return data


def run_score_dict(score: RunScore) -> dict:
    """Đúng các trường của kiểu run_score; không trường nội bộ nào đi ra ranh giới."""
    latency = {key: score.latency[key] for key in LATENCY_KEYS}
    for key in LATENCY_KEYS[:4] + LATENCY_KEYS[5:]:
        assert tuple(latency[key]) == PERCENTILE_KEYS
    data = {
        "run_id": score.run_id, "label": score.label,
        "direction": {"source_lang": score.source_lang, "target_lang": score.target_lang},
        "clip_scores": [_clip_dict(c) for c in score.clip_scores], "latency": latency,
        "resources": {key: score.resources[key] for key in RESOURCE_KEYS},
        "flicker_ratio": score.flicker_ratio, "mean_revisions_per_segment": score.mean_revisions_per_segment,
        "placeholders_broken": score.placeholders_broken, "chunks_dropped": score.chunks_dropped,
        "reading_speed_over_limit_ratio": score.reading_speed_over_limit_ratio,
        "unassigned_segments": score.unassigned_segments,
    }
    assert tuple(data) == RUN_SCORE_KEYS
    return data


class ScoreRunRouter:
    """Điểm giao tiếp score_in_process (in_process, `score_run`, gọi bởi summarize_runs).

    Chỉ kiểm hình dạng và đổi định dạng. Hợp đồng không có mã 400 cho điểm này: input sai hình dạng là ValueError.
    """

    def __init__(self, service: ScoreRunService) -> None:
        self._service = service

    def score_in_process(self, query: object) -> Result:
        if not isinstance(query, dict) or set(query) != set(QUERY_KEYS) \
                or not all(isinstance(query[k], str) and query[k] for k in QUERY_KEYS):
            raise ValueError("score_query must be {run_dir, dataset_dir}, both non-empty strings")
        try:
            return LABEL_OK, run_score_dict(self._service.score(query["run_dir"], query["dataset_dir"]))
        except ScoreError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
