from __future__ import annotations

from .entities import (
    ERR_DATASET_INVALID,
    ERR_NOT_FOUND,
    ERR_VALIDATION,
    ORDER_KEYS,
    REPORT_KEYS,
    SUGGESTION_KEYS,
    Decision,
    OrderInvalid,
    SummaryError,
    SummaryOrder,
)
from .services import Findings, SummarizeRunsService

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_DATASET_INVALID = 422
LABEL_INTERNAL = 500
ERR_INTERNAL = "ERR_INTERNAL"
LABELS_BY_CODE = {
    ERR_VALIDATION: LABEL_VALIDATION, ERR_NOT_FOUND: LABEL_NOT_FOUND, ERR_DATASET_INVALID: LABEL_DATASET_INVALID,
}

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def suggestion_dict(decision: Decision) -> dict:
    data = {"stage": decision.stage, "suggested_choice": decision.chosen, "rule_step": decision.rule_step,
            "evidence": decision.evidence}
    assert tuple(data) == SUGGESTION_KEYS
    return data


def report_dict(findings: Findings) -> dict:
    data = {"report_path": findings.report_path, "comparison_count": findings.comparison_count,
            "suggestions": [suggestion_dict(d) for d in findings.decisions]}
    assert tuple(data) == REPORT_KEYS
    return data


class SummarizeRunsRouter:
    """Điểm giao tiếp summarize_cli (form cli, `bench summarize`). Chỉ kiểm hình dạng và đổi định dạng."""

    def __init__(self, service: SummarizeRunsService) -> None:
        self._service = service

    def summarize_cli(self, order: object) -> Result:
        try:
            return LABEL_OK, report_dict(self._service.summarize(self._parse(order)))
        except SummaryError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # noqa: BLE001 - lỗi không lường trước
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, f"{type(exc).__name__}: {exc}")

    @staticmethod
    def _parse(raw: object) -> SummaryOrder:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            raise OrderInvalid("order keys are wrong",
                               f"missing={sorted(set(ORDER_KEYS) - set(raw))} extra={sorted(set(raw) - set(ORDER_KEYS))}")
        for key in ("run_dirs", "baseline_run_dirs"):
            value = raw[key]
            if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
                raise OrderInvalid(f"{key} must be a list of non-empty strings", key)
        for key in ("dataset_dir", "output_dir"):
            if not isinstance(raw[key], str) or not raw[key]:
                raise OrderInvalid(f"{key} must be a non-empty string", key)
        if not _is_int(raw["bootstrap_rounds"]):
            raise OrderInvalid("bootstrap_rounds must be an integer", "bootstrap_rounds")
        return SummaryOrder(tuple(raw["run_dirs"]), raw["dataset_dir"], tuple(raw["baseline_run_dirs"]),
                            raw["bootstrap_rounds"], raw["output_dir"])
