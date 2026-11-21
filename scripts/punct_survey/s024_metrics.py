"""S-024 scoring: boundary F1 (word level, same alignment and tolerance as S-022), bucket F1 by inserted silence, commit latency,
fragmentation. Pure functions; times are stream-clock ms."""
import statistics

from punct_core import GAP_BUCKET_MS, Tally, match_count, score_bucket

TOL = 1
GAPS = (150, 250, 350, 600, 900)
LAT_SPLIT_MS = 450          # plan: latency groups "silence < 450 ms" and ">= 450 ms"


def match_pairs(pred: list[int], ref: list[int], tol: int) -> list[tuple[int, int]]:
    """Greedy one-to-one matching of sorted positions within +-tol (same algorithm as punct_core.match_count) -> index pairs
    (index into sorted(pred), index into sorted(ref))."""
    p_order = sorted(range(len(pred)), key=lambda i: pred[i])
    r_order = sorted(range(len(ref)), key=lambda i: ref[i])
    i = j = 0
    out = []
    while i < len(p_order) and j < len(r_order):
        a, b = pred[p_order[i]], ref[r_order[j]]
        if abs(a - b) <= tol:
            out.append((p_order[i], r_order[j]))
            i += 1
            j += 1
        elif a < b:
            i += 1
        else:
            j += 1
    return out


def pct(xs: list[float], p: float):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def lat_summary(xs: list[float]) -> dict:
    return {"n": len(xs), "p50": None if not xs else round(pct(xs, 0.5), 1), "p95": None if not xs else round(pct(xs, 0.95), 1),
            "mean": None if not xs else round(statistics.mean(xs), 1)}


def score_set(clips: list[dict], preds: list[list[tuple[int, float]]], tols=(0, 1, 2)) -> dict:
    """clips: s024_data clips; preds[i] = [(position b in clip words, commit time ms)] for clip i (positions 1..n-1).
    Returns tallies per tolerance, bucket tallies (tol 1), latency samples (tol 1, matched boundaries), fragmentation."""
    tal = {t: Tally() for t in tols}
    bucket = {g: Tally() for g in GAPS}
    b150_350 = Tally()
    lat = {"lt450": [], "ge450": []}
    n_pred_sent = n_ref_sent = split_refs = 0
    for c, pr in zip(clips, preds):
        pos = [b for b, _ in pr]
        ref = [b for b, _, _ in c["ref"]]
        for t in tols:
            tal[t].add(match_count(pos, ref, t), len(pos), len(ref))
        for g in GAPS:
            rb = [b for b, _, gap in c["ref"] if gap == g]
            r = score_bucket(pos, ref, rb, TOL)
            bucket[g].add(*r)
            if g in GAP_BUCKET_MS:
                b150_350.add(*r)
        for pi, ri in match_pairs(pos, ref, TOL):
            _, end_ms, gap = c["ref"][ri]
            if pr[pi][1] is not None:          # offline ceiling has no commit time
                lat["lt450" if gap < LAT_SPLIT_MS else "ge450"].append(pr[pi][1] - end_ms)
        n_pred_sent += len(pos) + 1
        n_ref_sent += len(ref) + 1
        # reference sentences that contain at least one predicted cut that matches no reference cut (cut vun)
        edges = [0] + sorted(ref) + [c["n"]]
        extra = [p for p in pos if not any(abs(p - r) <= TOL for r in ref)]
        split_refs += sum(1 for a, b in zip(edges[:-1], edges[1:]) if any(a < p < b for p in extra))
    return {"tally": {str(t): tal[t].as_dict() for t in tols}, "bucket": {str(g): bucket[g].as_dict() for g in GAPS},
            "bucket_150_350": b150_350.as_dict(), "lat_samples": {k: [round(x) for x in v] for k, v in lat.items()},
            "n_pred_sentences": n_pred_sent, "n_ref_sentences": n_ref_sent, "ref_sentences_split": split_refs}


def commits_to_preds(clips: list[dict], commits: list[tuple]) -> tuple[list[list[tuple[int, float]]], int]:
    """Simulation commits (global last-word index, time, reason, n) -> per-clip (position, time); duplicates keep the first;
    positions outside 1..n-1 are dropped. Returns (preds, number of commit boundaries that fall outside every clip)."""
    preds = [dict() for _ in clips]
    outside = 0
    for g, t, _, _ in commits:
        placed = False
        for ci, c in enumerate(clips):
            if c["g0"] <= g < c["g0"] + c["n"]:
                b = g + 1 - c["g0"]
                if 0 < b < c["n"]:
                    preds[ci].setdefault(b, t)
                placed = True
                break
        if not placed:
            outside += 1
    return [sorted(p.items()) for p in preds], outside


def engine_preds(clips: list[dict]) -> list[list[tuple[int, float]]]:
    return [list(c["engine"]) for c in clips]
