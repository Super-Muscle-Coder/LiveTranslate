"""S-024b pure logic: S-024 simulation with the pause rule replaced by a MODEL-CONFIRMED pause rule. No model here: the model is injected as
`model_fn(words: tuple[str, ...]) -> (marks, p_end)`: marks[i] is the argmax mark after word i, p_end[i] the softmax probability mass of
. ? ! after word i. Nothing in this file is a verdict.

Rules (first to fire):
  meaning: a SETTLED word (>= K words after it in the ledger) carries . ? ! -> commit up to it           (unchanged from S-024)
  length:  ledger > N words -> commit up to the latest settled , . ? ! (else last settled word)           (unchanged)
  check:   at the VAD end-of-speech report (max(speech_end log event time, final time)) the model runs on the END of the ledger with no word
           after it; if p_end(last word) >= theta commit everything NOW (reason "vadconf");
  ymax:    otherwise wait for new words; if the silence (counted from the end of voiced audio, as S-024 main) reaches Y_max with no new
           word, commit everything (reason "ymax").
A new word cancels the check and the Y_max timer; the meaning rule then applies as usual.
The check re-uses the model result of the window computed when the last word arrived (same words, deterministic): no extra model call.
"""
from dataclasses import dataclass

from s024_sim import CAP_MARKS, SENT_MARKS, WINDOW_W, _Entry, settled_limit  # noqa: F401


@dataclass(frozen=True)
class CfgB:
    K: int
    theta: float
    Ymax: int
    N: int
    src: str            # "F" or "S"
    W: int = WINDOW_W


def simulate_b(segs: list[dict], cfg: CfgB, model_fn):
    """Returns {"commits": [(gidx_last_word, t, reason, n_words)], "calls", "events", "pauses": {...}}."""
    ledger: list[_Entry] = []
    consumed = {}
    commits = []
    st = {"calls": 0, "check": None, "ymax": None, "open": False}
    pauses = {"open": 0, "confirmed": 0, "ymax": 0, "continued": 0}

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

    def close_pause_continued():
        if st["open"]:
            pauses["continued"] += 1
            st["open"] = False

    def fire_due(t):
        while True:
            tc, ty = st["check"], st["ymax"]
            due_c = tc is not None and tc <= t
            due_y = ty is not None and ty <= t
            if not (due_c or due_y):
                return
            if due_c and (not due_y or tc <= ty):
                st["check"] = None
                if not ledger:
                    st["ymax"] = None
                    continue
                win = ledger[-cfg.W:]
                _, pend = model_fn(tuple(e.word for e in win))
                pauses["open"] += 1
                st["open"] = True
                if pend[-1] >= cfg.theta:
                    do_commit(len(ledger), tc, "vadconf")
                    pauses["confirmed"] += 1
                    st["open"] = False
                    st["ymax"] = None
            else:
                st["ymax"] = None
                if ledger:
                    do_commit(len(ledger), ty, "ymax")
                    if st["open"]:
                        pauses["ymax"] += 1
                        st["open"] = False
                else:
                    close_pause_continued()

    def run_model_and_rules(t):
        if not ledger:
            return
        win = ledger[-cfg.W:]
        base = len(ledger) - len(win)
        marks, _ = model_fn(tuple(e.word for e in win))
        st["calls"] += 1
        L = len(win)
        lim = settled_limit(L, cfg.K)
        ends = [base + i for i in range(0, min(L, lim + 1)) if marks[i] and marks[i][-1] in SENT_MARKS]
        prev = -1
        for e in ends:
            do_commit(e - prev, t, "model")
            prev = e
        base -= prev + 1 if ends else 0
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

    def new_word():
        st["check"] = None
        st["ymax"] = None
        close_pause_continued()

    n_events = 0
    t_last = 0.0
    for seg in segs:
        sidx = seg["idx"]
        for p in seg["partials"]:
            t = p["t"]
            t_last = max(t_last, t)
            fire_due(t)
            if cfg.src != "S":
                continue
            sw = p["words_stable"]
            present = sum(1 for e in ledger if e.seg == sidx)
            known = consumed.get(sidx, 0) + present
            if len(sw) > known:
                for loc in range(known, len(sw)):
                    ledger.append(_Entry(sw[loc], gidx_of(seg, loc), sidx, loc))
                new_word()
                n_events += 1
                run_model_and_rules(t)
        t = seg["t_final"]
        t_last = max(t_last, t)
        fire_due(t)
        fw = seg["words"]
        cons = consumed.get(sidx, 0)
        mine = [e for e in ledger if e.seg == sidx]
        if cfg.src == "S" and mine:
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
                new_word()
            n_events += 1
            run_model_and_rules(t)
        if seg["closed_by_vad"] and ledger:
            ev = seg["speech_end_event_t"]
            st["check"] = max(ev if ev is not None else seg["speech_end_stream"], t)
            st["ymax"] = max(seg["speech_end_stream"] + cfg.Ymax, t)
    fire_due(float("inf"))
    if ledger:
        do_commit(len(ledger), t_last, "flush")
    return {"commits": commits, "calls": st["calls"], "events": n_events, "pauses": pauses}
