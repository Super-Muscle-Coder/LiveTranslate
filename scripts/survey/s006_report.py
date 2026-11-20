# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: s006_report
# last_updated_by: coding-agent@2026-10-31#009
# last_updated_at: 2026-10-31T11:10:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-S006-005
#     content: >
#       Báo cáo đọc s006_data.json, s006_contractions.json, s006_asr.jsonl; kết luận theo quy tắc chốt trước trong plan
#       (WER <= 3% và không quá 2 lần số công bố), không tự nới.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-006 Viec 4: aggregate s006_asr.jsonl, bootstrap per utterance, write s006_report.md + s006_summary.json."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402
import s006_common as S  # noqa: E402


def num(x, digits=2):
    return f"{x:.{digits}f}".replace(".", ",")


def bootstrap_rate(errors, words):
    errors, words = np.asarray(errors), np.asarray(words)
    return C.paired_bootstrap(len(errors), lambda idx: 100 * errors[idx].sum() / words[idx].sum())


def decide(wer_percent: float, published: float) -> tuple:
    ok = bool(wer_percent <= S.WER_LIMIT_PERCENT and wer_percent <= S.WER_LIMIT_VS_PUBLISHED * published)
    if ok:
        return ok, ("WER test-clean ≤ 3% và không quá 2 lần số công bố: cách giải mã và chuẩn hóa ổn; 14,2% trên D-1a "
                    "chủ yếu do giọng và điều kiện thu.")
    return ok, ("WER test-clean > 3% (hoặc quá 2 lần số công bố): nghi cách giải mã hoặc chuẩn hóa. **Dừng và báo, "
                "không thử sửa** (plan 009).")


def main() -> int:
    data = json.loads(S.DATA_JSON.read_text(encoding="utf-8"))
    contr = json.loads((S.RESULTS / "s006_contractions.json").read_text(encoding="utf-8"))
    rows = sorted([r for r in C.read_jsonl(S.ASR_OUT) if r.get("kind") == "utterance"], key=lambda r: r["utt_id"])
    if len(rows) != data["utterances"]:
        print(f"S-006: STOP - {len(rows)} decoded of {data['utterances']} utterances")
        return 2
    errors = [r["errors"] for r in rows]
    words = [r["ref_words"] for r in rows]
    exp_errors = [r["errors_expanded"] for r in rows]
    exp_words = [r["ref_words_expanded"] for r in rows]
    off = bootstrap_rate(errors, words)
    dia = bootstrap_rate(exp_errors, exp_words)
    published = data["published_wer_percent_librispeech_clean"]
    ok, verdict = decide(off["point"], published)
    audio_hours = sum(r["audio_seconds"] for r in rows) / 3600
    summary = {"session": S.SESSION, "utterances": len(rows), "audio_hours": audio_hours, "ref_words": sum(words),
               "errors": sum(errors), "wer_percent": float(off["point"]), "wer_ci": [off["ci_low"], off["ci_high"]],
               "wer_expanded_percent": float(dia["point"]), "wer_expanded_ci": [dia["ci_low"], dia["ci_high"]],
               "published_wer_percent": published, "rule_passed": ok, "bootstrap_rounds": off["rounds"],
               "bootstrap_seed": off["seed"], "d1a_official_percent": contr["wer_official_percent"],
               "d1a_diagnostic_percent": contr["wer_diagnostic_percent"], "recorded_at": C.now_iso()}
    S.SUMMARY_OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    def ci(low, high):
        return f"[{num(low, 1)}%; {num(high, 1)}%]"

    lines = [
        "# S-006 — Đối chiếu WER tiếng Anh của Parakeet trên LibriSpeech test-clean",
        "",
        "> **Đây là phép chẩn đoán, không thay số của D-1a.** LibriSpeech là giọng bản ngữ đọc sách, khác tình huống "
        "dùng thật (nói tự nhiên, micro laptop, người Việt nói tiếng Anh). Phiên không chọn mô hình, không đổi ngưỡng "
        "12%, không đổi cách chấm của bench.",
        "",
        f"Nguồn: OpenSLR SLR12 ({data['source_page']}), giấy phép {data['license']}; MD5 khớp `md5sum.txt` "
        f"(`{data['md5_actual']}`). Bản chụp trang, `md5sum.txt` và thẻ mô hình ở `results/survey/s006_license/`.",
        "",
        "## 1. Dạng rút gọn trên D-1a (không giải mã lại)",
        "",
        f"Parakeet, `ds-clean`, phần `selection`, {contr['clips']} đoạn. Chẩn đoán mở rộng dạng rút gọn tiếng Anh "
        "áp cả hai phía sau chuẩn hóa S3 (danh sách ở mục 4). **Số chính thức vẫn là dòng đầu.**",
        "",
        "| Cách chấm | Số từ tham chiếu | Số lỗi | WER gộp [95%] |",
        "|---|---|---|---|",
        f"| Chính thức (S3) | {contr['ref_words']} | {contr['errors']} | {num(contr['wer_official_percent'], 1)}% "
        f"{ci(*contr['official_ci'])} |",
        f"| Chẩn đoán (S3 + mở rộng dạng rút gọn) | {contr['ref_words_expanded']} | {contr['errors_expanded']} | "
        f"{num(contr['wer_diagnostic_percent'], 1)}% {ci(*contr['diagnostic_ci'])} |",
        "",
        f"Hiệu (chẩn đoán − chính thức): {num(contr['difference_points'])} điểm "
        f"[{num(contr['difference_ci'][0])}; {num(contr['difference_ci'][1])}], bootstrap ghép cặp theo đoạn "
        f"({contr['bootstrap_rounds']} vòng, seed {contr['bootstrap_seed']})"
        f"{', khoảng không chứa 0' if contr['difference_excludes_zero'] else ', khoảng chứa 0'}. "
        f"{contr['clips_with_changed_error_count']} đoạn đổi số lỗi.",
        "",
        "## 2. LibriSpeech test-clean",
        "",
        "| Mô hình | Số câu | Số giờ | Số từ | WER gộp [95%] | WER chẩn đoán (dạng rút gọn) [95%] | Số công bố |",
        "|---|---|---|---|---|---|---|",
        f"| `parakeet_tdt_0.6b_v2` int8 | {len(rows)} | {num(audio_hours)} | {sum(words)} | "
        f"{num(off['point'])}% {ci(off['ci_low'], off['ci_high'])} | {num(dia['point'])}% "
        f"{ci(dia['ci_low'], dia['ci_high'])} | {num(published)}% (thẻ mô hình: {data['model_card_url']}) |",
        "",
        "Khoảng tin cậy: bootstrap lấy mẫu lại câu, 1000 vòng, seed cố định. WER gộp = tổng lỗi / tổng từ. "
        "Số công bố là của bản gốc NVIDIA (độ chính xác đầy đủ, bộ giải mã và chuẩn hóa của họ); bản của ta là int8 "
        "qua sherpa-onnx, tham số S-002 (2 luồng, giải mã tham lam, cả câu, không VAD).",
        "",
        "## 3. Kết luận theo quy tắc chốt trước",
        "",
        verdict,
        "",
        f"WER đo {num(off['point'])}%; ngưỡng 3%; hai lần số công bố {num(2 * published)}%.",
        "",
        "## 4. Giới hạn",
        "",
        "- Một mô hình, một bộ thử công khai đọc sách; không nói được gì về hội thoại tự nhiên.",
        "- Không đo tốc độ hay bộ nhớ (`decode_seconds` trong `s006_asr.jsonl` không phải số đo tốc độ: máy dùng chung với phiên khác).",
        "- Danh sách mở rộng dạng rút gọn do phiên này chọn, chỉ để chẩn đoán; `'s` sở hữu để nguyên, `'d` mở rộng thành "
        "*would* (xấp xỉ, có thể là *had*). Danh sách: " + contr["contraction_list"] + ".",
        "- Chênh lệch với số công bố còn do int8, chuẩn hóa (tham chiếu LibriSpeech viết hoa không dấu câu) và bộ giải mã.",
        "",
    ]
    S.REPORT_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
