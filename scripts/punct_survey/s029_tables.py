"""S-029: s029_raw_<stamp>.json -> results/survey/s029_report.md. Thresholds from .plans/v5/lock_de_v5.md (locked), applied as written; no rounding in favour.
No parameter proposal. Run: python s029_tables.py <raw_stamp>"""
import json
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results" / "survey"
DEV_RAW = "s025b_raw_20261124T025509Z.json"
DEV_EXTRA = "s025b_extra_20261124T025643Z.json"


def ok(b):
    return "đạt" if b else "trượt"


def pytest_line(name):
    p = OUT / name
    if not p.exists():
        return f"`{name}`: không có"
    last = [x for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-1]
    return f"`{name}`: {last.strip('= ')}"


def main(stamp):
    raw = json.loads((OUT / f"s029_raw_{stamp}.json").read_text(encoding="utf-8"))
    R, BF = raw["runs"], raw["bench_fragmented"]
    dev = json.loads((OUT / DEV_RAW).read_text(encoding="utf-8"))
    dx = json.loads((OUT / DEV_EXTRA).read_text(encoding="utf-8"))["v2"]
    vi_off, vi_on, en_off, en_on = R["de_vi|off"], R["de_vi|on"], R["de_en|off"], R["de_en|on"]
    f = lambda r: r["f1"]["f1"]
    d1 = f(vi_on) - f(vi_off)
    c_vi = vi_on["chrf"]["mean"] - vi_off["chrf"]["mean"]
    c_en = en_on["chrf"]["mean"] - en_off["chrf"]["mean"]
    lt, ge = vi_on["lat"]["lt450"], vi_on["lat"]["ge450"]
    d4a = lt["p50"] <= 2600 and lt["p95"] <= 6500
    d4b = ge["p50"] <= 1200 and ge["p95"] <= 4500

    def d5(run, on):
        t = run["tech"]
        base = t["ended_reason"] == "source_ended" and t["error_code"] is None and t["chunks_dropped"] == 0 and t["source_ended_event"]
        return base and (bool(t["punct_pack_loaded"]) and t["punct_applied_n"] > 0 if on else True)

    d5r = {k: d5(v, k.endswith("on")) for k, v in R.items()}
    r = {"D1": d1 >= 0.10, "D2": BF["on"]["fragmented_ratio"] <= BF["off"]["fragmented_ratio"], "D3": c_vi >= -1.0 and c_en >= -1.0,
         "D4": d4a and d4b, "D5": all(d5r.values())}
    L = []
    w = L.append
    w("# S-029: chấm khóa tiếng Đức (D1-D5) từ nhật ký B-022 và B-022b\n")
    w(f"26/11/2026 · scripts · hợp đồng 2.8.0 · bộ `v5chk-de-longform-v3` (40 clip, chỉ giọng nam) · mỗi bên 1 lượt, **chấm một lần**. Ngưỡng nguyên văn từ `.plans/v5/lock_de_v5.md` (kèm phần bổ sung 26/11), không đổi, không làm tròn có lợi. "
      f"Mã chấm là mã S-025/S-025b (`s025_data.py`, `s024_metrics.py`, `s025b_extra.py`) không sửa; mã mới: tiền tố `v5chk-` trong `data_prep.py`, `s029_run.py`, `s029_tables.py`, `tests/test_s029.py`. Số thô: `s029_raw_{stamp}.json`. "
      "Không đề xuất chỉnh tham số.\n")
    w("## 1. Bảng cổng\n")
    w("| # | Ngưỡng (khóa) | Số đo | Kết luận |")
    w("|---|---|---|---|")
    w(f"| D1 | F1 ranh giới mức chữ: bật ≥ tắt + 0,10 (de→vi, B-022) | bật {f(vi_on):.4f} (P {vi_on['f1']['p']:.2f} / R {vi_on['f1']['r']:.2f}); tắt {f(vi_off):.4f} (P {vi_off['f1']['p']:.2f} / R {vi_off['f1']['r']:.2f}); chênh {d1:+.4f} | **{ok(r['D1'])}** |")
    w(f"| D2 | cắt vụn (định nghĩa B-015, `fragmented_ratio` của bench): bật ≤ tắt (B-022) | bật {BF['on']['fragmented_ratio']:.4f}; tắt {BF['off']['fragmented_ratio']:.4f} | **{ok(r['D2'])}** |")
    w(f"| D3 | chrF++ mức clip so FLORES: bật ≥ tắt − 1,0, mỗi chiều | de→vi (B-022): bật {vi_on['chrf']['mean']:.2f}, tắt {vi_off['chrf']['mean']:.2f} ({c_vi:+.2f}); de→en (B-022b): bật {en_on['chrf']['mean']:.2f}, tắt {en_off['chrf']['mean']:.2f} ({c_en:+.2f}) | **{ok(r['D3'])}** (vi {ok(c_vi >= -1.0)}, en {ok(c_en >= -1.0)}) |")
    w(f"| D4a | nói liền (lặng < 450 ms), bật: p50 ≤ 2,6 s, p95 ≤ 6,5 s (B-022) | {lt['p50']/1000:.3f} / {lt['p95']/1000:.3f} s (n={lt['n']}) | **{ok(d4a)}** |")
    w(f"| D4b | có lặng (≥ 450 ms), bật: p50 ≤ 1,2 s, p95 ≤ 4,5 s (B-022) | {ge['p50']/1000:.3f} / {ge['p95']/1000:.3f} s (n={ge['n']}) | **{ok(d4b)}** |")
    w("| D5 | kỹ thuật, cả 4 lượt: không crash, `source_ended`, `chunks_dropped` 0; lượt bật có `pack_loaded` gói `punct` và `punct_applied` | " + "; ".join(f"{k}: {ok(v)}" for k, v in d5r.items()) + f" | **{ok(r['D5'])}** |")
    n = sum(r.values())
    w(f"\nCổng: **{n}/5 đạt** (" + ", ".join(f"{k} {ok(v)}" for k, v in r.items()) + "); D4 đạt khi cả D4a và D4b đạt. "
      + ("Theo khóa: đạt cả 5, giữ `de` trong gói `punct`." if n == 5 else "Theo khóa: trượt ít nhất một cổng; quyết định áp dụng thuộc Orchestrator.") + "\n")
    w("Chi tiết D5:\n")
    w("| lượt | ended_reason | error_code | chunks_dropped | source_ended | pack punct | punct_applied |")
    w("|---|---|---|---|---|---|---|")
    for k, v in R.items():
        t = v["tech"]
        w(f"| {k} | {t['ended_reason']} | {t['error_code']} | {t['chunks_dropped']} | {t['source_ended_event']} | {', '.join(t['punct_pack_loaded']) or '-'} | {t['punct_applied_n']} |")
    w("\nCách đọc D5 cho lượt tắt: lượt tắt không nạp gói `punct` theo thiết kế, nên điều kiện gói và `punct_applied` chỉ áp cho hai lượt bật; các điều kiện còn lại áp cho cả bốn lượt.\n")
    w("## 2. Số tham khảo (không dùng để kết luận)\n")
    w("De (B-022 de→vi; B-022b de→en, chỉ tham khảo) cạnh số dev cờ bật của vi, en, ru (S-025b). F1 là mức chữ ±1 từ.\n")
    w("| lượt | F1 (P/R) | câu chốt | câu > 30 từ | nhấp nháy (chữ bỏ/chữ cuối) | cắt vụn bench | V2 / forced_cut | lặng<450 p50/p95 s | lặng≥450 p50/p95 s |")
    w("|---|---|---|---|---|---|---|---|---|")
    for k in ("de_vi|off", "de_vi|on", "de_en|off", "de_en|on"):
        v = R[k]
        fr = BF[k.split("|")[1]]["fragmented_ratio"] if k.startswith("de_vi") else None
        l1, l2 = v["lat"]["lt450"], v["lat"]["ge450"]
        w(f"| {k} | {f(v):.4f} ({v['f1']['p']:.2f}/{v['f1']['r']:.2f}) | {v['n_sentences']} | {v['over30_words']} | {v['flicker']['flicker_ratio']:.3f} ({v['flicker']['removed_words']}/{v['flicker']['final_words']}) | "
          f"{'%.4f' % fr if fr is not None else 'không có'} | {v['v2_commits']} / {v['forced_cut_n']} | {l1['p50']/1000:.2f}/{l1['p95']/1000:.2f} (n={l1['n']}) | {l2['p50']/1000:.2f}/{l2['p95']/1000:.2f} (n={l2['n']}) |")
    for lg in ("vi", "en", "ru"):
        v = dev["sets"][f"{lg}|on"]
        t = v["score"]["tally"]["1"]
        l1, l2 = v["lat"]["lt450"], v["lat"]["ge450"]
        w(f"| dev {lg} bật (S-025b) | {t['f1']:.4f} ({t['p']:.2f}/{t['r']:.2f}) | {v['n_sentences']} | không có | {v['flicker']['flicker_ratio']:.3f} ({v['flicker']['removed_words']}/{v['flicker']['final_words']}) | "
          f"{dev['bench_copied'][lg]['fragmented_on']:.4f} | {dx[lg]['pause_within_200ms_stream']} / {dx[lg]['forced_cut_n']} | {l1['p50']/1000:.2f}/{l1['p95']/1000:.2f} (n={l1['n']}) | {l2['p50']/1000:.2f}/{l2['p95']/1000:.2f} (n={l2['n']}) |")
    e1 = lambda lg: dev["sets"][f"{lg}|off"]["score"]["tally"]["1"]["f1"]
    w(f"\nDev cờ tắt (F1): vi {e1('vi'):.4f}, en {e1('en'):.4f}, ru {e1('ru'):.4f}. Số câu > 30 từ của dev không có trong số thô S-025b. Cắt vụn bench của de→en không có vì B-022b không chạy `bench longform-score`.\n")
    w("Số câu gốc bị cắt vụn mức chữ (S-024): " + "; ".join(f"{k} {R[k]['ref_sentences_split']}" for k in R) + ". chrF++ là trung bình theo clip (40 clip mỗi lượt); khớp FLORES 256/256 câu.\n")
    w("## 3. Chưa kiểm\n")
    for line in [
        "**Chỉ giọng nam, 1 lượt mỗi bên**: không có độ biến thiên giữa lượt, không có giọng nữ hay giọng thứ hai; bộ là 40 clip dựng từ FLEURS-de.",
        "Tải nền lượt bật B-022 là 20-28 % (B-022 §2), nên độ trễ chốt (D4) có thể bị phóng đại; chưa kiểm lại trên máy yên.",
        "D2 lấy từ `fragmented_ratio` của bench cho de→vi; de→en không có số vì không chấm bằng bench.",
        "D3 de→vi đo bản dịch vi qua en (đường bản phát hành); de→en đo ở lượt riêng của B-022b. Hai chiều không đo trong cùng một lượt.",
        "Không kiểm `PriorityClass` có chạy lõi E hay không (nợ D-7).",
        "Không mở bộ test A2.",
    ]:
        w("- " + line)
    w("\n## Mtime\n")
    here = Path(__file__).parent
    for p in sorted(OUT.glob("s029_*")) + [here / n for n in ("data_prep.py", "s029_run.py", "s029_tables.py", "tests/test_s029.py")]:
        w(f"- `{p.name}`: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.stat().st_mtime))}")
    w("\n## Checkpoint\n")
    w("- Bộ bảo vệ: `data_prep.assert_dev_only` nhận thêm mẫu `v5chk-<tên>-longform-v3` (luôn qua); `v5test-` vẫn bị chặn khi không có `LT_S025_ALLOW_TEST=1`. Test `tests/test_s029.py` dùng id giả.")
    w("- Test `scripts/punct_survey/tests` ×3 sau lần sửa mã cuối, **trước** lượt chấm thật: " + "; ".join(pytest_line(f"s029_pytest_final_{i}.log") for i in (1, 2, 3)) + ". (`s029_pytest_1.log`, `s029_pytest_2.log` là lượt thử trước khi có `s029_run.py`; giữ nguyên, không dùng làm bằng chứng.)")
    w(f"- Lượt chấm thật: một lần, `s029_run.py` → `s029_raw_{stamp}.json`; không chạy lại.")
    w("- Ghi trong: `scripts/punct_survey/{data_prep,s029_run,s029_tables}.py`, `scripts/punct_survey/tests/test_s029.py`, `results/survey/s029_*`. Không sửa `engine/`, `bench/`, gói, hợp đồng; không mở bộ test A2; không `git add/commit/push`, không `git worktree`, không ghi đè log.")
    (OUT / "s029_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote s029_report.md")


if __name__ == "__main__":
    main(sys.argv[1])
