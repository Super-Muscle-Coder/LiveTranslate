"""S-027: s027_raw_<stamp>.json (+ the check json, the dev raw of S-025b, the pytest logs) -> results/survey/s027_report.md.
Aggregate numbers only; no test-set text. Thresholds: .plans/v5/lock_a2_v5.md, test-set section (locked). No parameter proposal.
Run: python s027_tables.py <raw_stamp> <check_stamp>"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results" / "survey"
DEV_RAW = "s025b_raw_20261124T025509Z.json"
LANGS = ("vi", "en", "ru")
DIRECTION = {"vi": "vi->en", "en": "en->vi", "ru": "ru->en"}
T = {"G1": 0.58, "G2": 0.45, "G4": (2600, 6500), "G5": (1200, 4500)}   # test-set thresholds (G4, G5 as on dev)


def ok(b):
    return "đạt" if b else "trượt"


def pytest_line(i):
    p = OUT / f"s027_pytest_{i}.log"
    if not p.exists():
        return f"s027_pytest_{i}.log: không có"
    last = [x for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-1]
    return f"`s027_pytest_{i}.log`: {last.strip('= ')}"


def main(stamp, cstamp):
    raw = json.loads((OUT / f"s027_raw_{stamp}.json").read_text(encoding="utf-8"))
    chk = json.loads((OUT / f"s027_check_{cstamp}.json").read_text(encoding="utf-8"))
    dev = json.loads((OUT / DEV_RAW).read_text(encoding="utf-8"))
    S, P, DS, DP = raw["sets"], raw["pooled"], dev["sets"], dev["pooled"]
    f1 = lambda s, lg, fl: s[f"{lg}|{fl}"]["score"]["tally"]["1"]["f1"]
    L = []
    w = L.append
    a = P["vi+en+ru|on"]
    g4, g5 = a["lat"]["lt450"], a["lat"]["ge450"]
    ch = {lg: S[f"{lg}|on"]["chrf"]["mean"] - S[f"{lg}|off"]["chrf"]["mean"] for lg in LANGS}
    pon, poff = P["chrf_mean_all_clips|on"]["mean"], P["chrf_mean_all_clips|off"]["mean"]
    r = {"G1": a["f1"]["f1"] >= T["G1"], "G2": f1(S, "vi", "on") >= T["G2"],
         "G4": g4["p50"] <= T["G4"][0] and g4["p95"] <= T["G4"][1], "G5": g5["p50"] <= T["G5"][0] and g5["p95"] <= T["G5"][1],
         "G7": pon - poff >= 0 and all(v >= -1 for v in ch.values())}
    en_v2 = next(x for x in chk["runs"] if x["run"] == "en_on")["pause_within_200ms_stream"]
    w("# S-027: chấm cổng A2 trên bộ test (một lần), từ sáu lượt B-020\n")
    w("24/11/2026 · scripts · hợp đồng 2.7.0 · bộ test vi, en, ru (longform-v3), mỗi bộ 40 clip, cờ tắt và bật, mỗi lượt một lần. Ngưỡng nguyên văn từ `.plans/v5/lock_a2_v5.md` (mục bộ test), không đổi. "
      "Mã chấm là mã S-025/S-025b (`s025_data.py`, `s025_run.py`, `s024_metrics.py`, `punct_core.py`) không sửa; mã mới: cờ mở bộ test trong `data_prep.py` (`LT_S025_ALLOW_TEST=1`), `s027_run.py`, `s027_tables.py`, `tests/test_s027.py`. "
      f"Số thô: `s027_raw_{stamp}.json`; kiểm sạch: `s027_check_{cstamp}.json`. **Chỉ có số tổng hợp; không có chữ nào của bộ test trong báo cáo hay tệp thô.** Chấm **đúng một lần** (không chạy lại).\n")
    w("## 0. Kiểm sạch sáu lượt B-020 (trước khi chấm)\n")
    w("| lượt | ended_reason | error_code | chunks_dropped | clip | source_ended (nhật ký) | forced_cut | V2: `reason=pause` ≤ 200 ms `stream_ms` sau forced_cut |")
    w("|---|---|---|---|---|---|---|---|")
    for x in chk["runs"]:
        w(f"| {x['run']} | {x['ended_reason']} | {x['error_code']} | {x['chunks_dropped']} | {x['n_clips']} | {x['source_ended_event']} | {x['forced_cut_n']} | {x['pause_within_200ms_stream']} |")
    w(f"\nCả sáu lượt sạch: **{chk['all_clean']}**; lượt en cờ bật có ít nhất một lần chốt theo V2: **{chk['en_on_has_v2_commit']}** (en bật: {en_v2}). Cách đếm V2 là `s025b_extra.v2_count` (như B-019b).\n")
    w("## 1. Bảng cổng của bộ test (kết luận)\n")
    w("| # | Ngưỡng bộ test (khóa) | Số đo (bật; tắt) | Kết luận |")
    w("|---|---|---|---|")
    w(f"| G1 | F1 chữ gộp vi+en+ru ≥ 0,58 | {a['f1']['f1']:.4f} (P {a['f1']['p']:.2f} / R {a['f1']['r']:.2f}); tắt {P['vi+en+ru|off']['f1']['f1']:.4f} | **{ok(r['G1'])}** |")
    w(f"| G2 | F1 chữ vi ≥ 0,45 | {f1(S,'vi','on'):.4f}; tắt {f1(S,'vi','off'):.4f} | **{ok(r['G2'])}** |")
    w(f"| G4 | lặng < 450 ms: p50 ≤ 2,6 s; p95 ≤ 6,5 s (như dev, gộp vi+en+ru) | {g4['p50']/1000:.2f} / {g4['p95']/1000:.2f} s (n={g4['n']}) | **{ok(r['G4'])}** |")
    w(f"| G5 | lặng ≥ 450 ms: p50 ≤ 1,2 s; p95 ≤ 4,5 s (như dev, gộp vi+en+ru) | {g5['p50']/1000:.2f} / {g5['p95']/1000:.2f} s (n={g5['n']}) | **{ok(r['G5'])}** |")
    w(f"| G7 | chrF++ clip vs FLORES: gộp không giảm; mỗi chiều giảm ≤ 1 | gộp 120 clip {pon:.2f} so {poff:.2f} ({pon-poff:+.2f}); " + "; ".join(f"{DIRECTION[lg]} {S[f'{lg}|on']['chrf']['mean']:.2f} so {S[f'{lg}|off']['chrf']['mean']:.2f} ({ch[lg]:+.2f})" for lg in LANGS) + f" | **{ok(r['G7'])}** |\n")
    w("Số từng bộ cho G4/G5 (để đối chiếu, như báo cáo dev; không dùng để kết luận), cờ bật:\n")
    w("| bộ | lặng<450 p50/p95 s (n) | lặng≥450 p50/p95 s (n) |")
    w("|---|---|---|")
    for lg in LANGS:
        lt, ge = S[f"{lg}|on"]["lat"]["lt450"], S[f"{lg}|on"]["lat"]["ge450"]
        w(f"| {lg} | {lt['p50']/1000:.2f} / {lt['p95']/1000:.2f} ({lt['n']}) | {ge['p50']/1000:.2f} / {ge['p95']/1000:.2f} ({ge['n']}) |")
    n_pass = sum(r.values())
    w(f"\nTheo `lock_a2_v5.md`, bộ test đạt khi cả G1, G2, G4, G5 và G7 đạt: **{n_pass}/5 đạt** (" + ", ".join(f"{k} {ok(v)}" for k, v in r.items()) + "). Báo cáo này không đề xuất đổi tham số và không đổi ngưỡng; kết luận bật mặc định hay giữ tắt là của Orchestrator và chủ dự án.\n")
    w("## 2. Chỉ số tham khảo (G3, G8, G9; không kết luận)\n")
    w("| # | Số đo trên bộ test |")
    w("|---|---|")
    w("| G3 | F1 bật so (tắt + 0,10): " + "; ".join(f"{lg} {f1(S,lg,'on'):.4f} so {f1(S,lg,'off')+0.10:.4f}" for lg in LANGS) + "; en-l2vi: không có bộ test |")
    w("| G8 | `flicker_ratio` bật so tắt (định nghĩa bench nguyên văn): " + "; ".join(f"{lg} {S[f'{lg}|on']['flicker']['flicker_ratio']:.3f} so {S[f'{lg}|off']['flicker']['flicker_ratio']:.3f}" for lg in LANGS) + f"; gộp 3 bộ {P['flicker|on']['ratio']:.3f} so {P['flicker|off']['ratio']:.3f} ({P['flicker|on']['ratio']-P['flicker|off']['ratio']:+.3f}) |")
    pa = P["punct_applied_on"]
    w(f"| G9 | `punct_applied` p95 {pa['p95']:.0f} ms (p50 {pa['p50']:.0f}, max {pa['max']:.0f}, n={pa['n']}); từng bộ " + ", ".join(f"{lg} {S[f'{lg}|on']['punct_applied']['p95']:.0f}" for lg in LANGS) + " ms; tải nền ghi ở B-020, không phải đo máy yên |")
    w("| G6, G10, G11 | **chưa kiểm** (xem mục 5) |\n")
    w("## 3. Chỉ số theo từng bộ (cờ tắt, cờ bật)\n")
    w("| bộ | cờ | số câu chốt | F1 (P/R) | lặng<450 p50/p95 ms (n) | lặng≥450 p50/p95 ms (n) | câu gốc bị cắt vụn | chrF++ clip | khớp FLORES (câu) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for lg in LANGS:
        for fl in ("off", "on"):
            x = S[f"{lg}|{fl}"]
            t = x["score"]["tally"]["1"]
            lt, ge = x["lat"]["lt450"], x["lat"]["ge450"]
            w(f"| {lg} | {'bật' if fl == 'on' else 'tắt'} | {x['n_sentences']} | {t['f1']:.4f} ({t['p']:.2f}/{t['r']:.2f}) | {lt['p50']:.0f}/{lt['p95']:.0f} ({lt['n']}) | {ge['p50']:.0f}/{ge['p95']:.0f} ({ge['n']}) | {x['score']['ref_sentences_split']}/{x['score']['n_ref_sentences']} | {x['chrf']['mean']:.2f} | {x['chrf']['utterances_matched']}/{x['chrf']['utterances']} |")
    w("\n## 4. Đặt cạnh số dev (S-025b), cờ bật; không giải thích bằng cách chỉnh gì\n")
    w("| chỉ số | dev (S-025b) | test (S-027) | chênh test − dev |")
    w("|---|---|---|---|")
    da = DP["vi+en+ru|on"]

    def row(n, d, t, f="{:+.4f}", fmt="{:.4f}"):
        w(f"| {n} | {fmt.format(d)} | {fmt.format(t)} | {f.format(t - d)} |")

    row("F1 gộp vi+en+ru (bật)", da["f1"]["f1"], a["f1"]["f1"])
    row("F1 gộp vi+en+ru (tắt)", DP["vi+en+ru|off"]["f1"]["f1"], P["vi+en+ru|off"]["f1"]["f1"])
    for lg in LANGS:
        row(f"F1 {lg} (bật)", f1(DS, lg, "on"), f1(S, lg, "on"))
    for lg in LANGS:
        row(f"F1 {lg} (tắt)", f1(DS, lg, "off"), f1(S, lg, "off"))
    for k, nm in (("lt450", "G4"), ("ge450", "G5")):
        for q in ("p50", "p95"):
            row(f"{nm} {q} gộp (s)", da["lat"][k][q] / 1000, a["lat"][k][q] / 1000, "{:+.2f}", "{:.2f}")

    def mean3(fl):
        n = sum(DS[f"{lg}|{fl}"]["chrf"]["n_clips"] for lg in LANGS)
        return sum(DS[f"{lg}|{fl}"]["chrf"]["mean"] * DS[f"{lg}|{fl}"]["chrf"]["n_clips"] for lg in LANGS) / n

    row("chrF++ trung bình clip, 3 bộ (bật)", mean3("on"), pon, "{:+.2f}", "{:.2f}")
    row("chrF++ trung bình clip, 3 bộ (tắt)", mean3("off"), poff, "{:+.2f}", "{:.2f}")
    row("chrF++ bật trừ tắt, 3 bộ", mean3("on") - mean3("off"), pon - poff, "{:+.2f}", "{:+.2f}")
    for lg in LANGS:
        row(f"chrF++ bật trừ tắt {DIRECTION[lg]}", DS[f"{lg}|on"]["chrf"]["mean"] - DS[f"{lg}|off"]["chrf"]["mean"], ch[lg], "{:+.2f}", "{:+.2f}")
    w("\nSố dev lấy từ `s025b_raw_20261124T025509Z.json` (B-019b cờ bật, B-015v3 cờ tắt); bộ dev có thêm en-l2vi, không có ở bộ test và không vào các số gộp ở trên. Test dùng cờ tắt/bật từ B-020 (cùng cấu hình, bộ test thay bộ dev).\n")
    w("## 5. Chưa kiểm\n")
    for line in [
        "G6 (tỉ lệ cắt vụn của bench): `bench longform-score` từ chối bộ test (B-020), nên không có số `fragmented_ratio`; không tính lại ở đây. Cột 'câu gốc bị cắt vụn' ở mục 3 là số mức chữ của S-024, không phải G6.",
        "G10 (RAM ba làn) và G11 (test engine/ui/bench): không thuộc phiên này.",
        "G9 trên máy yên: B-020 có tải nền trung bình tới 18,7 % (lượt vi tắt phải đợi), không ghim lõi; nợ D-7.",
        "Mỗi bộ một lượt, chưa có độ biến thiên giữa lượt; không có en-l2vi (không có bộ test).",
        "Cách gộp G4/G5 là gộp vi+en+ru như audit S-025 (cùng cách dev); số từng bộ ghi ở mục 1, không dùng để kết luận.",
        "Độ trễ chỉ tính trên ranh giới khớp ranh giới gốc ±1 từ; G7 gán câu vào clip theo thời điểm kết thúc.",
    ]:
        w("- " + line)
    w("\n## Checkpoint\n")
    w("- Cờ: `data_prep.assert_dev_only` mở bộ test chỉ khi `LT_S025_ALLOW_TEST=1` và id khớp mẫu bộ test v3; không có cờ thì chặn như cũ. Test bảo vệ cũ giữ nguyên và xanh khi không đặt cờ; `tests/test_s027.py` dùng id và dữ liệu giả.")
    w("- Test `scripts/punct_survey/tests` ×3 chạy **sau** lần sửa mã cuối và **trước** lượt chấm thật, không đặt cờ: " + "; ".join(pytest_line(i) for i in (1, 2, 3)) + ".")
    w(f"- Lượt chấm thật: một lần, `s027_run.py score` với cờ → `s027_raw_{stamp}.json`; không chạy lại. Kiểm sạch (0b) chạy trước đó, chỉ đọc nhật ký và siêu dữ liệu lượt chạy.")
    w("- Ghi trong: `scripts/punct_survey/{data_prep,s027_run,s027_tables}.py`, `scripts/punct_survey/tests/test_s027.py`, `results/survey/s027_*`. Không sửa `engine/`, `bench/`, hợp đồng; không `git add/commit/push`, không `git worktree`, không `pip install`; không ghi đè tệp nào.")
    (OUT / "s027_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote s027_report.md")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
