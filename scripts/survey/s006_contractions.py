# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: s006_contractions
# last_updated_by: coding-agent@2026-10-31#009
# last_updated_at: 2026-10-31T10:50:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-S006-003
#     content: >
#       Viec 2 không giải mã lại: đọc s002_asr.jsonl (Parakeet, ds-clean, selection), tính lại số lỗi từ chữ thô
#       (phải khớp cột errors đã lưu), rồi thêm bước mở rộng dạng rút gọn đối xứng. Số chẩn đoán KHÔNG thay số chính thức.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-006 Viec 2: share of Parakeet WER on D-1a `ds-clean` (selection) caused by contractions. Diagnostic only.

  python s006_contractions.py     # writes results/survey/s006_contractions.json, prints the table
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402
import s006_common as S  # noqa: E402

OUT = S.RESULTS / "s006_contractions.json"


def load_rows() -> list:
    rows = [r for r in C.read_jsonl(C.ASR_OUT)
            if r.get("kind") == "clip" and r["model"] == S.S002_MODEL and r["dataset_id"] == S.S002_DATASET]
    if any(r["split"] != C.SELECTION for r in rows):
        raise C.TestSplitRefused("a non-selection row reached S-006")
    rows.sort(key=lambda r: r["clip_id"])
    return rows


def analyse(rows: list) -> dict:
    scored = []
    for r in rows:
        pair = S.count_errors_pair(r["reference"], r["hypothesis"])
        if pair["errors"] != r["errors"] or pair["ref_words"] != r["ref_words"]:
            raise SystemExit(f"S-006: STOP - recomputed official counts differ from s002_asr.jsonl at {r['clip_id']}")
        scored.append({**pair, "clip_id": r["clip_id"]})
    official = S.pooled_percent(scored, "errors", "ref_words")
    diag = S.pooled_percent(scored, "errors_expanded", "ref_words_expanded")

    def difference(idx):
        return S.pooled_percent(scored, "errors_expanded", "ref_words_expanded", idx) \
            - S.pooled_percent(scored, "errors", "ref_words", idx)
    boot = C.paired_bootstrap(len(scored), difference)
    own_official = C.paired_bootstrap(len(scored), lambda idx: S.pooled_percent(scored, "errors", "ref_words", idx))
    own_diag = C.paired_bootstrap(len(scored), lambda idx: S.pooled_percent(scored, "errors_expanded", "ref_words_expanded", idx))
    changed = [s["clip_id"] for s in scored if s["errors_expanded"] != s["errors"]]
    return {"session": S.SESSION, "model": S.S002_MODEL, "dataset": S.S002_DATASET, "split": C.SELECTION,
            "clips": len(scored), "ref_words": sum(s["ref_words"] for s in scored),
            "ref_words_expanded": sum(s["ref_words_expanded"] for s in scored),
            "errors": sum(s["errors"] for s in scored), "errors_expanded": sum(s["errors_expanded"] for s in scored),
            "wer_official_percent": official, "wer_diagnostic_percent": diag,
            "official_ci": [own_official["ci_low"], own_official["ci_high"]],
            "diagnostic_ci": [own_diag["ci_low"], own_diag["ci_high"]],
            "difference_points": boot["point"], "difference_ci": [boot["ci_low"], boot["ci_high"]],
            "difference_excludes_zero": boot["excludes_zero"], "bootstrap_rounds": boot["rounds"],
            "bootstrap_seed": boot["seed"], "clips_with_changed_error_count": len(changed),
            "contraction_list": S.CONTRACTION_LIST_NOTE, "diagnostic_only": True}


def main() -> int:
    result = analyse(load_rows())
    if round(result["wer_official_percent"], 1) != S.S002_OFFICIAL_PERCENT:
        print(f"S-006: STOP - official WER {result['wer_official_percent']:.2f}% does not reproduce "
              f"{S.S002_OFFICIAL_PERCENT}% of S-002")
        OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return 2
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
