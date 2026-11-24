"""S-025: B-019 (flag on) and B-015v3 (flag off) engine logs -> sentence timeline, clips, boundary scoring inputs, translations,
flicker, punct_applied times. Re-uses S-024 (`s024_data`: clock origin, clip assignment, reference cuts; `s024_metrics`: F1 / latency).

Only `v5dev-*-longform-v3` sets are opened (`assert_dev_only`); `v5test-*` is rejected by name.

What is written new here (everything else is S-024 code):
- the reader keeps the `commit` and `mt` stages (S-024 reads only asr/vad);
- flag ON: sentence boundaries come from `commit.sentence_committed`; its text is the `asr.final_emitted` with the same
  (segment_id, stream_ms) (the commit event itself has no text; the final is logged a few ms after the commit); flag OFF: boundaries come from `asr.final_emitted`;
- translations: `mt.translate_done` by segment_id;
- FLORES references; chrF++; flicker; punct_applied percentiles.
"""
import json
import os
import re
import statistics
import unicodedata
from pathlib import Path

from data_prep import DATA, assert_dev_only
from punct_core import norm_words
from s024_data import clip_index_of, estimate_origin, ref_cut_info

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "results" / "bench" / "b019_log_index.json"
INDEX_ON = os.environ.get("LT_S025_INDEX")   # S-025b: B-019b stream index (flag-on side); flag-off fields stay from INDEX (B-015v3)
FLORES = Path(r"E:\LiveTranslateData\public\flores200\flores200_dataset")
LANGS = ("vi", "en", "ru", "en-l2vi")
# source code, target code of FLORES-200 per dev set (direction from the B-019 order: vi->en, en->vi, ru->en); en-l2vi has none
FLORES_CODES = {"vi": ("vie_Latn", "eng_Latn"), "en": ("eng_Latn", "vie_Latn"), "ru": ("rus_Cyrl", "eng_Latn")}


def read_index() -> dict:
    base = json.loads(INDEX.read_text(encoding="utf-8"))
    if not INDEX_ON:
        return base
    on = json.loads(Path(INDEX_ON).read_text(encoding="utf-8"))
    out = {}
    for lg, v in base.items():
        o = on[lg]
        out[lg] = dict(v) | {k: o[k] for k in ("flag_on_log", "flag_on_scores", "flag_on_run_dir", "mem_csv", "_summary") if k in o}
        rj = o["flag_on_runs_json"]   # B-019b index holds a note, not a path: use b019b_runs_<lang>_on.json next to the scores
        out[lg]["flag_on_runs_json"] = rj if Path(rj).exists() else str(Path(o["flag_on_scores"]).with_name(f"b019b_runs_{lg}_on.json"))
    return out


def log_path(lang: str, flag: str) -> str:
    """flag 'on' (B-019) or 'off' (B-015v3); path from the B-019 log index."""
    assert flag in ("on", "off")
    return read_index()[lang][f"flag_{flag}_log"]


def read_events(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def estimate_origin_finals(events: list[dict]) -> tuple[float, float]:
    """Stream-clock origin from `final_emitted` events only (stream_ms + value_ms = stream position at emission).
    S-024 used partial+final events; with the flag on, the `stream_ms`/`value_ms` of many partials no longer follow that rule
    (residual up to 24 s on vi), while all finals sit within a few ms of the file-source start (`device_opened` mono). So the
    flag-on origin must come from finals only; the flag-off origin is computed the same way here (difference to S-024's reported)."""
    import statistics as st
    xs = [e["mono_ms"] - e["stream_ms"] - e["value_ms"] for e in events
          if e["event"] == "final_emitted" and e["stream_ms"] is not None and e["value_ms"] is not None]
    org = st.median(xs)
    return org, max(abs(x - org) for x in xs)


def build_sentences(events: list[dict], origin: float, flag: str, boundary_source: str | None = None) -> list[dict]:
    """Committed source sentences in order: {sid, words, text, t_commit (stream clock), end_stream, translation}.
    boundary_source 'sentence_committed' (default for flag on) or 'final_emitted' (default for flag off; also the mutant for on)."""
    src = boundary_source or ("sentence_committed" if flag == "on" else "final_emitted")
    finals, translations = {}, {}
    for e in events:
        if e["event"] == "final_emitted":
            finals.setdefault((e["segment_id"], e["stream_ms"]), e)
        elif e["event"] == "translate_done" and e["segment_id"] not in translations:
            translations[e["segment_id"]] = e["text"] or ""
    out = []
    for e in events:
        if e["event"] != src:
            continue
        if src == "sentence_committed":
            fin = finals.get((e["segment_id"], e["stream_ms"]))
            if fin is None:
                raise ValueError(f"sentence_committed without final_emitted at segment {e['segment_id']} stream {e['stream_ms']}")
        else:
            fin = e
        text = fin["text"] or ""
        out.append({"sid": e["segment_id"], "text": text, "words": norm_words(text), "t_commit": e["mono_ms"] - origin,
                    "end_stream": fin["stream_ms"], "translation": translations.get(e["segment_id"]),
                    "detail": e.get("detail")})
    return out


def load_set(lang: str, flag: str, boundary_source: str | None = None, path: str | None = None) -> dict:
    index = read_index()[lang]
    runs = json.loads(Path(index[f"flag_{flag}_runs_json"]).read_text(encoding="utf-8"))[0]
    assert_dev_only(runs["dataset_id"])
    key = json.loads((DATA / runs["dataset_id"] / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    events = read_events(path or index[f"flag_{flag}_log"])
    origin, resid = estimate_origin_finals(events)
    origin_s024, resid_s024 = estimate_origin([e for e in events if e["stage"] in ("asr", "vad")])
    sents = build_sentences(events, origin, flag, boundary_source)
    offsets = runs["clip_offsets"]
    starts = [c["start_stream_ms"] for c in offsets]
    for s in sents:
        s["clip"] = clip_index_of(starts, s["end_stream"])
    utts = {c["clip_id"]: c["utterances"] for c in key["clips"]}
    clips = []
    for ci, off in enumerate(offsets):
        cs = [s for s in sents if s["clip"] == ci and s["words"]]
        words = [w for s in cs for w in s["words"]]
        info = ref_cut_info(utts[off["clip_id"]], words, off["start_stream_ms"])
        ends, t = [], 0
        for s in cs:
            t += len(s["words"])
            ends.append((t, s["t_commit"]))
        clips.append({"clip_id": off["clip_id"], "n": len(words), "words": words, "ref": info, "engine": ends[:-1],
                      "sentences": cs, "utterances": utts[off["clip_id"]]})
    return {"lang": lang, "flag": flag, "dataset_id": runs["dataset_id"], "origin_ms": origin, "origin_resid_max_ms": resid,
            "origin_s024_ms": origin_s024, "origin_s024_resid_max_ms": resid_s024,
            "audio_ms": runs["session"]["audio_duration_ms"], "sentences": sents, "clips": clips, "events": events}


# ---------------------------------------------------------------- FLORES references
def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFC", s).lower()
    return re.sub(r"[\W_]+", " ", s).strip()


def read_flores(code: str) -> list[str]:
    out = []
    for split in ("dev", "devtest"):
        out += (FLORES / split / f"{code}.{split}").read_text(encoding="utf-8").splitlines()
    return out


def flores_lookup(lang: str) -> dict:
    """{normalised FLORES source sentence -> [line indexes]}, plus target lines. The match is by TEXT (normalised: NFC, lower case,
    punctuation removed); FLORES lines are parallel across languages, so the target is the same line index of the target file."""
    src_code, tgt_code = FLORES_CODES[lang]
    src, tgt = read_flores(src_code), read_flores(tgt_code)
    idx = {}
    for i, s in enumerate(src):
        idx.setdefault(norm_key(s), []).append(i)
    return {"idx": idx, "tgt": tgt, "src": src}


def clip_reference(clip: dict, lookup: dict, shift: int = 0) -> tuple[str, int, int]:
    """Concatenated FLORES target sentences of the clip's source utterances (in order). Returns (text, matched, total).
    `shift` != 0 is for the bite test only: takes the line `shift` lines away (a wrong sentence)."""
    parts, hit = [], 0
    for u in clip["utterances"]:
        ids = lookup["idx"].get(norm_key(u["reference_text"]))
        if ids:
            hit += 1
            parts.append(lookup["tgt"][(ids[0] + shift) % len(lookup["tgt"])])
    return " ".join(parts), hit, len(clip["utterances"])


def clip_hypothesis(clip: dict) -> str:
    return " ".join(s["translation"] for s in clip["sentences"] if s["translation"])


def chrf_clips(clips: list[dict], lookup: dict, shift: int = 0) -> dict:
    """chrF++ (sacrebleu CHRF word_order=2) at clip level: per-clip score, their mean (primary), and the corpus-level score."""
    from sacrebleu.metrics import CHRF
    chrf = CHRF(word_order=2)
    hyps, refs, per, matched, total = [], [], [], 0, 0
    for c in clips:
        ref, hit, n = clip_reference(c, lookup, shift)
        matched += hit
        total += n
        hyp = clip_hypothesis(c)
        hyps.append(hyp)
        refs.append(ref)
        per.append(chrf.sentence_score(hyp, [ref]).score)
    return {"per_clip": per, "mean": statistics.mean(per) if per else None,
            "corpus": chrf.corpus_score(hyps, [refs]).score if hyps else None,
            "utterances_matched": matched, "utterances": total, "n_clips": len(clips)}


# ---------------------------------------------------------------- flicker (bench `revisions_of` / `_flicker`)
def _common_prefix(a: list[str], b: list[str]) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def flicker(events: list[dict], append_final: bool = True) -> dict:
    """bench score_run `_flicker`, same definition: per segment_id the partial texts in `count` order, then the final text
    (first final of that segment_id); removed words = len(before) - common prefix over consecutive shown texts;
    flicker_ratio = removed words / words of final texts (str.split). `append_final=False` is the variant without the final text."""
    recs = {}
    for e in events:
        sid = e["segment_id"]
        if sid is None:
            continue
        r = recs.setdefault(sid, {"partials": [], "final": None})
        if e["event"] == "partial_emitted":
            r["partials"].append(e)
        elif e["event"] == "final_emitted" and r["final"] is None:
            r["final"] = e
    removed_total = final_words = 0
    steps = []
    for r in recs.values():
        shown = [p["text"] for p in sorted(r["partials"], key=lambda p: (p["count"] is None, p["count"] or 0)) if p["text"] is not None]
        if append_final and r["final"] is not None and r["final"]["text"] is not None:
            shown.append(r["final"]["text"])
        rem = ch = 0
        for a, b in zip(shown, shown[1:]):
            x, y = a.split(), b.split()
            d = len(x) - _common_prefix(x, y)
            rem += d
            ch += 1 if d > 0 else 0
        removed_total += rem
        if r["final"] is not None and r["final"]["text"]:
            final_words += len(r["final"]["text"].split())
        if any(p["text"] is not None for p in r["partials"]):
            steps.append(ch)
    return {"flicker_ratio": removed_total / final_words if final_words else 0.0, "removed_words": removed_total,
            "final_words": final_words, "mean_revisions_per_segment": statistics.mean(steps) if steps else 0.0}


def punct_applied_ms(events: list[dict]) -> list[float]:
    return [e["value_ms"] for e in events if e["event"] == "punct_applied" and e["value_ms"] is not None]
