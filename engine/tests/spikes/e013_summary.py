# ===WCA-CHECKPOINT-START===
# workflow: tests.spikes
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-02#E013
# last_updated_at: 2026-11-02T21:30:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Tóm tắt results/engine/e013_runs.jsonl thành bảng Markdown (stdout). Chỉ đọc; không chữ nhận dạng (jsonl không có). Cột p50/p95/max tính trên
#       gộp mọi lần đổi của mọi lần chạy cùng (cấu hình, nguyên mẫu, khoảng im).
#     written_at: 2026-11-02
# ===WCA-CHECKPOINT-END===
"""In bảng tóm tắt E-013 từ e013_runs.jsonl."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spike_env as se  # noqa: E402


def load() -> list[dict]:
    return [json.loads(line) for line in se.RESULTS_JSONL.read_text(encoding="utf-8").splitlines() if line.strip()]


def fmt(summary: dict) -> str:
    if not summary or summary.get("n") == 0:
        return "-"
    return f"{summary['p50']} / {summary['p95']} / {summary['max']} (n={summary['n']})"


def stat(values: list) -> dict:
    return se.summarize([v for v in values if v is not None])


def main() -> None:
    records = load()
    machine = next((r["machine"] for r in records if r.get("machine")), {})
    print("## Máy\n")
    seen = set()
    for r in records:
        m = r.get("machine")
        if not m:
            continue
        key = (r.get("config"), m["cores_used"])
        if key in seen:
            continue
        seen.add(key)
        print(f"- cấu hình `{r.get('config')}`: {m['cpu']}, {m['cores_used']}/{m['logical_cores_machine']} luồng logic{' (GIẢ LẬP)' if m['simulated'] else ''}, RAM {m['ram_mb']} MB, {m['platform']}, "
              f"Python {m['python']}, sherpa-onnx {m['sherpa_onnx']}, ctranslate2 {m['ctranslate2']}, numpy {m['numpy']}")
    idles = defaultdict(list)
    for r in records:
        if r.get("idle_pct_before") is not None:
            idles[r.get("config")].append(r["idle_pct_before"])
    for cfg, values in idles.items():
        print(f"- CPU cả máy rảnh trước mỗi lần chạy hội thoại ({cfg}): min {min(values)}%, trung vị {se.percentile(values, 50)}%, max {max(values)}% (n={len(values)})")

    print("\n## M1/M2 — cách hiện tại (dừng phiên rồi bắt đầu phiên ngược chiều; nguồn là TỆP, không phải micro thật)\n")
    for r in (x for x in records if x["kind"] == "current"):
        sw = r["switches"]
        print(f"**{r['config']}** (n={len(sw)} lần đổi; số là ms, p50 / p95 / max)\n")
        print("| Chỉ số | " + " |\n| --- | --- |\n".join([]) if False else "| Chỉ số | p50 / p95 / max |\n| --- | --- |")
        print(f"| M1 tổng (stop bắt đầu -> start trả xong) | {fmt(stat([s['total_ms'] for s in sw]))} |")
        print(f"| dừng (stop_session) | {fmt(stat([s['stop_total_ms'] for s in sw]))} |")
        print(f"| - stop_capture | {fmt(stat([s['stop']['stop_capture'] for s in sw]))} |")
        print(f"| - end_recognition (xả câu cuối) | {fmt(stat([s['stop']['end_recognition'] for s in sw]))} |")
        print(f"| - chờ hàng đợi dịch xả | {fmt(stat([s['drain_ms'] for s in sw]))} |")
        print(f"| - end_translation | {fmt(stat([s['stop']['end_translation'] for s in sw]))} |")
        print(f"| bắt đầu (start_session) | {fmt(stat([s['start_total_ms'] for s in sw]))} |")
        print(f"| - resolve_route | {fmt(stat([s['start']['resolve_route'] for s in sw]))} |")
        print(f"| - begin_translation | {fmt(stat([s['start']['begin_translation'] for s in sw]))} |")
        print(f"| - begin_recognition (VAD tạo mới) | {fmt(stat([s['start']['begin_recognition'] for s in sw]))} |")
        print(f"| - start_capture (mở lại TỆP) | {fmt(stat([s['start']['start_capture'] for s in sw]))} |")
        print(f"\nM2: `pack_loaded` mỗi lần đổi ấm: {[s['pack_loaded_events'] for s in sw]}; asr_threads theo chiều: {r['asr_threads_by_direction']}")
        print("\nLần ĐẦU (bộ đệm lạnh, tiến trình mới; bộ đệm HĐH vẫn ấm):\n")
        for c in r["cold"]:
            print(f"- chiều nguồn `{c['lang']}`: start_session {c['start_total_ms']} ms (begin_recognition {c['begin_recognition_ms']}, begin_translation {c['begin_translation_ms']}), `pack_loaded`={c['pack_loaded_events']}")
        print()

    print("## M3-M6 — nguyên mẫu đổi làn trong hội thoại luân phiên vi/en (nguồn tệp thật, thời gian thực)\n")
    groups: dict = defaultdict(list)
    for r in (x for x in records if x["kind"] == "switch_suite" and not x.get("tag")):
        groups[(r["config"], r["mode"], r["gap_ms"])].append(r)
    print("| cấu hình | mô hình | khoảng im | lần đổi | M3 chunk đầu làn mới (ms) | M5 chunk rơi (đường định tuyến / capture) | thông báo audio_dropped | câu cuối cũ mất/giảm/ok | câu đầu mới mất/giảm/ok | mất (tổng) | giảm (tổng) | sai ngôn ngữ |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for key in sorted(groups):
        rs = groups[key]
        timings = [t for r in rs for t in r["switch_timings"]]
        roles = [x for r in rs for x in r["switch_roles"]]
        count = lambda field, status: sum(1 for x in roles if x[field] == status)  # noqa: E731
        t = lambda name: sum((r["totals"].get(name) or 0) for r in rs)  # noqa: E731
        print(f"| {key[0]} | {key[1]} | {key[2]} | {len(timings)} | {fmt(stat([x['m3_first_chunk_ms'] for x in timings]))} | {t('dropped_unrouted_chunks')} / {t('capture_chunks_dropped')} | "
              f"{t('audio_dropped_notices')} | {count('old_last', 'lost')}/{count('old_last', 'degraded')}/{count('old_last', 'ok')} | "
              f"{count('new_first', 'lost')}/{count('new_first', 'degraded')}/{count('new_first', 'ok')} | {t('lost_sentences')} | {t('degraded_sentences')} | {t('wrong_lang_finals')} |")
    print("\nThành phần thời gian đổi (ms, p50 / p95 / max):\n")
    print("| cấu hình | mô hình | khoảng im | xả làn cũ (end_recognition) | chờ dịch xả | begin_translation | begin_recognition | tổng lệnh -> sẵn sàng | cổng đảo (P2) | chờ làn chờ (P2) | câu cuối cũ ra sau lệnh |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for key in sorted(groups):
        timings = [t for r in groups[key] for t in r["switch_timings"]]
        g = lambda name: fmt(stat([x.get(name) for x in timings]))  # noqa: E731
        if key[1] == "p2":
            print(f"| {key[0]} | p2 | {key[2]} | {g('old_flush_ms')} (nền) | {g('old_drain_ms')} (nền) | - | - | {g('old_end_total_after_cmd_ms')} (nền, làn cũ) | {g('gate_flip_ms')} | {g('waited_standby_ms')} | {g('old_last_final_after_cmd_ms')} |")
        else:
            print(f"| {key[0]} | {key[1]} | {key[2]} | {g('end_recognition_ms')} | {g('drain_ms')} | {g('begin_translation_ms')} | {g('begin_recognition_ms')} | {g('switch_total_ms')} | - | - | {g('old_last_final_after_cmd_ms')} |")
    print("\nM6 (làn mới): decode_ms của câu chốt đầu làn mới so với khi nhận dạng MỘT mình, và finalize_ms của nó:\n")
    print("| cấu hình | mô hình | khoảng im | decode/đơn độc (tất cả) | decode/đơn độc (chồng với xả làn kia) | finalize_ms câu đầu làn mới (ra do VAD, không do xả) | finalize_ms (mọi câu đầu) | OS threads lúc đổi |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for key in sorted(groups):
        rs = groups[key]
        merge = lambda field: stat([x for r in rs for x in ([r[field]["p50"]] if r[field]["n"] else [])])  # noqa: E731
        ratio_all = stat([r["m6_decode_ratio_vs_alone"]["p50"] for r in rs if r["m6_decode_ratio_vs_alone"]["n"]])
        ratio_ov = [(r["m6_decode_ratio_vs_alone_overlapped"]["n"], r["m6_decode_ratio_vs_alone_overlapped"]["max"]) for r in rs]
        ov_n = sum(n for n, _ in ratio_ov)
        ov_max = max((m for n, m in ratio_ov if n), default=None)
        threads = stat([x.get("os_threads") for r in rs for x in r["switch_timings"]])
        print(f"| {key[0]} | {key[1]} | {key[2]} | p50 {ratio_all['p50']} / max {max([r['m6_decode_ratio_vs_alone']['max'] for r in rs if r['m6_decode_ratio_vs_alone']['n']], default=None)} | "
              f"n={ov_n}, max {ov_max} | {fmt(stat([r['first_final_finalize_ms_not_flush_emitted']['p50'] for r in rs if r['first_final_finalize_ms_not_flush_emitted']['n']]))} (p50 các lần chạy) | "
              f"{fmt(stat([r['first_final_finalize_ms']['p50'] for r in rs if r['first_final_finalize_ms']['n']]))} | p50 {threads['p50']} max {threads['max']} |")

    print("\n## M7/M8 — bộ nhớ và nạp nền (MB, tiến trình công cụ đo; KHÔNG gồm web/giao diện)\n")
    for r in (x for x in records if x["kind"] == "mem_preload"):
        print(f"- **{r['config']} nạp sẵn cả hai làn (P2)**: sau dựng môi trường {r['m0_after_env']['private']} private; hai làn nạp {r['m1_both_lanes_loaded']}; "
              f"nạp cả hai {r['load_both_s']} s; đỉnh lấy mẫu {r['sampled_max']}; sau khi dừng: đỉnh commit tiến trình {r['after_end']['peak_commit']}")
    for r in (x for x in records if x["kind"] == "mem_background"):
        print(f"- **{r['config']} nạp làn hai ở nền (P2)**: làn một nạp xong {r['m1_lane_one_loaded']['private']} private / {r['m1_lane_one_loaded']['working_set']} working set; "
              f"nạp làn hai {r['load_lane_two_ms']} ms (bắt đầu {r['load_started_after_capture_ms']} ms sau khi thu bắt đầu); đỉnh lấy mẫu trong lúc chạy {r['sampled_max_during_play']}; "
              f"đỉnh commit tiến trình {r['mem_end']['peak_commit']}; finalize_ms làn một trước/trong/sau lúc nạp: "
              f"{fmt(r['finalize_ms_by_phase']['before'])} / {fmt(r['finalize_ms_by_phase']['during'])} / {fmt(r['finalize_ms_by_phase']['after'])}; idle trước {r['idle_pct_before']}%")
    for r in (x for x in records if x["kind"] == "switch_suite" and x.get("tag") == "fifty"):
        print(f"- **{r['config']} {r['mode']} {r['totals']['switches']} lần đổi**: xu hướng bộ nhớ {r.get('mem_trend')}; đỉnh commit tiến trình {r['mem_end']['peak_commit']}; "
              f"đỉnh working set {r['mem_end']['peak_working_set']}; mất {r['totals']['lost_sentences']}, giảm {r['totals']['degraded_sentences']}, "
              f"chunk rơi (định tuyến) {r['totals']['dropped_unrouted_chunks']}; M3 {fmt(stat([x['m3_first_chunk_ms'] for x in r['switch_timings']]))}; "
              f"số lần nạp mô hình thật (P2) asr={r['totals']['asr_loads']} mt={r['totals']['mt_loads']}")

    print("\n## Chồng lấn hai làn cùng nhận dạng (xấu nhất CPU của P2)\n")
    for r in (x for x in records if x["kind"] == "overlap"):
        print(f"- **{r['config']}**: tỷ lệ decode_ms lớn nhất khi chạy cùng lúc / một mình: {r['decode_ratio_together_vs_alone']}")
    print("\n## Nếu không trừ gốc stream_ms (nhận dạng bắt đầu giữa dòng)\n")
    for r in (x for x in records if x["kind"] == "zeropad_probe"):
        print(f"- **{r['config']}**: {r['rows']}")


if __name__ == "__main__":
    main()
