"""P-A runner: 1-800-BAD-CODE/xlm-roberta_punctuation_fullstop_truecase (ONNX, onnxruntime + sentencepiece, no torch).
I/O verified on 2026-11-21: input_ids [1,T] int64 = [bos] + sp ids + [eos]; outputs pre_preds, post_preds [1,T] int64,
cap_preds [1,T,16] bool, seg_preds [1,T] bool. The mark after a word = post_preds of its LAST sentencepiece token
(position i+1 because of the leading bos). The sentence-boundary head (seg_preds) is not used: the lock splits at . ? !."""
from pathlib import Path

import numpy as np
import sentencepiece as spm

from models import MODELS, make_session

POST_LABELS = ["", "<ACRONYM>", ".", ",", "?", "?", ",", ".", ",", "", ".", "?", ",", ";", ".", ",", "?"]
# index order = config.yaml post_labels: <NULL>, <ACRONYM>, ., ',', ?, fullwidth ?, fullwidth comma, fullwidth stop, ideographic
# comma, katakana middle dot, danda, arabic ?, arabic comma, ;, ethiopic stop, ethiopic comma, ethiopic ?
# (the non-Latin ones mapped to their ASCII equivalent; the vi/ru/en/de text of this survey never produces them)
MARK_OF_LABEL = {i: m for i, m in enumerate(POST_LABELS)}
MARK_OF_LABEL[1] = ""   # <ACRONYM>: no mark
MARK_OF_LABEL[9] = ""   # katakana middle dot


class XlmrBadCodeRunner:
    def __init__(self, threads: int = 1):
        d = MODELS / "punct_xlmr47_bad_code"
        self.sp = spm.SentencePieceProcessor(model_file=str(d / "sp.model"))
        self.sess = make_session(d / "model.onnx", threads)
        self.in_name = self.sess.get_inputs()[0].name
        self.bos, self.eos = self.sp.bos_id(), self.sp.eos_id()

    def supports(self, lang: str) -> bool:
        return lang.split("-")[0] in {"ru", "de", "en"}   # vi is not in the card's language list

    def predict_marks(self, words: list[str]) -> list[str]:
        ids, last_tok = [], []
        for w in words:
            piece_ids = self.sp.encode(w)
            ids += piece_ids
            last_tok.append(len(ids) - 1)
        x = np.array([[self.bos] + ids + [self.eos]], dtype=np.int64)
        post = self.sess.run(["post_preds"], {self.in_name: x})[0][0]
        return [MARK_OF_LABEL.get(int(post[t + 1]), "") for t in last_tok]
