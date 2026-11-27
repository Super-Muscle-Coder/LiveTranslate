"""S-031 part B: read-only review of lane misassignment evidence. Reads ONLY results/. Never prints sentence text.

Output: a JSON document (stdout, or --out FILE under results/survey/s031_*; refuses to overwrite).

Timeline constants (seconds) of the 3-lane smoke mix come from packaging/p010_app_smoke.py build_wav:
vi clip cut at 60 s + 1 s silence, en clip 45.80 s + 1 s, de clip 6.37 s x3 each followed by 1 s. The three clip
lengths were read once from WAV headers (outside results/, not an input of this script); the total 129.91 s
matches the logged audio_duration_ms 129930.

# --- checkpoint (giao thức 07) ---
# workflow: scripts/lane_switch_review (ngoài layer, chỉ đọc results/)
# phiên: S-031 (v5, đợt 96), 27/11/2026
# trạng thái: xong; chạy tay trên các tệp results/packaging/*lanes3*.json và results/engine/*g1*.jsonl
# chưa kiểm: nhãn ngôn ngữ đoạn là heuristic đếm từ dừng, chỉ để gắn nhãn, không dùng chấm điểm
# không làm: không in chữ, không ghi ngoài --out, không import mã engine
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"

VI_END, GAP = 60.0, 1.0
EN_START = VI_END + GAP
EN_LEN, DE_LEN = 45.80, 6.37
EN_END = EN_START + EN_LEN
DE_STARTS = [EN_END + GAP + i * (DE_LEN + GAP) for i in range(3)]
CLIPS = {"vi(cut)": (0.0, VI_END), "en": (EN_START, EN_END)} | {f"de#{i + 1}": (s, s + DE_LEN) for i, s in enumerate(DE_STARTS)}

DE_WORDS = set("der die das und ist nicht ein eine einen einer mit von zu den dem des auf für auch sich es ich sie wir wird kann können".split())
EN_WORDS = set("the and is of to in that it for was with as on be are this can a an by at not from they you have".split())
LANE_LANG = {1: "vi", 2: "en", 3: "de"}


def guess_lang(text: str) -> str:
    words = [w.strip(".,;:!?\"'()").lower() for w in text.split()]
    de, en = sum(w in DE_WORDS for w in words), sum(w in EN_WORDS for w in words)
    if any(ch in text for ch in "äöüß") or de > en:
        return "de"
    return "en" if en > 0 else "other"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def smoke_runs() -> list[dict]:
    out, seen = [], {}
    for p in sorted(glob.glob(str(RES / "packaging" / "*_app_lanes3_*.json"))):
        d = load(Path(p))
        sid = d["started"]["session_id"]
        digest = d.get("digest", {})
        entry = {"file": Path(p).name, "session_id": sid, "duplicate_of": seen.get(sid)}
        seen.setdefault(sid, Path(p).name)
        ft = digest.get("final_texts")
        if not ft or not d.get("switches"):
            entry["note"] = "no usable per-segment data (no switch commands or no final_texts)"
            out.append(entry)
            continue
        entry["switch_at_s"] = {s["lane_id"]: s["at_s"] for s in d["switches"]}
        entry["final_vs_translated_counts"] = [d["summary"]["final_segment_count"], d["summary"]["translated_segment_count"]]
        entry["chunks_dropped"] = d["summary"]["chunks_dropped"]
        segs, trans = {}, {}
        for seg, detail, text in ft:
            if detail is None:
                trans[seg] = bool(text)
            else:
                lane = int(dict(kv.split("=") for kv in detail.split(";"))["lane"])
                segs[seg] = {"lane": lane, "lang_guess": guess_lang(text or ""), "words": len((text or "").split())}
        rows = []
        for seg in sorted(segs):
            s = segs[seg]
            rows.append({"segment_id": seg, "lane": s["lane"], "lang_guess": s["lang_guess"], "words": s["words"], "translated": trans.get(seg, False),
                         "lane_language": LANE_LANG[s["lane"]],
                         "foreign_in_lane": s["lang_guess"] in ("de", "en") and s["lane"] in (2, 3) and s["lang_guess"] != LANE_LANG[s["lane"]]})
        entry["segments"] = rows
        entry["total_segments"] = len(rows)
        entry["segments_without_translation"] = [r["segment_id"] for r in rows if not r["translated"]]
        entry["ids_in_one_list_only"] = sorted(set(segs) ^ set(trans))
        entry["lane_switched_mono_ms"] = [(e["detail"], e["mono_ms"]) for e in digest.get("lane_switched", [])]
        out.append(entry)
    return out


def g1_runs() -> list[dict]:
    out = []
    for name in ("g1.jsonl", "e016_diag.jsonl", "e016_g1_rerun_v1_clamp_decode.jsonl", "e016_g1_rerun.jsonl"):
        for line in (RES / "engine" / name).read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("kind") != "g1_main":
                continue
            ev, sw = r["evaluation"], r["switch"]
            groups = {g: {"switches": v["switches"], "lost": v["lost_sentences"], "degraded": v["degraded_sentences"]} for g, v in sw["by_group"].items()}
            diag = [{"turn": x["turn"], "status": x["status"], "cmd_pre_ms": x.get("cmd_pre_ms"), "cmd_audio_rel_end_ms": x.get("cmd_audio_rel_end_ms")}
                    for x in (r.get("diag_bad_turns") or [])]
            out.append({"file": name, "config": r["config"], "turns": r["turns"], "switch_requests": sw["switch_requests"], "counts": ev["counts"],
                        "wrong_lane": ev["wrong_lane"], "wrong_lang": ev["wrong_lang"], "stray_finals": ev["stray_finals"],
                        "transcript_finals": r["e2e"]["transcript_finals"], "transcript_translations": r["e2e"]["transcript_translations"],
                        "translation_on_wrong_lane": r["e2e"]["translation_on_wrong_lane"], "by_group": groups, "bad_turns": diag,
                        "old_lane_settle_ms": sw["old_lane_settle_ms_info"]})
    return out


def other_sources() -> list[dict]:
    out = []
    for p in sorted(glob.glob(str(RES / "packaging" / "*.json"))):
        name = Path(p).name
        if "lanes3" in name:
            continue
        try:
            d = load(Path(p))
        except (OSError, ValueError):
            continue
        ec = (d.get("digest") or {}).get("event_counts") if isinstance(d, dict) else None
        if ec and "lane_switched" in ec:
            out.append({"file": name, "lane_switched": ec["lane_switched"]})
    return out


def timeline(runs: list[dict]) -> list[dict]:
    rows = []
    for r in runs:
        sw = r.get("switch_at_s")
        if not sw:
            continue
        s2, s3 = sw[2], sw[3]
        rows.append({"file": r["file"], "cmd_to_lane2_at_s": s2, "cmd_to_lane3_at_s": s3,
                     "lane2_cmd_minus_en_start_s": round(s2 - EN_START, 2),
                     "lane3_cmd_minus_de_start_s": [round(s3 - s, 2) for s in DE_STARTS],
                     "de_clips_ended_before_lane3_cmd": [i + 1 for i, s in enumerate(DE_STARTS) if s + DE_LEN < s3],
                     "clips": {k: [round(a, 2), round(b, 2)] for k, (a, b) in CLIPS.items()}})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write JSON here (must be results/survey/s031_*; refuses to overwrite)")
    a = ap.parse_args()
    runs = smoke_runs()
    doc = {"smoke_lanes3": runs, "timeline": timeline(runs), "g1": g1_runs(), "other_sources_with_lane_switched": other_sources()}
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    if a.out:
        p = Path(a.out).resolve()
        if p.parent != (RES / "survey").resolve() or not p.name.startswith("s031_"):
            print("refusing: --out must be results/survey/s031_*", file=sys.stderr)
            return 2
        if p.exists():
            print("refusing to overwrite", p, file=sys.stderr)
            return 2
        p.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
