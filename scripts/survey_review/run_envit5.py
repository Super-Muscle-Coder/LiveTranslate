"""S-015 item 4: envit5 through the S-013 runner logic (core_baseline.run) as a minimal family adapter.

Same dev set, one sentence at a time, monotonic translate_ms, one discarded warm-up, max_decoding_length from
core_config.toml (256), CT2 int8 CPU. The family mimics what the engine does for the mt-envit5 pack (read-only reference:
engine/workflows/translate_text/services.py:422-426 and entities.py:179-189): source prefix "<src>: ", "</s>" appended,
output prefixes "<src>: " / "<tgt>: " stripped (max 2). No long-sentence split (longest dev sentence is 51 tokens < 400),
no glossary (empty in M1).

  survey python -I scripts/survey_review/run_envit5.py --direction vi:en --label envit5-g-t2-vi --out-dir <dir> [--threads 2] [--beam-size 1]
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core_survey"))
import core_baseline as cb  # noqa: E402  (read only reuse of run(), load_sentences(), environment_report())

MODEL_DIR = Path(cb.CFG["models_root"]) / "envit5_ct2_int8"
SENTENCES = Path(cb.CFG["work_dir"]) / "eval_sentences.jsonl"
END = "</s>"
MAX_STRIPS = 2
PACK_MODEL_BIN_SHA256 = "e8a3d9be0fc077668972ed89c351cc4c911a09e9e3c6d8966478c113fc85ff8e"  # mt-envit5-1.0.0 manifest


def strip_output_prefix(text: str, templates: tuple, max_strips: int) -> str:
    text = text.strip()
    for _ in range(max_strips):
        for template in templates:
            if template and text.startswith(template):
                text = text[len(template):].lstrip()
                break
        else:
            break
    return text.strip()


class Envit5Translator:
    def __init__(self, model_dir: Path, threads: int, beam_size: int):
        import ctranslate2
        import sentencepiece as spm
        self._sp = spm.SentencePieceProcessor(model_proto=(model_dir / "spiece.model").read_bytes())
        self._beam = beam_size
        self.compute_type = "int8"
        self._t = ctranslate2.Translator(str(model_dir), device="cpu", compute_type=self.compute_type,
                                         intra_threads=threads, inter_threads=1)

    def translate(self, text: str, source: str, target: str) -> str:
        tokens = self._sp.encode(f"{source}: {text.strip()}", out_type=str) + [END]
        out = self._t.translate_batch([tokens], beam_size=self._beam, max_decoding_length=cb.CFG["max_decoding_length"])
        hyp = self._sp.decode(list(out[0].hypotheses[0]))
        return strip_output_prefix(hyp, (f"{source}: ", f"{target}: "), MAX_STRIPS)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--direction", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--beam-size", type=int, default=1)
    a = ap.parse_args(argv)
    source, target = a.direction.split(":")
    sha = hashlib.sha256((MODEL_DIR / "model.bin").read_bytes()).hexdigest()
    if sha != PACK_MODEL_BIN_SHA256:
        print(f"warning: model.bin sha {sha} differs from the packed model", file=sys.stderr)
    rows = cb.load_sentences(str(SENTENCES))
    cb.select_sentences(rows, source, target)
    t0 = time.monotonic_ns()
    tr = Envit5Translator(MODEL_DIR, a.threads, a.beam_size)
    load_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
    print(f"compute_type={tr.compute_type} model_bin_sha_matches_pack={sha == PACK_MODEL_BIN_SHA256}", file=sys.stderr)
    manifest = cb.run(tr, rows, source=source, target=target, label=a.label, sentences_path=str(SENTENCES),
                      out_dir=a.out_dir, load_ms=load_ms, pack_id="mt-envit5", engine_version="mt-envit5-ct2-int8@s015-adapter",
                      environment_fn=lambda: cb.environment_report(a.threads, a.beam_size, str(MODEL_DIR), load_ms))
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
