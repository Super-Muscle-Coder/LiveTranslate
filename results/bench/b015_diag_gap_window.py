"""B-015 chẩn đoán phụ (không thuộc hợp đồng): ranh giới tính đúng nếu câu chốt dứt trong [position-500, next_start+500] (cửa sổ khoảng lặng), r0 mỗi bộ."""
import json, glob
for k in ["vi", "en", "ru", "en-l2vi"]:
    run = sorted(d for d in glob.glob(f"E:/LiveTranslate_work/out_b015_{k}/*") if glob.glob(d + "/run_manifest.json"))[0]
    m = json.load(open(run + "/run_manifest.json", encoding="utf8"))
    key = {c["clip_id"]: c for c in json.load(open(f"E:/LiveTranslateData/datasets/v5dev-{k}-longform/answer_key.json", encoding="utf8"))["clips"]}
    ev = [json.loads(l) for l in open(run + "/log_events.jsonl", encoding="utf8")]
    finals = [e for e in ev if e["event"] == "final_emitted" and e["segment_id"] is not None and (e["text"] or "").strip()]
    tp = fp = fn = 0; lead = []
    for o in m["clip_offsets"]:
        c = key[o["clip_id"]]
        ends = sorted(e["stream_ms"] - o["start_stream_ms"] for e in finals if o["start_stream_ms"] <= e["stream_ms"] <= o["end_stream_ms"] + 1500)[:-1]
        used = set()
        for b in c["boundaries"]:
            hit = [i for i, p in enumerate(ends) if i not in used and b["position_ms"] - 500 <= p <= b["next_start_ms"] + 500]
            if hit:
                tp += 1; used.add(hit[0]); lead.append(ends[hit[0]] - b["position_ms"])
            else:
                fn += 1
        fp += len(ends) - len(used)
    p = tp / (tp + fp); r = tp / (tp + fn)
    lead.sort()
    print(f"{k}: window-F1 {2*p*r/(p+r):.3f} P {p:.2f} R {r:.2f} tp {tp} fp {fp} fn {fn}; median(end - position_ms) of hits {lead[len(lead)//2]} ms")
