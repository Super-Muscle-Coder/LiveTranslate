"""S-024 pure logic: live, lookahead-limited sentence segmentation simulated offline on a timeline of B-015 -v3 events.
No model here: the punctuation model is injected as `marks_fn(words: tuple[str, ...]) -> tuple[str, ...]` (mark after each word).
Nothing in this file is a verdict; every number has a name.

Timeline model (see s024_data.py for how the log becomes `segs`):
  seg = {"idx", "g_start", "words" (final words), "t_final", "end_stream", "closed_by_vad", "speech_end_stream",
         "speech_end_event_t", "partials": [{"t", "words_stable"}]}   times are stream-clock ms.
Word source F: all words of a segment arrive at t_final.
Word source S: a word arrives the first time it lies inside the stable prefix of a partial, or at t_final, whichever is first.
Ledger: words since the last commit. Model runs on the last W words at every arrival event. Commit rules (first to fire):
  meaning: a SETTLED word (>= K words after it inside the ledger) carries . ? ! -> commit up to it;
  pause:   silence >= Y since the VAD end of speech with no new word -> commit everything;
  length:  ledger > N words -> commit up to the latest settled , . ? ! (else the last settled word).
"""
from dataclasses import dataclass

SENT_MARKS = ".?!"
CAP_MARKS = ".?!,"
WINDOW_W = 64


def settled_limit(length: int, k: int) -> int:
    """Index of the last word that already has >= k words after it in a ledger/window of `length` words (-1 if none)."""
    return length - 1 - k


@dataclass(frozen=True)
class Cfg:
    K: int
    Y: int
    N: int
    src: str            # "F" or "S"
    W: int = WINDOW_W
    yref: str = "end"   # "end": silence counted from the end of voiced audio (speech_end.stream_ms); "event": from the speech_end log event time


def stable_prefix_length(previous, current):
    """Copy of engine/workflows/recognize_speech/entities.py::stable_prefix_length (R7), so that `stable_prefix_chars`
    can be rebuilt from two consecutive logged partial texts (the B-015 logs do not carry the field)."""
    if not previous:
        return 0
    common = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        common += 1
    on_boundary = (common == len(current) or current[common] == " ") and (common == len(previous) or previous[common] == " ")
    if on_boundary:
        return common
    return max(current.rfind(" ", 0, common), 0)


class _Entry:
    __slots__ = ("word", "gidx", "seg", "local")

    def __init__(self, word, gidx, seg, local):
        self.word, self.gidx, self.seg, self.local = word, gidx, seg, local


def simulate(segs: list[dict], cfg: Cfg, marks_fn):
    """Run one configuration. Returns {"commits": [(gidx_last_word, t_commit, reason, n_words)], "calls": int, "events": int}."""
    ledger: list[_Entry] = []
    consumed = {}            # seg idx -> words already committed
    commits = []
    state = {"calls": 0, "timer": None}

    def gidx_of(seg, local):
        n = len(seg["words"])
        return seg["g_start"] + min(local, n - 1) if n else seg["g_start"] - 1

    def do_commit(n, t, reason):
        if n <= 0 or not ledger:
            return
        n = min(n, len(ledger))
        chunk = ledger[:n]
        del ledger[:n]
        for e in chunk:
            consumed[e.seg] = consumed.get(e.seg, 0) + 1
        commits.append((chunk[-1].gidx, t, reason, n))

    def fire_timer_if_due(t):
        tm = state["timer"]
        if tm is not None and tm <= t:
            state["timer"] = None
            do_commit(len(ledger), tm, "pause")

    def run_model_and_rules(t):
        if not ledger:
            return
        win = ledger[-cfg.W:]
        base = len(ledger) - len(win)               # ledger index of marks[0]
        words = tuple(e.word for e in win)
        marks = marks_fn(words)
        state["calls"] += 1
        L = len(win)
        # rule 1 (meaning): settled sentence ends, in order
        lim = settled_limit(L, cfg.K)
        ends = [base + i for i in range(0, min(L, lim + 1)) if marks[i] and marks[i][-1] in SENT_MARKS]
        prev = -1
        for e in ends:
            n = (e - prev)
            do_commit(n, t, "model")
            prev = e
        removed = prev + 1 if ends else 0
        base -= removed
        # rule 3 (length)
        while len(ledger) > cfg.N:
            lim_l = settled_limit(len(ledger), cfg.K)
            if lim_l < 0:
                break
            cut = None
            for idx in range(lim_l, -1, -1):
                mi = idx - base
                if 0 <= mi < L and marks[mi] and marks[mi][-1] in CAP_MARKS:
                    cut = idx
                    break
            if cut is None:
                cut = lim_l
            do_commit(cut + 1, t, "cap")
            base -= cut + 1

    n_events = 0
    t_last = 0.0
    for seg in segs:
        sidx = seg["idx"]
        # ---- partials (source S only add words) ----
        for p in seg["partials"]:
            t = p["t"]
            t_last = max(t_last, t)
            fire_timer_if_due(t)
            if cfg.src != "S":
                continue
            sw = p["words_stable"]
            present = sum(1 for e in ledger if e.seg == sidx)
            known = consumed.get(sidx, 0) + present
            if len(sw) > known:
                for loc in range(known, len(sw)):
                    ledger.append(_Entry(sw[loc], gidx_of(seg, loc), sidx, loc))
                state["timer"] = None                # a new word cancels the pause timer
                n_events += 1
                run_model_and_rules(t)
        # ---- final ----
        t = seg["t_final"]
        t_last = max(t_last, t)
        fire_timer_if_due(t)
        fw = seg["words"]
        cons = consumed.get(sidx, 0)
        mine = [e for e in ledger if e.seg == sidx]
        if cfg.src == "S" and mine:
            # replace content by the final words (positions kept, arrival times kept); drop stable words the final does not have
            keep = []
            for k, e in enumerate(mine):
                loc = cons + k
                if loc < len(fw):
                    e.word, e.gidx, e.local = fw[loc], gidx_of(seg, loc), loc
                    keep.append(e)
            drop = set(id(e) for e in mine) - set(id(e) for e in keep)
            if drop:
                ledger[:] = [e for e in ledger if id(e) not in drop]
            present = len(keep)
        else:
            present = len(mine)
        added = 0
        for loc in range(cons + present, len(fw)):
            ledger.append(_Entry(fw[loc], gidx_of(seg, loc), sidx, loc))
            added += 1
        if fw:
            if added:
                state["timer"] = None
            n_events += 1
            run_model_and_rules(t)
        if seg["closed_by_vad"] and ledger:
            ref_t = seg["speech_end_stream"] if cfg.yref == "end" else seg["speech_end_event_t"]
            state["timer"] = max(ref_t + cfg.Y, t)
    # end of stream: the pending timer fires if due, anything left is flushed (lane closed)
    tm = state["timer"]
    if ledger:
        do_commit(len(ledger), tm if tm is not None else t_last, "pause" if tm is not None else "flush")
    return {"commits": commits, "calls": state["calls"], "events": n_events}
