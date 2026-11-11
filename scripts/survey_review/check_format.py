"""S-015 checks 2 and 3: model input format against each tokenizer's own output, and output length (read only).

  survey python -I scripts/survey_review/check_format.py
Offline. Loads tokenizers only (no translation models).
"""
import json
import os
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
ROOT = Path(r"E:\LiveTranslate_models")
RUNS = ROOT / "s013_runs"
SENT = Path(r"E:\LiveTranslate_work\script\eval_sentences.jsonl")
SAMPLES = {"vi": "Xin chào, hôm nay chúng ta sẽ nói về dịch thuật.", "en": "Hello, today we will talk about translation."}
CODES_NLLB = {"vi": "vie_Latn", "en": "eng_Latn"}
CODES_MADLAD = {"vi": "<2vi>", "en": "<2en>"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from transformers import AutoTokenizer
    import sentencepiece as spm
    out = {}
    # ---- NLLB (1.3B and 600M tokenizers)
    for name in ("nllb_200_distilled_1.3b_hf", "nllb_200_distilled_600m_hf"):
        d = ROOT / name
        if not d.exists():
            continue
        for s, t in (("vi", "en"), ("en", "vi")):
            tok = AutoTokenizer.from_pretrained(str(d), src_lang=CODES_NLLB[s])
            text = SAMPLES[s]
            runner = tok.convert_ids_to_tokens(tok.encode(text))          # what core_baseline.Family.request does
            called = tok.convert_ids_to_tokens(tok(text).input_ids)       # tokenizer's own __call__
            out[f"{name}:{s}->{t}"] = {"runner_tokens": runner, "call_tokens": called, "identical": runner == called,
                                       "first": runner[0], "last": runner[-1], "target_prefix_given": [CODES_NLLB[t]],
                                       "tgt_token_in_vocab": CODES_NLLB[t] in tok.get_vocab(),
                                       "src_token_in_vocab": CODES_NLLB[s] in tok.get_vocab()}
    # ---- MADLAD
    d = ROOT / "madlad400_3b_mt_hf"
    tok = AutoTokenizer.from_pretrained(str(d))
    sp = spm.SentencePieceProcessor(model_file=str(d / "spiece.model"))
    for s, t in (("vi", "en"), ("en", "vi")):
        text = SAMPLES[s]
        runner = tok.convert_ids_to_tokens(tok.encode(f"{CODES_MADLAD[t]} {text}"))
        called = tok.convert_ids_to_tokens(tok(f"{CODES_MADLAD[t]} {text}").input_ids)
        spm_pieces = sp.encode(f"{CODES_MADLAD[t]} {text}", out_type=str) + ["</s>"]
        no_space = tok.convert_ids_to_tokens(tok.encode(f"{CODES_MADLAD[t]}{text}"))
        out[f"madlad:{s}->{t}"] = {"runner_tokens": runner, "call_tokens": called, "identical": runner == called,
                                   "raw_spm_pieces": spm_pieces, "runner_equals_raw_spm": runner == spm_pieces,
                                   "no_space_variant_equals_runner": no_space == runner, "direction_token_single_piece": runner[0] == CODES_MADLAD[t],
                                   "first": runner[0], "last": runner[-1]}
    # ---- envit5 (engine path: sentencepiece encode of "<src>: text" then </s>)
    sp5 = spm.SentencePieceProcessor(model_file=str(ROOT / "envit5_ct2_int8" / "spiece.model"))
    for s, t in (("vi", "en"), ("en", "vi")):
        out[f"envit5:{s}->{t}"] = {"engine_tokens": sp5.encode(f"{s}: {SAMPLES[s]}", out_type=str) + ["</s>"]}
    print(json.dumps(out, ensure_ascii=False, indent=1))

    # ---- check 3: output length in tokens per run
    rows = {}
    for p in sorted(RUNS.glob("*-r0-*")):
        res = json.loads((p / "text_translation_result.json").read_text(encoding="utf-8"))
        fam = "madlad" if p.name.startswith("madlad") else "nllb"
        t = AutoTokenizer.from_pretrained(str(ROOT / ("madlad400_3b_mt_hf" if fam == "madlad" else "nllb_200_distilled_1.3b_hf")))
        lens = [len(t.encode(i["translation"], add_special_tokens=False)) for i in res["items"]]
        rows[p.name] = {"max_output_tokens_retokenised": max(lens), "n_ge_250": sum(1 for x in lens if x >= 250)}
    print(json.dumps({"output_lengths": rows}, indent=1))
    srcs = [json.loads(x) for x in SENT.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    print(json.dumps({"sources_with_edge_whitespace": sum(1 for r in srcs if r["text"] != r["text"].strip()),
                      "longest_source_chars": max(len(r["text"]) for r in srcs)}))
    sp5l = [len(sp5.encode(r["text"])) for r in srcs]
    print(json.dumps({"envit5_longest_source_tokens": max(sp5l), "engine_split_limit": 400}))


if __name__ == "__main__":
    sys.exit(main())
