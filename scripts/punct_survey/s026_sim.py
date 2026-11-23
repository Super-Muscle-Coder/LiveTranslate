"""S-026 pure logic: the S-024b sentence-assembly simulation (source S) with five switchable variants, plus a model of what the engine
SHOWS (partial display and committed text), so that flicker and punctuation "jumps" can be measured. No model here: the model is
injected as `model_fn(words: tuple[str, ...]) -> (marks, p_end, cases, sent_marks)` (tuples, one entry per word; same fields as the
engine's PunctResult). Nothing in this file is a verdict.

Rules (identical to S-024b / engine SentenceAssembler, first to fire):
  meaning: a SETTLED word (>= K words after it in the ledger) carries . ? ! -> commit up to it
           [V4: skipped while the sentence so far has fewer than M words; the words stay in the ledger and join the next sentence]
  length:  ledger > N words -> commit up to the latest settled , . ? ! (else the last settled word)                         [V5: N]
  check:   at the VAD end-of-speech report the model runs on the end of the ledger; p_end(last) >= theta -> commit everything ("vadconf");
           [V2: the same check is armed when an ASR segment is closed by a FORCED CUT (vad.forced_cut) and not by end of speech; it has
           no Y_max branch; reason "forcedconf"]
  ymax:    otherwise wait; silence (from the end of voiced audio) reaches Y_max with no new word -> commit everything
Variants: V1 = `cfg.v1` (display only: stable words carry the marks and case of the latest model result); V3 = `cfg.K = 1`.
Display model (engine `_emit_sentence_partial`): after every partial and after every ASR final, the shown text is the unconsumed ledger
words plus the unstable tail of the open ASR segment, lower case except the first letter, no marks; the committed text is
`render_sentence(words, marks, cases, end_mark)` of the model result of the last window run (engine `_commit`).
"""
from dataclasses import dataclass, field

from punct_core import norm_words, strip_marks_word
from s024_sim import CAP_MARKS, SENT_MARKS, WINDOW_W, _Entry, settled_limit

CASE_CAP, CASE_UPPER, CASE_LOWER = "Cap", "UPPER", "lower"
MUTANTS = frozenset({"v1_tail_marked", "v2_no_theta", "v4_block_silence"})


@dataclass(frozen=True)
class CfgC:
    K: int = 2
    theta: float = 0.7
    Ymax: int = 3000
    N: int = 60
    W: int = WINDOW_W
    M: int = 0              # V4: minimum words of a meaning-rule sentence (0 = rule off)
    v1: bool = False        # V1: marks and case on the stable part of the shown partial
    v2: bool = False        # V2: model-confirmed check at forced cuts

    def label(self) -> str:
        parts = []
        if self.v1:
            parts.append("V1")
        if self.v2:
            parts.append("V2")
        if self.K != 2:
            parts.append(f"V3(K={self.K})")
        if self.M:
            parts.append(f"V4(M={self.M})")
        if self.N != 60:
            parts.append(f"V5(N={self.N})")
        return "+".join(parts) if parts else "baseline"


def render_sentence(words, marks, cases, end_mark: str) -> str:
    """Copy of engine entities.render_sentence: marks and case of the model; the first letter is always upper case; end_mark (if any)
    replaces the mark of the last word."""
    parts = []
    last = len(words) - 1
    for i, word in enumerate(words):
        case = cases[i] if i < len(cases) else CASE_LOWER
        text = word.upper() if case == CASE_UPPER else (word[:1].upper() + word[1:] if case == CASE_CAP else word)
        mark = marks[i] if i < len(marks) else ""
        if i == last and end_mark:
            mark = end_mark
        parts.append(text + mark)
    text = " ".join(parts)
    for index, char in enumerate(text):
        if char.isalpha():
            return text[:index] + char.upper() + text[index + 1:]
    return text


def interpolate_position(start: float, end: float, word_lengths: list, index: int, *, upper: bool) -> int:
    """Copy of engine entities.interpolate_position (estimate of the start / end of word `index` of an ASR segment, by characters)."""
    if not word_lengths or end <= start:
        return int(max(end, start) if upper else start)
    index = min(max(index, 0), len(word_lengths) - 1)
    before = sum(word_lengths[:index]) + index
    total = sum(word_lengths) + len(word_lengths) - 1
    chars = before + (word_lengths[index] if upper else 0)
    return int(start + (end - start) * chars / max(total, 1))


@dataclass
class Sentence:
    displays: list = field(default_factory=list)       # shown texts while the sentence was open
    disp_marks: list = field(default_factory=list)     # per display: tuple of the mark shown after each word position ('' if none)
    disp_tail_from: list = field(default_factory=list)  # per display: index of the first unstable (tail) word
    text: str = ""
    final_marks: tuple = ()
    n_words: int = 0
    end_ms: int = 0
    reason: str = ""


def simulate_c(segs: list, cfg: CfgC, model_fn, mutants: frozenset = frozenset()) -> dict:
    """Returns {"commits": [(gidx_last_word, t, reason, n_words)], "sentences": [Sentence], "calls", "events", "pauses", "forced"}."""
    assert mutants <= MUTANTS
    ledger: list[_Entry] = []
    consumed: dict = {}
    commits: list = []
    sentences: list = []
    seg_state: dict = {}
    st = {"calls": 0, "check": None, "check_kind": None, "ymax": None, "open": False, "res": None, "res_words": (), "rbase": 0,
          "cur": None, "prev_end": None}
    pauses = {"open": 0, "confirmed": 0, "ymax": 0, "continued": 0}
    forced = {"armed": 0, "confirmed": 0}

    def gidx_of(seg, local):
        n = len(seg["words"])
        return seg["g_start"] + min(local, n - 1) if n else seg["g_start"] - 1

    def window_result():
        win = ledger[-cfg.W:]
        words = tuple(e.word for e in win)
        st["res"] = model_fn(words)
        st["res_words"] = words
        st["rbase"] = len(ledger) - len(win)
        return st["res"]

    def pos_of(entry, upper):
        ss = seg_state[entry.seg]
        end = ss["end"] if ss["end"] is not None else ss["pos"]
        if end is None:
            end = ss["start"]
        return interpolate_position(ss["start"], end, ss["lens"], entry.local, upper=upper)

    def do_commit(n, t, reason, confirm=False):
        if n <= 0 or not ledger:
            return
        n = min(n, len(ledger))
        chunk = ledger[:n]
        res = st["res"]
        marks, cases = [], []
        for i in range(n):
            mi = i - st["rbase"]
            known = res is not None and 0 <= mi < len(res[0])
            marks.append(res[0][mi] if known else "")
            cases.append(res[2][mi] if known else CASE_LOWER)
        end_mark = ""
        last_mi = n - 1 - st["rbase"]
        if confirm and res is not None and 0 <= last_mi < len(res[0]) and (not marks[-1] or marks[-1][-1] not in SENT_MARKS):
            end_mark = res[3][last_mi]
        words = [e.word for e in chunk]
        shown_marks = list(marks)
        if end_mark:
            shown_marks[-1] = end_mark
        start = pos_of(chunk[0], False)
        end = max(pos_of(chunk[-1], True), start)
        sent = st["cur"] or Sentence()
        st["cur"] = None
        sent.text = render_sentence(words, marks, cases, end_mark)
        sent.final_marks = tuple(shown_marks)
        sent.n_words = n
        sent.end_ms = end
        sent.reason = reason
        sentences.append(sent)
        del ledger[:n]
        st["rbase"] -= n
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
                kind = st["check_kind"]
                st["check"] = None
                if not ledger:
                    st["ymax"] = None
                    continue
                res = window_result()
                if kind == "vad":
                    pauses["open"] += 1
                    st["open"] = True
                else:
                    forced["armed"] += 1
                ok = res[1][-1] >= cfg.theta or (kind == "forced" and "v2_no_theta" in mutants)
                if ok and "v4_block_silence" in mutants and cfg.M and len(ledger) < cfg.M:
                    ok = False
                if ok:
                    do_commit(len(ledger), tc, "vadconf" if kind == "vad" else "forcedconf", confirm=True)
                    if kind == "vad":
                        pauses["confirmed"] += 1
                        st["open"] = False
                    else:
                        forced["confirmed"] += 1
                    st["ymax"] = None
            else:
                st["ymax"] = None
                if ledger:
                    window_result()
                    do_commit(len(ledger), ty, "ymax")
                    if st["open"]:
                        pauses["ymax"] += 1
                        st["open"] = False
                else:
                    close_pause_continued()

    def run_model_and_rules(t):
        if not ledger:
            return
        res = window_result()
        marks = res[0]
        st["calls"] += 1
        L = len(marks)
        lim = settled_limit(L, cfg.K)
        base0 = st["rbase"]
        ends = [base0 + i for i in range(0, min(L, lim + 1)) if marks[i] and marks[i][-1] in SENT_MARKS]
        prev = -1
        for e in ends:
            n = e - prev
            if cfg.M and n < cfg.M:
                continue                                       # V4: too short for the meaning rule; the words stay in the ledger
            do_commit(n, t, "model")
            prev = e
        while len(ledger) > cfg.N:
            lim_l = settled_limit(len(ledger), cfg.K)
            if lim_l < 0:
                break
            cut = None
            for idx in range(lim_l, -1, -1):
                mi = idx - st["rbase"]
                if 0 <= mi < L and marks[mi] and marks[mi][-1] in CAP_MARKS:
                    cut = idx
                    break
            if cut is None:
                cut = lim_l
            do_commit(cut + 1, t, "cap")

    def new_word():
        st["check"] = None
        st["ymax"] = None
        close_pause_continued()

    def emit_display(tail):
        words = [e.word for e in ledger]
        n_stable = len(words)
        words = words + list(tail)
        if not words:
            return
        marks = [""] * len(words)
        cases = [CASE_LOWER] * len(words)
        if cfg.v1 and st["res"] is not None:
            res = st["res"]
            for i in range(n_stable):
                mi = i - st["rbase"]
                if 0 <= mi < len(res[0]) and st["res_words"][mi] == words[i]:
                    marks[i] = res[0][mi]
                    cases[i] = res[2][mi]
        if "v1_tail_marked" in mutants:
            for i in range(n_stable, len(words)):
                marks[i] = ","
        sent = st["cur"]
        if sent is None:
            sent = st["cur"] = Sentence()
        sent.displays.append(render_sentence(words, marks, cases, ""))
        sent.disp_marks.append(tuple(marks))
        sent.disp_tail_from.append(n_stable)

    n_events = 0
    t_last = 0.0
    for seg in segs:
        sidx = seg["idx"]
        ss = seg_state[sidx] = {"start": seg["start_stream"], "end": None, "pos": None, "lens": []}
        for p in seg["partials"]:
            t = p["t"]
            t_last = max(t_last, t)
            pw = norm_words(p["text"])
            ss["lens"] = [len(w) for w in pw]
            if p.get("pos") is not None:
                ss["pos"] = p["pos"]
            fire_due(t)
            sw = p["words_stable"]
            present = sum(1 for e in ledger if e.seg == sidx)
            known = consumed.get(sidx, 0) + present
            if len(sw) > known:
                for loc in range(known, len(sw)):
                    ledger.append(_Entry(sw[loc], gidx_of(seg, loc), sidx, loc))
                new_word()
                n_events += 1
                run_model_and_rules(t)
            present = sum(1 for e in ledger if e.seg == sidx)
            emit_display(pw[consumed.get(sidx, 0) + present:])
        t = seg["t_final"]
        t_last = max(t_last, t)
        fw = seg["words"]
        ss["end"] = seg["end_stream"]
        ss["lens"] = [len(w) for w in fw]
        fire_due(t)
        cons = consumed.get(sidx, 0)
        mine = [e for e in ledger if e.seg == sidx]
        if mine:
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
            st["check_kind"] = "vad"
            st["ymax"] = max(seg["speech_end_stream"] + cfg.Ymax, t)
        elif cfg.v2 and seg.get("forced_event_t") is not None and ledger:
            st["check"] = max(seg["forced_event_t"], t)
            st["check_kind"] = "forced"
            st["ymax"] = None
        fire_due(t)                                            # engine add_final: advance(t) right after arming the check
        emit_display(())
    fire_due(float("inf"))
    if ledger:
        window_result()
        do_commit(len(ledger), t_last, "flush")
    return {"commits": commits, "sentences": sentences, "calls": st["calls"], "events": n_events, "pauses": pauses, "forced": forced}


# ---------------------------------------------------------------- flicker and mark "jumps" (pure, on the sentence records)
def _common_prefix(a, b) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def norm_token(tok: str) -> str:
    return strip_marks_word(tok)


def flicker_of(sentences: list, mode: str = "bench", append_final: bool = True) -> dict:
    """Bench `_flicker` over the sentences: shown = displays then the committed text; removed = len(before) - common prefix of the
    whitespace tokens of two consecutive shown texts; ratio = removed / words of the committed texts.
    mode "bench": tokens compared verbatim; "norm": tokens compared ignoring case and punctuation (empty tokens dropped)."""
    removed = final_words = 0
    for s in sentences:
        shown = list(s.displays)
        if append_final:
            shown.append(s.text)
        for a, b in zip(shown, shown[1:]):
            x, y = a.split(), b.split()
            if mode == "norm":
                x, y = [t for t in map(norm_token, x) if t], [t for t in map(norm_token, y) if t]
            removed += len(x) - _common_prefix(x, y)
        final_words += len(s.text.split())
    return {"removed": removed, "final_words": final_words, "ratio": removed / final_words if final_words else 0.0}


def mark_jumps(sentences: list) -> dict:
    """A mark that was SHOWN after a word position and is changed or gone in the next shown text (display or committed text).
    `shown` = marks that appeared (first time at a position, or with a new value); `jump_display` = changes between consecutive
    displays; `jump_final` = last display -> committed text; `jump_last_word` = jump_display whose position was the last stable word."""
    shown = jd = jf = jl = 0
    for s in sentences:
        seq = list(s.disp_marks)
        stable = list(s.disp_tail_from)
        prev = None
        for k, cur in enumerate(seq):
            stab = stable[k]
            if prev is not None:
                pm, pstab = prev
                for i, m in enumerate(pm[:pstab]):
                    if m and (i >= len(cur) or cur[i] != m):
                        jd += 1
                        if i == pstab - 1:
                            jl += 1
            for i, m in enumerate(cur[:stab]):
                if m and (prev is None or i >= len(prev[0]) or prev[0][i] != m or i >= prev[1]):
                    shown += 1
            prev = (cur, stab)
        if prev is not None:
            pm, pstab = prev
            for i, m in enumerate(pm[:pstab]):
                if m and (i >= len(s.final_marks) or s.final_marks[i] != m):
                    jf += 1
    return {"shown": shown, "jump_display": jd, "jump_final": jf, "jump_last_word": jl}
