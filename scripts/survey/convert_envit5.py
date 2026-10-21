"""Convert VietAI/envit5-translation to CTranslate2 int8 (separate process, torch allowed).

transformers 5.x cannot build the T5 tokenizer from this repo's tokenizer.json
('dict' is not a Sequence), and the stock converter loads the tokenizer. The converter only
needs vocabulary + special tokens, so we hand it a shim built from the repo's own spiece.model
(sentencepiece). Model weights are untouched. Logs to s001_models.jsonl.
"""
import datetime
import json
import shutil
from importlib import metadata
from pathlib import Path

import ctranslate2
import sentencepiece as spm
import transformers

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(r"E:\LiveTranslate_models\envit5_translation_hf")
DST = Path(r"E:\LiveTranslate_models\envit5_ct2_int8")
OUT = ROOT / "results" / "survey" / "s001_models.jsonl"


class SpShim:
    def __init__(self, path):
        self.sp = spm.SentencePieceProcessor(model_file=str(path))
        self.eos_token, self.pad_token, self.unk_token = "</s>", "<pad>", "<unk>"
        self.bos_token = None

    def get_vocab(self):
        return {self.sp.id_to_piece(i): i for i in range(self.sp.get_piece_size())}

    def convert_ids_to_tokens(self, i):
        return self.sp.id_to_piece(i)


class ShimAuto:
    @staticmethod
    def from_pretrained(*a, **k):
        return SpShim(SRC / "spiece.model")


def main():
    transformers.AutoTokenizer = ShimAuto
    conv = ctranslate2.converters.TransformersConverter(str(SRC), copy_files=[])
    conv.convert(str(DST), quantization="int8", force=False)
    shutil.copy(SRC / "spiece.model", DST / "spiece.model")
    files = {str(p.relative_to(DST)): p.stat().st_size for p in sorted(DST.rglob("*")) if p.is_file()}
    rec = {"name": "envit5_ct2_int8", "kind": "ct2_conversion", "source_dir": str(SRC),
           "command": "python scripts/survey/convert_envit5.py  # TransformersConverter(SRC).convert(DST, quantization='int8') with sentencepiece tokenizer shim",
           "returncode": 0, "ctranslate2": metadata.version("ctranslate2"),
           "transformers": metadata.version("transformers"), "torch": metadata.version("torch"),
           "dir": str(DST), "files": files, "total_bytes": sum(files.values()),
           "converted_at": datetime.datetime.now().astimezone().isoformat()}
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec["total_bytes"])


if __name__ == "__main__":
    main()
