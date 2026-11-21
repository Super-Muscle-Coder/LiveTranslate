"""S-022: download punctuation models (P-A, P-B, P-C) into E:\LiveTranslate_models\punct_<name>\ and
append url / size / sha256 to results/survey/s022_models.jsonl. Licence texts go to
results/survey/licenses/punct_<name>/2026-11-21/. Needs SSL_CERT_FILE (see scripts/survey/make_ca_bundle.py).
Run: scripts\survey\.venv\Scripts\python scripts\punct_survey\fetch_models.py [name ...]
"""
import datetime
import hashlib
import json
import sys
import time
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
OUT = ROOT / "results" / "survey" / "s022_models.jsonl"
LIC_ROOT = ROOT / "results" / "survey" / "licenses"
LIC_DATE = "2026-11-21"
HF = "https://huggingface.co/{repo}/resolve/{rev}/{file}"
GH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/punctuation-models/{file}"
HZ_FILES = ["onnx/model_quantized.onnx", "tokenizer.json", "config.json", "special_tokens_map.json",
            "tokenizer_config.json", "truecase.py", "LICENSE", "NOTICE", "README.md", "SHA256SUMS"]

# name -> (kind, repo or None, rev, files, licence files, note)
ITEMS = {
    "xlmr47_bad_code": ("hf", "1-800-BAD-CODE/xlm-roberta_punctuation_fullstop_truecase", "main",
                        ["model.onnx", "sp.model", "config.yaml", "pipeline.py", "README.md"], ["README.md"],
                        "P-A: 47 languages (README list); vi is NOT in the list"),
    "sherpa_online_punct_en": ("gh", None, None, ["sherpa-onnx-online-punct-en-2024-08-06.tar.bz2"], [],
                               "P-B: official sherpa-onnx release punctuation-models; en only"),
    "sherpa_ct_transformer_zh_en_int8": ("gh", None, None,
                                         ["sherpa-onnx-punct-ct-transformer-zh-en-vocab272727-2024-04-12-int8.tar.bz2"], [],
                                         "P-B: official sherpa-onnx release; zh + en"),
    "horizon_small": ("hf", "Horizon-Labs/multilingual-punctuation-truecase-small", "main", HZ_FILES,
                      ["LICENSE", "NOTICE", "README.md"],
                      "P-C: 88 languages incl. vi, ru, de, en; chosen because it is the only multilingual candidate that lists vi AND runs on onnxruntime"),
    "horizon_base": ("hf", "Horizon-Labs/multilingual-punctuation-truecase-base", "main", HZ_FILES,
                     ["LICENSE", "NOTICE", "README.md"], "P-C: same family, larger (307M); to see the size/quality trade within it"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


MAX_TRIES = 8


def remote_size(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "livetranslate-survey"})
    for attempt in range(MAX_TRIES):
        try:
            with urllib.request.urlopen(req) as r:
                return int(r.headers["Content-Length"])
        except Exception as exc:  # noqa: BLE001 - DNS blips seen on 2026-11-21 (getaddrinfo failed)
            print("retry HEAD", attempt, type(exc).__name__, exc, flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"HEAD failed: {url}")


def fetch(url, dst):
    """Download with size verification and Range resume (S-022: the first P-A download ended silently at 613 MB of 1112 MB)."""
    total = remote_size(url)
    for attempt in range(MAX_TRIES):
        have = dst.stat().st_size if dst.exists() else 0
        if have == total:
            return
        if have > total:
            dst.unlink()
            have = 0
        headers = {"User-Agent": "livetranslate-survey"}
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as r, open(dst, "ab" if have else "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
        except Exception as exc:  # noqa: BLE001 - retried, then raised below
            print("retry", attempt, type(exc).__name__, exc, flush=True)
            time.sleep(5 * (attempt + 1))
    if dst.stat().st_size != total:
        raise RuntimeError(f"{dst.name}: {dst.stat().st_size} != {total} after {MAX_TRIES} tries")


def main():
    only = set(sys.argv[1:])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for name, (kind, repo, rev, files, lic, note) in ITEMS.items():
        if only and name not in only:
            continue
        d = MODELS / f"punct_{name}"
        d.mkdir(parents=True, exist_ok=True)
        for fn in files:
            dst = d / fn
            dst.parent.mkdir(parents=True, exist_ok=True)
            url = HF.format(repo=repo, rev=rev, file=fn) if kind == "hf" else GH.format(file=fn)
            print("fetch", url, flush=True)
            fetch(url, dst)
            rec = {"name": name, "file": fn, "url": url, "bytes": dst.stat().st_size, "sha256": sha256(dst),
                   "note": note, "fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if fn.endswith(".tar.bz2"):
                with tarfile.open(dst) as t:
                    t.extractall(d)
        ld = LIC_ROOT / f"punct_{name}" / LIC_DATE
        ld.mkdir(parents=True, exist_ok=True)
        for fn in lic:
            (ld / Path(fn).name).write_bytes((d / fn).read_bytes())
        for p in d.rglob("*"):  # licence-like files inside extracted tarballs
            if p.is_file() and p.name.upper().startswith(("LICENSE", "NOTICE", "README")) and ld not in p.parents:
                (ld / p.name).write_bytes(p.read_bytes())


if __name__ == "__main__":
    main()
