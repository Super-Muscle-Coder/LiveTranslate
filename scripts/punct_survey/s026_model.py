"""S-026: horizon_small result with the same four fields as the engine's `PunctResult` (marks, p_end, cases, sent_marks).
Subclass of S-024b's HorizonProbRunner (models.py / s024b_model.py are not edited). Mirrors engine/workflows/recognize_speech/adapters.py
`OnnxPunctuator.predict` (read only): marks are the argmax mark at the last token of each word ('' for no mark), `cases` the argmax case,
`p_end` the summed softmax mass of . ? ! labels, `sent_marks` the sentence mark with the largest summed mass (used as the end mark of a
confirmed commit). A word without a token end: no mark, 'lower', p = 0, sent mark '.'."""
import numpy as np

from s024b_model import HorizonProbRunner

SENT = ".?!"


class HorizonFullRunner(HorizonProbRunner):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        n = len(self.id2label)
        self.label_mark = [self.id2label[i].split("|")[0] for i in range(n)]
        self.label_case = [self.id2label[i].split("|")[1] for i in range(n)]
        self.sent_cols = {m: np.array([self.label_mark[i] == m for i in range(n)], dtype=bool) for m in SENT}

    def predict_full(self, words):
        text = " ".join(words)
        enc = self.tok.encode(text, add_special_tokens=False)
        ids = [self.cls_id] + enc.ids + [self.sep_id]
        feeds = {"input_ids": np.array([ids], dtype=np.int64)}
        if "attention_mask" in self.input_names:
            feeds["attention_mask"] = np.ones((1, len(ids)), dtype=np.int64)
        logits = self.sess.run(None, feeds)[0][0, 1:-1].astype(np.float64)
        shifted = logits - logits.max(-1, keepdims=True)
        prob = np.exp(shifted)
        prob /= prob.sum(-1, keepdims=True)
        pred = logits.argmax(-1)
        p_sent = prob[:, self.sent_mask].sum(-1)
        best = [max(SENT, key=lambda m: float(prob[i, self.sent_cols[m]].sum())) for i in range(len(prob))]
        ends, pos = [], 0
        for w in words:
            pos += len(w)
            ends.append(pos)
            pos += 1
        at_end = {}
        for (s, e), lab, p, b in zip(enc.offsets, pred, p_sent, best):
            if e > s:
                mark = self.label_mark[int(lab)]
                at_end[e] = ("" if mark == "0" else mark, self.label_case[int(lab)], float(p), b)
        marks, p_end, cases, sent = [], [], [], []
        for e in ends:
            m, c, p, b = at_end.get(e, ("", "lower", 0.0, "."))
            marks.append(m)
            cases.append(c)
            p_end.append(p)
            sent.append(b)
        return tuple(marks), tuple(p_end), tuple(cases), tuple(sent)
