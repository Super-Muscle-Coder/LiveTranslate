"""Download GitHub-release model tarballs/files listed in S-001 Viec 2, verify size, hash, extract.

Appends one line per item to results/survey/s001_models.jsonl.
Needs SSL_CERT_FILE pointing at the Windows-store bundle (see make_ca_bundle.py).
"""
import datetime
import hashlib
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
OUT = ROOT / "results" / "survey" / "s001_models.jsonl"
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"

# name, file, expected bytes (plan), expected sha256 from Orchestrator (plan; None = not given)
ITEMS = [
    ("silero_vad", "silero_vad.onnx", 643854, None),
    ("zipformer_vi_int8_2025_04_20", "sherpa-onnx-zipformer-vi-int8-2025-04-20.tar.bz2", 60181038,
     "48d0fdc9b3515eb9b00c4dfec2883207ee5ebe5c95b1959e7afce87fc3391938"),
    ("parakeet_tdt_0.6b_v2_int8", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2", 482468385, None),
    ("moonshine_tiny_en_int8", "sherpa-onnx-moonshine-tiny-en-int8.tar.bz2", 107600538, None),
    ("moonshine_base_en_int8", "sherpa-onnx-moonshine-base-en-int8.tar.bz2", 250807309,
     "21870cecaa2e44e4e2bf63e02d1072bed183ccd10284871353bd9d24dad14e5e"),
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    only = set(sys.argv[1:])
    for name, fname, exp_size, exp_sha in ITEMS:
        if only and name not in only:
            continue
        d = MODELS / name
        d.mkdir(parents=True, exist_ok=True)
        dst = d / fname
        url = BASE + fname
        if not dst.exists():
            req = urllib.request.Request(url, headers={"User-Agent": "livetranslate-survey"})
            with urllib.request.urlopen(req) as r, open(dst, "wb") as f:
                final_url = r.geturl()
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
        size = dst.stat().st_size
        digest = sha256(dst)
        files = {}
        if fname.endswith(".tar.bz2"):
            with tarfile.open(dst) as t:
                t.extractall(d, filter="data")
            top = [p for p in d.iterdir() if p.is_dir()]
            for p in sorted(top[0].rglob("*")):
                if p.is_file():
                    files[str(p.relative_to(d))] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
        rec = {
            "name": name, "source": "github_release", "url": url, "dir": str(d),
            "archive": str(dst), "archive_bytes": size, "archive_sha256": digest,
            "expected_bytes_plan": exp_size, "size_match": size == exp_size,
            "expected_sha256_plan": exp_sha,
            "sha256_match": None if exp_sha is None else digest == exp_sha,
            "files": files or {fname: {"bytes": size, "sha256": digest}},
            "downloaded_at": datetime.datetime.now().astimezone().isoformat(),
        }
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(name, size, digest, "size_ok" if rec["size_match"] else "SIZE_DIFF", rec["sha256_match"])


if __name__ == "__main__":
    main()
