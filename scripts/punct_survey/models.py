"""S-022 model runners. No torch at runtime: onnxruntime (+ tokenizers / sentencepiece / sherpa-onnx) only.
Every runner exposes  predict_marks(words) -> list[str]  (the mark that follows each word, '' for none; words are already
lower-case and unpunctuated, at most WINDOW_WORDS of them) and  supports(lang) -> bool  (from the model card)."""
import json
import re
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODELS = Path(r"E:\LiveTranslate_models")


def make_session(path: Path, threads: int = 1) -> ort.InferenceSession:
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.inter_op_num_threads = 1
    so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    so.log_severity_level = 3
    return ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])


class HorizonRunner:
    """Horizon-Labs/multilingual-punctuation-truecase-{small,base}: token classification, 18 labels '<mark>|<case>', label of a
    word = label of its last token. Input is lower-cased; special tokens added by hand as in the card's truecase.py."""

    def __init__(self, name: str, onnx_rel: str = "onnx/model_quantized.onnx", threads: int = 1):
        d = MODELS / f"punct_{name}"
        self.dir = d
        cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
        self.id2label = {int(k): v for k, v in cfg["id2label"].items()}
        self.cls_id, self.sep_id = cfg["cls_token_id"], cfg.get("sep_token_id", cfg["eos_token_id"])
        self.tok = Tokenizer.from_file(str(d / "tokenizer.json"))
        self.sess = make_session(d / onnx_rel, threads)
        self.input_names = [i.name for i in self.sess.get_inputs()]
        self.langs = None  # card lists 88 languages incl. vi ru de en

    def supports(self, lang: str) -> bool:
        return lang.split("-")[0] in {"vi", "ru", "de", "en"}

    def predict_marks(self, words: list[str]) -> list[str]:
        text = " ".join(words)
        enc = self.tok.encode(text, add_special_tokens=False)
        ids = [self.cls_id] + enc.ids + [self.sep_id]
        feeds = {"input_ids": np.array([ids], dtype=np.int64)}
        if "attention_mask" in self.input_names:
            feeds["attention_mask"] = np.ones((1, len(ids)), dtype=np.int64)
        logits = self.sess.run(None, feeds)[0][0, 1:-1]
        pred = logits.argmax(-1)
        ends = []  # char end offset of each word
        pos = 0
        for w in words:
            pos += len(w)
            ends.append(pos)
            pos += 1
        label_at_end = {}
        for (s, e), p in zip(enc.offsets, pred):
            if e > s:
                label_at_end[e] = self.id2label[int(p)]
        marks = []
        for e in ends:
            lab = label_at_end.get(e, "0|lower")
            mark = lab.split("|")[0]
            marks.append("" if mark == "0" else mark)
        return marks


FULLWIDTH_MARKS = {"。": ".", "，": ",", "？": "?", "！": "!", "、": ","}


def marks_from_text(words: list[str], out_text: str) -> list[str]:
    """Recover the mark that follows each input word from a punctuated output string. The output must carry the same
    words (case may differ); words are matched in order, a trailing run of marks on an output token is that word's mark.
    Raises ValueError if the word count differs (counted as an error by the caller, never silently patched)."""
    import unicodedata
    marks, n_out = [], 0
    for m in re.finditer(r"([^\W_][\w']*)|([^\w\s']+)", out_text):
        if m.group(1):
            marks.append("")
            n_out += 1
        elif marks:  # a run of marks attaches to the previous word (also when glued: "today，we")
            marks[-1] += "".join(FULLWIDTH_MARKS.get(ch, ch) for ch in m.group(2) if unicodedata.category(ch).startswith("P"))
    if n_out != len(words):
        raise ValueError(f"word count {n_out} != {len(words)}")
    return marks


class SherpaPunctRunner:
    """Official sherpa-onnx punctuation models (release `punctuation-models`). Offline CT-transformer (zh+en) or online
    CNN-BiLSTM (en)."""

    def __init__(self, name: str, threads: int = 1):
        import sherpa_onnx
        d = next((MODELS / f"punct_{name}").glob("sherpa-onnx-*/"))
        self.kind = "online" if "online" in name else "offline"
        if self.kind == "offline":
            cfg = sherpa_onnx.OfflinePunctuationConfig(model=sherpa_onnx.OfflinePunctuationModelConfig(
                ct_transformer=str(d / "model.int8.onnx"), num_threads=threads, provider="cpu"))
            self.engine = sherpa_onnx.OfflinePunctuation(cfg)
        else:
            cfg = sherpa_onnx.OnlinePunctuationConfig(model_config=sherpa_onnx.OnlinePunctuationModelConfig(
                cnn_bilstm=str(d / "model.int8.onnx"), bpe_vocab=str(d / "bpe.vocab"), num_threads=threads, provider="cpu"))
            self.engine = sherpa_onnx.OnlinePunctuation(cfg)
        self.errors = 0

    def supports(self, lang: str) -> bool:
        return lang.split("-")[0] == "en"

    def predict_marks(self, words: list[str]) -> list[str]:
        out = self.engine.add_punctuation_with_case(" ".join(words)) if self.kind == "online" \
            else self.engine.add_punctuation(" ".join(words))
        try:
            return marks_from_text(words, out)
        except ValueError:
            self.errors += 1
            return [""] * len(words)
