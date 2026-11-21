"""S-024b: horizon_small with softmax probabilities. Subclass of S-022's HorizonRunner (models.py is not edited).
predict_marks_p(words) -> (marks, p_end): marks identical to HorizonRunner.predict_marks; p_end[i] = softmax mass of labels whose mark is
. ? ! at the last token of word i (0.0 if the word has no token end)."""
import numpy as np

from models import HorizonRunner

SENT = ".?!"


def softmax(x: np.ndarray) -> np.ndarray:
    z = x - x.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


class HorizonProbRunner(HorizonRunner):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        n = len(self.id2label)
        self.sent_mask = np.array([self.id2label[i].split("|")[0] in tuple(SENT) for i in range(n)], dtype=bool)

    def predict_marks_p(self, words):
        text = " ".join(words)
        enc = self.tok.encode(text, add_special_tokens=False)
        ids = [self.cls_id] + enc.ids + [self.sep_id]
        feeds = {"input_ids": np.array([ids], dtype=np.int64)}
        if "attention_mask" in self.input_names:
            feeds["attention_mask"] = np.ones((1, len(ids)), dtype=np.int64)
        logits = self.sess.run(None, feeds)[0][0, 1:-1]
        pred = logits.argmax(-1)
        prob = softmax(logits.astype(np.float64))
        p_sent = prob[:, self.sent_mask].sum(-1)
        ends, pos = [], 0
        for w in words:
            pos += len(w)
            ends.append(pos)
            pos += 1
        lab_at, p_at = {}, {}
        for (s, e), p, ps in zip(enc.offsets, pred, p_sent):
            if e > s:
                lab_at[e] = self.id2label[int(p)]
                p_at[e] = float(ps)
        marks, pend = [], []
        for e in ends:
            mark = lab_at.get(e, "0|lower").split("|")[0]
            marks.append("" if mark == "0" else mark)
            pend.append(p_at.get(e, 0.0))
        return marks, pend
