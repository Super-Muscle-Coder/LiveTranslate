"""S-022 pure logic (no models, no torch): text normalisation, word alignment, boundary / punctuation F1,
sliding-window merge, sentence splitting at . ? !. Every number has a name; nothing here is a verdict.

Boundary position convention: a boundary is the integer b = number of words of the ASR word sequence that lie
BEFORE the cut (1 <= b <= n-1). Reference boundaries are mapped into ASR positions by word alignment
(difflib on normalised words), never by time.
"""
import difflib
import re
import unicodedata

WINDOW_WORDS = 64          # lock: sliding window of 64 words
WINDOW_STEP_WORDS = 32     # lock: step 32
EDGE_KEEP_WORDS = 16       # merge rule: a window decides words [16, 48) of its own span; first/last window also its edges
BOUNDARY_TOL_WORDS = 1     # primary tolerance for matching a predicted to a reference boundary (positions, in words)
ALT_TOLS_WORDS = (0, 2)    # also reported
SENT_MARKS = ".?!"
PUNCT_KINDS = (".", ",")
GAP_BUCKET_MS = (150, 250, 350)   # P2 buckets

_WORD_JOIN = re.compile(r"[‐-―\-/_]")


def strip_marks_word(token: str) -> str:
    """Normalise one whitespace token to a bare lower-case word ('' if nothing is left). Apostrophes inside words stay."""
    token = unicodedata.normalize("NFC", token).lower().replace("’", "'")
    out = []
    for ch in token:
        cat = unicodedata.category(ch)
        if cat.startswith("P") or cat.startswith("S"):
            if ch == "'":
                out.append(ch)
            continue
        out.append(ch)
    return "".join(out).strip("'")


def norm_words(text: str) -> list[str]:
    """Lower-case, no punctuation; hyphen/slash splits a token into words (so 'ô-liu' -> 'ô', 'liu')."""
    words = []
    for token in text.split():
        for piece in _WORD_JOIN.split(token):
            w = strip_marks_word(piece)
            if w:
                words.append(w)
    return words


def ref_tokens(text: str) -> list[tuple[str, str]]:
    """Reference text -> [(normalised word, trailing marks of the ORIGINAL token)]. Marks of a token that splits into
    several words (hyphen) are attached to its last word. Tokens made only of marks are attached to the previous word."""
    out: list[list] = []
    for token in text.split():
        i = len(token)
        while i > 0 and unicodedata.category(token[i - 1]).startswith(("P", "S")) and token[i - 1] != "'":
            i -= 1
        marks, body = token[i:], token[:i]
        pieces = [strip_marks_word(p) for p in _WORD_JOIN.split(body)]
        pieces = [p for p in pieces if p]
        if not pieces:
            if out:
                out[-1][1] += marks
            continue
        for k, p in enumerate(pieces):
            out.append([p, marks if k == len(pieces) - 1 else ""])
    return [(w, m) for w, m in out]


def align(ref_words: list[str], asr_words: list[str]) -> dict[int, int]:
    """Matched word pairs {ref index -> asr index} by difflib longest-matching blocks (autojunk off)."""
    sm = difflib.SequenceMatcher(None, ref_words, asr_words, autojunk=False)
    pairs = {}
    for block in sm.get_matching_blocks():
        for k in range(block.size):
            pairs[block.a + k] = block.b + k
    return pairs


def aligned_ratio(pairs: dict, n_ref: int) -> float:
    return len(pairs) / n_ref if n_ref else 0.0


def ref_pos_to_asr(k: int, pairs: dict[int, int], n_ref: int, n_asr: int) -> int:
    """ASR word index that corresponds to reference word k: matched -> its pair; unmatched -> linear interpolation between
    the nearest matched neighbours (clamped to [0, n_asr-1])."""
    if k in pairs:
        return pairs[k]
    prev = next((j for j in range(k - 1, -1, -1) if j in pairs), None)
    nxt = next((j for j in range(k + 1, n_ref) if j in pairs), None)
    if prev is None and nxt is None:
        return min(max(round(k * n_asr / max(n_ref, 1)), 0), max(n_asr - 1, 0))
    if prev is None:
        return max(pairs[nxt] - (nxt - k), 0)
    if nxt is None:
        return min(pairs[prev] + (k - prev), n_asr - 1)
    span = nxt - prev
    return pairs[prev] + round((pairs[nxt] - pairs[prev]) * (k - prev) / span)


def cut_after(k: int, pairs: dict, n_ref: int, n_asr: int) -> int:
    """Cut position b (ASR words before the cut) corresponding to 'after reference word k'."""
    return ref_pos_to_asr(k, pairs, n_ref, n_asr) + 1


def match_count(pred: list[int], ref: list[int], tol: int) -> int:
    """One-to-one greedy matching of sorted positions within +-tol (a position is used at most once)."""
    pred, ref = sorted(pred), sorted(ref)
    i = j = tp = 0
    while i < len(pred) and j < len(ref):
        if abs(pred[i] - ref[j]) <= tol:
            tp += 1
            i += 1
            j += 1
        elif pred[i] < ref[j]:
            i += 1
        else:
            j += 1
    return tp


class Tally:
    """tp / n_pred / n_ref accumulator giving micro P, R, F1."""

    def __init__(self):
        self.tp = self.npred = self.nref = 0

    def add(self, tp, npred, nref):
        self.tp += tp
        self.npred += npred
        self.nref += nref

    def merge(self, other):
        self.add(other.tp, other.npred, other.nref)

    @property
    def p(self):
        return self.tp / self.npred if self.npred else 0.0

    @property
    def r(self):
        return self.tp / self.nref if self.nref else 0.0

    @property
    def f1(self):
        return 2 * self.p * self.r / (self.p + self.r) if (self.p + self.r) else 0.0

    def as_dict(self):
        return {"tp": self.tp, "n_pred": self.npred, "n_ref": self.nref,
                "p": round(self.p, 4), "r": round(self.r, 4), "f1": round(self.f1, 4)}


def score_boundaries(pred: list[int], ref: list[int], tol: int) -> tuple[int, int, int]:
    return match_count(pred, ref, tol), len(pred), len(ref)


def score_bucket(pred: list[int], ref_all: list[int], ref_bucket: list[int], tol: int) -> tuple[int, int, int]:
    """P2: recall over bucket references only; precision over predictions that are NOT claimed by an out-of-bucket reference
    (a prediction within tol of a non-bucket reference, and not of a bucket one, is dropped from the count)."""
    bucket = set(ref_bucket)
    others = [r for r in ref_all if r not in bucket]
    kept = [p for p in pred if any(abs(p - b) <= tol for b in ref_bucket) or not any(abs(p - o) <= tol for o in others)]
    return match_count(kept, ref_bucket, tol), len(kept), len(ref_bucket)


def windows(n_words: int) -> list[tuple[int, int]]:
    """Sliding windows (start, end) of WINDOW_WORDS words, step WINDOW_STEP_WORDS; the last one ends at n_words."""
    if n_words <= WINDOW_WORDS:
        return [(0, n_words)]
    out, start = [], 0
    while True:
        end = min(start + WINDOW_WORDS, n_words)
        out.append((start, end))
        if end == n_words:
            break
        start += WINDOW_STEP_WORDS
    return out


def merge_windows(n_words: int, wins: list[tuple[int, int]], per_window_labels: list[list]) -> list:
    """Each word takes its label from the window in which it is most central: window w decides words
    [start+EDGE_KEEP, end-EDGE_KEEP), except the first window also keeps its left edge and the last its right edge. A word
    decided by no window (possible with a short last window) takes the label of the window whose centre is nearest."""
    out = [None] * n_words
    last = len(wins) - 1
    for w, ((s, e), labels) in enumerate(zip(wins, per_window_labels)):
        lo = s if w == 0 else s + EDGE_KEEP_WORDS
        hi = e if w == last else e - EDGE_KEEP_WORDS
        for i in range(lo, hi):
            if out[i] is None:
                out[i] = labels[i - s]
    for i in range(n_words):
        if out[i] is None:
            w = min(range(len(wins)), key=lambda x: abs((wins[x][0] + wins[x][1]) / 2 - i))
            out[i] = per_window_labels[w][i - wins[w][0]]
    return out


def split_at_marks(labels: list[str]) -> list[int]:
    """labels[i] = mark following word i ('' for none). Boundary after word i when the mark is . ? or ! (not after the last word)."""
    return [i + 1 for i, m in enumerate(labels[:-1]) if m and m[-1] in SENT_MARKS]


def mark_positions(labels: list[str], kind: str) -> list[int]:
    """Cut positions (i+1) of words followed by `kind` ('.' or ','), the final word included."""
    return [i + 1 for i, m in enumerate(labels) if m and m[-1] == kind]
