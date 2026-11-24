"""S-025b extras: (a) V2 count (pause commit <=200 ms of stream_ms after a forced_cut, reset by speech_end in log order, as
B-019b counted); (b) G8 reference number ignoring case and punctuation. Dev logs only. Writes results/survey/s025b_extra_<stamp>.json (never overwrites).
Run (with LT_S025_INDEX = b019b_log_index_stream.json): scripts\survey\.venv\Scripts\python scripts\punct_survey\s025b_extra.py"""
import json
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s025_data as D  # noqa: E402


def v2_count(events: list[dict]) -> tuple[int, int]:
    n = 0
    last = None
    forced = 0
    for e in events:
        if e["event"] == "forced_cut":
            last = e["stream_ms"]
            forced += 1
        elif e["event"] == "speech_end":
            last = None
        elif e["event"] == "sentence_committed" and last is not None and "reason=pause" in (e["detail"] or "") and 0 <= e["stream_ms"] - last <= 200:
            n += 1
    return forced, n


def norm_text(s):
    if s is None:
        return None
    return " ".join("".join(ch for ch in s.casefold() if not unicodedata.category(ch).startswith("P")).split())


def main():
    idx = D.read_index()
    out = {"v2": {}, "flicker_normalised": {}}
    rem = {"on": [0, 0], "off": [0, 0]}
    for lg in D.LANGS:
        for flag in ("on", "off"):
            ev = D.read_events(idx[lg][f"flag_{flag}_log"])
            if flag == "on":
                out["v2"][lg] = dict(zip(("forced_cut_n", "pause_within_200ms_stream"), v2_count(ev)))
                old = D.read_events(json.loads(D.INDEX.read_text(encoding="utf-8"))[lg]["flag_on_log"])
                out["v2"][lg]["b019_pause_within_200ms_stream"] = v2_count(old)[1]
            ev2 = [dict(e, text=norm_text(e["text"])) if e["event"] in ("partial_emitted", "final_emitted") else e for e in ev]
            f = D.flicker(ev2)
            out["flicker_normalised"][f"{lg}|{flag}"] = f
            rem[flag][0] += f["removed_words"]
            rem[flag][1] += f["final_words"]
    out["flicker_normalised"]["all4|on"] = rem["on"][0] / rem["on"][1]
    out["flicker_normalised"]["all4|off"] = rem["off"][0] / rem["off"][1]
    target = D.ROOT / "results" / "survey" / f"s025b_extra_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    assert not target.exists()
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", target)
    print(json.dumps(out["v2"]))
    for k, v in out["flicker_normalised"].items():
        print(k, v if isinstance(v, float) else round(v["flicker_ratio"], 3))


if __name__ == "__main__":
    main()
