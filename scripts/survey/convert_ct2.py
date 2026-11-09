"""NOTE: one-off script of survey session S-001, kept as history. Do NOT use it to build packs.
The pack-building path is bench/workflows/build_pack/convert_ct2.py (SentencePiece shim, bench
`build-pack`). Despite the shared file name these are two different tools. Behavior here is
intentionally left unchanged.

Convert HF models to CTranslate2 int8 in a separate process (torch allowed here only).

Logs the exact command, ctranslate2/transformers versions and output size to
results/survey/s001_models.jsonl.  Never run from a measurement process.
"""
import datetime
import json
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
OUT = ROOT / "results" / "survey" / "s001_models.jsonl"
SCRIPTS = Path(sys.executable).parent
CONV = SCRIPTS / "ct2-transformers-converter.exe"
# src dir, dst dir, extra args
JOBS = [
    ("envit5_translation_hf", "envit5_ct2_int8", []),
    ("opus_mt_en_vi_hf", "opus_mt_en_vi_ct2_int8", []),
    ("opus_mt_vi_en_hf", "opus_mt_vi_en_ct2_int8", []),
    ("phowhisper_small_hf", "phowhisper_small_ct2_int8", ["--copy_files", "tokenizer.json", "preprocessor_config.json"]),
]


def main():
    only = set(sys.argv[1:])
    for src, dst, extra in JOBS:
        if only and dst not in only:
            continue
        sd, dd = MODELS / src, MODELS / dst
        if dd.exists():
            continue
        cmd = [str(CONV), "--model", str(sd), "--output_dir", str(dd), "--quantization", "int8"] + extra
        r = subprocess.run(cmd, capture_output=True, text=True)
        rec = {"name": dst, "kind": "ct2_conversion", "source_dir": str(sd), "command": " ".join(cmd),
               "returncode": r.returncode, "stderr_tail": r.stderr[-600:],
               "ctranslate2": metadata.version("ctranslate2"), "transformers": metadata.version("transformers"),
               "torch": metadata.version("torch"), "dir": str(dd),
               "converted_at": datetime.datetime.now().astimezone().isoformat()}
        if r.returncode == 0:
            rec["files"] = {str(p.relative_to(dd)): p.stat().st_size for p in sorted(dd.rglob("*")) if p.is_file()}
            rec["total_bytes"] = sum(rec["files"].values())
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(dst, r.returncode, rec.get("total_bytes"))


if __name__ == "__main__":
    main()
