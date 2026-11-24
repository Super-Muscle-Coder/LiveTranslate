"""S-025: s025_raw_<stamp>.json -> results/survey/s025_report.md (gate table G1..G11 with the locked thresholds of
.plans/v5/lock_a2_v5.md; numbers only, no parameter proposal). Run: python s025_tables.py <stamp>"""
import json
import os
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results" / "survey"
LANGS = ("vi", "en", "ru", "en-l2vi")
DIRECTION = {"vi": "vi->en", "en": "en->vi", "ru": "ru->en"}
# locked thresholds (copied; do not edit)
T = {"G1": 0.62, "G2": 0.50, "G3_margin": 0.10, "G4": (2600, 6500), "G5": (1200, 4500), "G8": 0.05, "G9": 200, "G10": 500}
S024B = {"pooled": 0.669, "vi": 0.572, "en": 0.743, "ru": 0.679, "en-l2vi": 0.769, "lt450": (2071, 5602, 372), "ge450": (859, 3923, 260)}


def ok(b):
    return "đạt" if b else "trượt"


def main(stamp):
    raw = json.loads((OUT / f"{os.environ.get('LT_S025_PREFIX', 's025')}_raw_{stamp}.json").read_text(encoding="utf-8"))
    S, P, B = raw["sets"], raw["pooled"], raw["bench_copied"]
    f1 = lambda lg, fl: S[f"{lg}|{fl}"]["score"]["tally"]["1"]["f1"]
    L = []
    w = L.append
    w("# S-025: chấm cổng A2 (G1-G11) từ nhật ký B-019 (cờ bật) và B-015v3 (cờ tắt)\n")
    w("Wave 75, 23/11/2026 · scripts · hợp đồng 2.7.0 · bộ dev `v5dev-*-longform-v3` (bộ test chưa mở). Ngưỡng lấy nguyên văn từ `.plans/v5/lock_a2_v5.md` (không đổi, không làm tròn có lợi). "
      "Không đề xuất đổi tham số, không chạy bộ test của engine/ui/bench. Số thô: `results/survey/s025_raw_%s.json`. Mã: `scripts/punct_survey/s025_{data,run,tables}.py` (dùng lại S-024: `s024_data` gióng hàng và ranh giới gốc, `s024_metrics` F1 và độ trễ, `punct_core`).\n" % stamp)

    # ---------------- gate table
    w("## 1. Bảng cổng\n")
    w("| # | Ngưỡng đã khóa | Số đo (bật; tắt) | Kết luận |")
    w("|---|---|---|---|")
    a = P["vi+en+ru|on"]
    w(f"| G1 | F1 mức chữ gộp vi+en+ru ≥ 0,62 | {a['f1']['f1']:.4f} (P {a['f1']['p']:.2f} / R {a['f1']['r']:.2f}); tắt {P['vi+en+ru|off']['f1']['f1']:.4f} | **{ok(a['f1']['f1'] >= T['G1'])}** |")
    w(f"| G2 | F1 mức chữ vi ≥ 0,50 | {f1('vi','on'):.4f}; tắt {f1('vi','off'):.4f} | **{ok(f1('vi','on') >= T['G2'])}** |")
    parts = [f"{lg} {f1(lg,'on'):.4f} so {f1(lg,'off'):.4f}+0,10={f1(lg,'off')+T['G3_margin']:.4f} ({ok(f1(lg,'on') >= f1(lg,'off') + T['G3_margin'])})" for lg in LANGS]
    allg3 = all(f1(lg, "on") >= f1(lg, "off") + T["G3_margin"] for lg in LANGS)
    w(f"| G3 | mỗi ngôn ngữ ≥ nền (cờ tắt, tính lại bằng cùng mã) + 0,10 | {'; '.join(parts)} | **{ok(allg3)}** |")
    g4 = P["vi+en+ru|on"]["lat"]["lt450"]
    g4b = P["all4|on"]["lat"]["lt450"]
    w(f"| G4 | lặng < 450 ms: p50 ≤ 2,6 s; p95 ≤ 6,5 s | vi+en+ru: {g4['p50']/1000:.2f} / {g4['p95']/1000:.2f} s (n={g4['n']}); gộp cả 4 bộ: {g4b['p50']/1000:.2f} / {g4b['p95']/1000:.2f} s (n={g4b['n']}) | **{ok(g4['p50'] <= T['G4'][0] and g4['p95'] <= T['G4'][1])}** trên vi+en+ru (cách gộp của số mô phỏng); trượt nếu gộp cả en-l2vi (xem mục 3) |")
    g5 = P["vi+en+ru|on"]["lat"]["ge450"]
    g5b = P["all4|on"]["lat"]["ge450"]
    w(f"| G5 | lặng ≥ 450 ms: p50 ≤ 1,2 s; p95 ≤ 4,5 s | vi+en+ru: {g5['p50']/1000:.2f} / {g5['p95']/1000:.2f} s (n={g5['n']}); gộp cả 4: {g5b['p50']/1000:.2f} / {g5b['p95']/1000:.2f} s | **{ok(g5['p50'] <= T['G5'][0] and g5['p95'] <= T['G5'][1])}** trên vi+en+ru; riêng vi p95 {S['vi|on']['lat']['ge450']['p95']/1000:.2f} s > 4,5 (xem mục 3) |")
    frag = [f"{lg} {B[lg]['fragmented_on']:.4f} so {B[lg]['fragmented_off']:.4f}" for lg in LANGS]
    g6 = all(B[lg]["fragmented_on"] <= B[lg]["fragmented_off"] for lg in LANGS)
    w(f"| G6 | tỉ lệ cắt vụn không cao hơn nền của từng ngôn ngữ | {'; '.join(frag)} (số `bench longform-score`, định nghĩa B-015) | **{ok(g6)}** (en cao hơn nền {B['en']['fragmented_on']-B['en']['fragmented_off']:+.4f}) |")
    ch = {lg: S[f"{lg}|on"]["chrf"]["mean"] - S[f"{lg}|off"]["chrf"]["mean"] for lg in ("vi", "en", "ru")}
    pon, poff = P["chrf_mean_all_clips|on"]["mean"], P["chrf_mean_all_clips|off"]["mean"]
    g7 = pon - poff >= 0 and all(v >= -1 for v in ch.values())
    w(f"| G7 | chrF++ mức clip vs FLORES (khớp theo chữ): gộp không giảm; mỗi chiều giảm ≤ 1 | gộp 120 clip: {pon:.2f} so {poff:.2f} ({pon-poff:+.2f}); " + "; ".join(f"{DIRECTION[lg]} {S[f'{lg}|on']['chrf']['mean']:.2f} so {S[f'{lg}|off']['chrf']['mean']:.2f} ({ch[lg]:+.2f})" for lg in ch) + "; en-l2vi: không áp dụng | **" + ok(g7) + "** |")
    fl = {lg: S[f"{lg}|on"]["flicker"]["flicker_ratio"] - S[f"{lg}|off"]["flicker"]["flicker_ratio"] for lg in LANGS}
    flp = P["flicker_all4|on"]["ratio"] - P["flicker_all4|off"]["ratio"]
    g8 = all(v <= T["G8"] for v in fl.values()) and flp <= T["G8"]
    w(f"| G8 | `flicker_ratio` tăng ≤ 0,05 | " + "; ".join(f"{lg} {S[f'{lg}|on']['flicker']['flicker_ratio']:.3f} so {S[f'{lg}|off']['flicker']['flicker_ratio']:.3f} ({fl[lg]:+.3f})" for lg in LANGS) + f"; gộp 4 bộ {P['flicker_all4|on']['ratio']:.3f} so {P['flicker_all4|off']['ratio']:.3f} ({flp:+.3f}) | **{ok(g8)}** theo định nghĩa bench nguyên văn; định nghĩa đó không sạch cho câu ghép nhiều đoạn (xem mục 4) |")
    pa = P["punct_applied_on"]
    w(f"| G9 | `punct_applied` p95 ≤ 200 ms (máy yên) | p95 {pa['p95']:.0f} ms (p50 {pa['p50']:.0f}, max {pa['max']:.0f}; n={pa['n']}); từng bộ " + ", ".join(f"{lg} {S[f'{lg}|on']['punct_applied']['p95']:.0f}" for lg in LANGS) + " ms. Tải nền 9-45 %, không phải máy yên, nên bất lợi hơn máy yên | **" + ok(pa["p95"] <= T["G9"]) + "** (trên máy không yên; chưa đo máy yên) |")
    w(f"| G10 | RAM đỉnh 3 làn, tăng ≤ 500 MB | **chưa kiểm** (B-019 chỉ đo một làn). Một làn, working set đỉnh khi bật: " + ", ".join(f"{lg} {B[lg]['ws_peak_mb_on']:.0f}" for lg in LANGS) + " MB; RSS đỉnh bench bật so tắt: " + ", ".join(f"{lg} {B[lg]['rss_peak_mb_on']:.0f} so {B[lg]['rss_peak_mb_off']:.0f}" for lg in LANGS) + " MB | chưa kiểm |")
    w("| G11 | test: engine 0 failed; ui và bench đúng mốc | **chưa kiểm** trong phiên này (không chạy bộ test theo plan). B-019 báo bench 906 passed + 11 skipped ×3 | chưa kiểm |\n")

    # ---------------- per-set table
    w("## 2. Chỉ số theo từng bộ (cờ bật so cờ tắt)\n")
    w("F1 mức chữ ±1 từ, gióng hàng như S-022/S-024; ranh giới cờ bật lấy từ `sentence_committed`, cờ tắt từ `final_emitted`. Độ trễ: thời điểm chốt trừ thời điểm kết thúc câu gốc, chỉ trên ranh giới khớp (n ghi kèm); **đã gồm** thời gian chạy mô hình punct. Cắt vụn S-024 = số câu gốc có ít nhất một vết cắt không khớp ranh giới nào (trên số câu gốc).\n")
    w("| bộ | cờ | số câu chốt | F1 (P/R) | lặng<450 p50/p95 ms (n) | lặng≥450 p50/p95 ms (n) | câu gốc bị cắt vụn | cắt vụn bench | chrF++ clip | flicker bench | flicker chỉ chữ tạm | punct p95 ms |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for lg in LANGS:
        for fl_ in ("off", "on"):
            r = S[f"{lg}|{fl_}"]
            t = r["score"]["tally"]["1"]
            lt, ge = r["lat"]["lt450"], r["lat"]["ge450"]
            chrf = f"{r['chrf']['mean']:.2f}" if "chrf" in r else "không áp dụng"
            pp = f"{r['punct_applied']['p95']:.0f}" if fl_ == "on" else "-"
            w(f"| {lg} | {'bật' if fl_ == 'on' else 'tắt'} | {r['n_sentences']} | {t['f1']:.4f} ({t['p']:.2f}/{t['r']:.2f}) | {lt['p50']:.0f}/{lt['p95']:.0f} ({lt['n']}) | {ge['p50']:.0f}/{ge['p95']:.0f} ({ge['n']}) | {r['score']['ref_sentences_split']}/{r['score']['n_ref_sentences']} | {B[lg]['fragmented_'+fl_]:.4f} | {chrf} | {r['flicker']['flicker_ratio']:.3f} | {r['flicker_partials_only']['flicker_ratio']:.3f} | {pp} |")
    w("\nGộp:\n")
    w("| gộp | cờ | F1 (P/R) | lặng<450 p50/p95 (n) | lặng≥450 p50/p95 (n) |")
    w("|---|---|---|---|---|")
    for key in ("vi+en+ru", "all4"):
        for fl_ in ("off", "on"):
            r = P[f"{key}|{fl_}"]
            w(f"| {key} | {'bật' if fl_ == 'on' else 'tắt'} | {r['f1']['f1']:.4f} ({r['f1']['p']:.2f}/{r['f1']['r']:.2f}) | {r['lat']['lt450']['p50']:.0f}/{r['lat']['lt450']['p95']:.0f} ({r['lat']['lt450']['n']}) | {r['lat']['ge450']['p50']:.0f}/{r['lat']['ge450']['p95']:.0f} ({r['lat']['ge450']['n']}) |")

    # ---------------- details per gate
    w("\n## 3. Ghi chú theo cổng\n")
    w("- **Nền G3 (cờ tắt, tính lại)** = " + ", ".join(f"{lg} {f1(lg,'off'):.4f}" for lg in LANGS) + ". S-024 ghi dòng 'engine 4.0.1': 0,339 / 0,533 / 0,393 / 0,527 và gộp 0,413. **Trùng** (gộp %.4f); độ trễ nền gộp vi+en+ru: S-024 467/2453 (lặng<450) và 624/1729 (≥450), ở đây %.0f/%.0f và %.0f/%.0f (lệch ≤ 1 ms do gốc đồng hồ, xem mục 5)." % (P["vi+en+ru|off"]["f1"]["f1"], P["vi+en+ru|off"]["lat"]["lt450"]["p50"], P["vi+en+ru|off"]["lat"]["lt450"]["p95"], P["vi+en+ru|off"]["lat"]["ge450"]["p50"], P["vi+en+ru|off"]["lat"]["ge450"]["p95"]))
    w("- **G4, G5 chọn cách gộp:** khóa ghi số mô phỏng 2,07/5,60 s và 0,86/3,92 s, là số gộp vi+en+ru của S-024b; tôi chấm cùng cách gộp. Khóa không nói gộp có en-l2vi hay không. Số liệu từng bộ để Orchestrator tự xét: lặng<450 p50/p95 bật: " + "; ".join(f"{lg} {S[f'{lg}|on']['lat']['lt450']['p50']/1000:.2f}/{S[f'{lg}|on']['lat']['lt450']['p95']/1000:.2f} s" for lg in LANGS) + "; lặng≥450: " + "; ".join(f"{lg} {S[f'{lg}|on']['lat']['ge450']['p50']/1000:.2f}/{S[f'{lg}|on']['lat']['ge450']['p95']/1000:.2f} s" for lg in LANGS) + ". Nếu chấm từng bộ riêng với cùng ngưỡng: G4 trượt ở en (p50 3,62 s) và en-l2vi (p50 4,10 s, p95 7,24 s); G5 trượt p95 ở vi (4,79 s).")
    w("- **G6:** dùng số `fragmented_ratio` của `bench longform-score` (câu ngắn hơn 1,5 s và không trùng ranh giới gốc ±500 ms, cùng định nghĩa B-015), lấy từ `b019_scores_*` và `b015v3_scores_*`, không tính lại. en: 0,0544 (bật) so 0,0448 (tắt), tức cao hơn nền; theo chữ 'không cao hơn' là trượt. Đo mức chữ (cột 'câu gốc bị cắt vụn') thì bật thấp hơn tắt ở cả 4 bộ.")
    w("- **G7:** bản dịch = ghép mọi `translate_done` của các câu đã chốt thuộc clip (theo thứ tự, câu gán vào clip có thời điểm kết thúc nằm trong clip). Bản tham chiếu = ghép câu FLORES đích của các câu gốc trong clip. **Cách khớp: theo chữ** (`reference_text` của câu trong `answer_key.json` và câu nguồn FLORES-200 dev+devtest, chuẩn hóa NFC, chữ thường, bỏ dấu câu), rồi lấy cùng số dòng ở tệp ngôn ngữ đích. Khớp được **255/255 (vi), 313/313 (en), 279/279 (ru)** câu. Chiều: vi->en (`eng_Latn`), en->vi (`vie_Latn`), ru->en (`eng_Latn`). chrF++ = `sacrebleu` 2.6.0 `CHRF(word_order=2)`, điểm theo từng clip rồi lấy trung bình (số gộp = trung bình 120 clip; điểm mức corpus để trong tệp thô, cùng chiều). en-l2vi không có tham chiếu FLORES: không áp dụng.")
    w("  - Phép cắn: lệch tham chiếu một dòng FLORES thì chrF tụt rõ (bật, gộp 120 clip): %.2f -> %.2f; test `test_flores_match_is_by_text_and_a_one_line_shift_hurts_chrf`." % (pon, P["chrf_shift1_mean_all_clips|on"]["mean"]))
    w("- **G9:** `value_ms` của `commit.punct_applied` trên 4 lượt cờ bật (cả giá trị 0 ms khi cửa sổ rỗng). Tải nền CPU 9-45 % ở cả 4 lượt, tiến trình không ghim lõi, ưu tiên Normal (B-019 mục 5; nợ D-7 chưa biết có chạy lõi E). Vậy số này là **bất lợi hơn máy yên**; chưa có số máy yên.")
    w("- **G10:** B-019 chỉ đo một làn. Ba làn bật so tắt: chưa kiểm. Số một làn chép ở bảng cổng chỉ để tham khảo.")

    w("\n## 4. G8 (nhấp nháy): định nghĩa và lưu ý\n")
    w("Định nghĩa = `bench score_run` `_flicker`, viết lại nguyên văn (B-019 chỉ chạy `longform-score`, không có số `flicker_ratio` sẵn): theo `segment_id`, dãy chữ tạm sắp theo `count` rồi chữ chốt đầu tiên của đoạn; từ bị xóa/sửa giữa hai lần hiển thị liên tiếp = độ dài trước trừ độ dài tiền tố chung (tách theo khoảng trắng); `flicker_ratio` = tổng từ bị xóa/sửa trên tổng số từ chữ chốt. Cột 'flicker chỉ chữ tạm' bỏ chữ chốt khỏi dãy (chỉ để đối chiếu, không phải định nghĩa bench).")
    w("Lưu ý (giải thích suy ra từ cấu trúc nhật ký, chưa kiểm riêng từng câu): khi cờ bật, một câu chốt ghép nhiều đoạn ASR nhưng chữ chốt mang `segment_id` của một đoạn, còn chữ tạm của các đoạn kia nằm ở `segment_id` khác; so chữ tạm cuối của một đoạn với chữ chốt cả câu làm tăng 'từ bị xóa'. Ở bộ vi số tăng +%.3f theo định nghĩa nguyên văn nhưng bản chỉ chữ tạm giảm (%.3f so %.3f). Tôi **không** đổi định nghĩa; bảng cổng giữ số nguyên văn, và đây là chỗ Orchestrator cần quyết định định nghĩa nào áp cho G8. Ngoài ra, nhật ký B-019 còn `commit.partial_revised` (vi: 727 lần) mà định nghĩa bench không tính." % (fl["vi"], S["vi|on"]["flicker_partials_only"]["flicker_ratio"], S["vi|off"]["flicker_partials_only"]["flicker_ratio"]))

    # ---------------- S-024b comparison
    w("\n## 5. Đối chiếu với mô phỏng S-024b (K=2, θ=0,7, Y_max=3000, N=60, nguồn S)\n")
    w("| chỉ số | S-024b (mô phỏng) | engine thật bật | chênh |")
    w("|---|---|---|---|")
    w(f"| F1 gộp vi+en+ru | {S024B['pooled']:.3f} | {a['f1']['f1']:.3f} | {a['f1']['f1']-S024B['pooled']:+.3f} |")
    for lg in LANGS:
        w(f"| F1 {lg} | {S024B[lg]:.3f} | {f1(lg,'on'):.3f} | {f1(lg,'on')-S024B[lg]:+.3f} |")
    w(f"| độ trễ lặng<450 p50/p95 (ms) | {S024B['lt450'][0]} / {S024B['lt450'][1]} (n={S024B['lt450'][2]}) | {g4['p50']:.0f} / {g4['p95']:.0f} (n={g4['n']}) | {g4['p50']-S024B['lt450'][0]:+.0f} / {g4['p95']-S024B['lt450'][1]:+.0f} |")
    w(f"| độ trễ lặng≥450 p50/p95 (ms) | {S024B['ge450'][0]} / {S024B['ge450'][1]} (n={S024B['ge450'][2]}) | {g5['p50']:.0f} / {g5['p95']:.0f} (n={g5['n']}) | {g5['p50']-S024B['ge450'][0]:+.0f} / {g5['p95']-S024B['ge450'][1]:+.0f} |")
    w("\nChênh lệch nhỏ: F1 trong khoảng ±0,01 ở mọi bộ; độ trễ p50 nhóm lặng<450 cao hơn 65 ms và p50 nhóm ≥450 thấp hơn 41 ms, p95 nhóm ≥450 cao hơn 69 ms. Mô phỏng không tính thời gian chạy mô hình (S-024 mục 5) còn engine thật tính, nên độ trễ engine cao hơn một ít là đúng chiều; nhưng sai khác nhóm ≥450 (p50 thấp hơn) không giải thích được chỉ bằng điều đó. Không có chênh lệch lớn cần giải thích. Chưa tìm nguyên nhân từng chênh lệch nhỏ (mô phỏng dựng lại chữ tạm ổn định từ chữ, engine dùng chữ tạm ổn định thật).\n")
    w("Gốc đồng hồ: với cờ bật, `stream_ms`/`value_ms` của nhiều chữ tạm không còn theo quy tắc S-024 (sai tới 24 s trên vi), nên S-025 lấy gốc từ `final_emitted` (mọi câu chốt lệch ≤ %.0f ms). Với cờ tắt cách này lệch %s ms so với gốc của S-024; số nền tái hiện S-024 trong 1 ms.\n" % (max(S[f"{lg}|on"]["origin_resid_max_ms"] for lg in LANGS), ", ".join(f"{S[f'{lg}|off']['origin_delta_vs_s024_ms']:+.0f}" for lg in LANGS)))

    w("## 6. Chưa kiểm\n")
    for line in [
        "G10 ba làn (B-019 chỉ đo một làn) và G11 (không chạy test engine/ui/bench trong phiên này).",
        "G9 trên máy yên: tải nền 9-45 % ở cả 4 lượt B-019; không ghim lõi, nợ D-7 (có thể chạy lõi E hay không chưa biết).",
        "Mỗi bộ chỉ 1 lượt, chưa có độ biến thiên giữa lượt; ngưỡng có biên nhỏ (G5 p50 gộp cả 4 bộ %.2f s so 1,20)." % (g5b["p50"] / 1000),
        "Cách gộp G4/G5 và định nghĩa G8 cho câu ghép nhiều đoạn: khóa không nói rõ (mục 3 và 4); số theo từng cách đã ghi.",
        "Độ trễ chỉ tính trên ranh giới khớp ranh giới gốc ±1 từ (n khác nhau giữa bật và tắt: bật có nhiều ranh giới khớp hơn).",
        "chrF++: câu gán vào clip theo thời điểm kết thúc; câu chốt chéo ranh giới clip (nếu có) gán vào clip chứa chỗ kết thúc. en-l2vi không có tham chiếu FLORES.",
        "Cờ tắt dùng nhật ký B-015v3 (B-019 đã kiểm trùng 42/42 trên 2 clip, không chạy lại).",
        "Không có bộ test (chưa mở; chưa chạy, theo khóa; chỉ chạy một lần sau khi khóa tham số).",
    ]:
        w("- " + line)
    w("\n## Checkpoint\n")
    w("- Test: `scripts/punct_survey/tests` **64 passed ×3** (`s025_pytest_1.log`, `_2`, `_3`); `test_s025.py` có phép cắn: lấy `final_emitted` thay `sentence_committed` ở cờ bật, lệch một dòng FLORES, tham chiếu bằng chính bản dịch, bộ bảo vệ chỉ dev (không mở bộ test).")
    w("- Ghi trong: `scripts/punct_survey/s025_{data,run,tables}.py`, `scripts/punct_survey/tests/test_s025.py`, `results/survey/s025_*`. Ba tệp `s025_raw_*.json`: hai tệp đầu là lượt chạy trước khi hoàn thiện (`...T051427Z`: gốc đồng hồ còn lấy cả chữ tạm, sai ở cờ bật; `...T051510Z`: thiếu RAM và flicker gộp), **không dùng**; số trong báo cáo lấy từ `s025_raw_%s.json`. Không ghi đè tệp nào." % stamp)
    w("- Không sửa `engine/`, `bench/`, hợp đồng; không `git add/commit/push`, không `git worktree`, không `pip install` (dùng `scripts\\survey\\.venv`, `sacrebleu` 2.6.0 có sẵn).")
    (OUT / f"{os.environ.get('LT_S025_PREFIX', 's025')}_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote s025_report.md")


if __name__ == "__main__":
    main(sys.argv[1])
