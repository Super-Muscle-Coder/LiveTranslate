"""S-021 fetch: only the sources listed in plan session021. Hashes everything; writes results/survey/s021_models.jsonl
and licence copies under results/survey/licenses/de_<name>/2026-11-20/.

  python de_fetch.py <item> ...     items: d2 mt_en_de mt_de_en mt_vi_de mt_de_vi tcen tcde vosk fleurs
(tcen, tcde, vosk: probe only; a missing repo is logged and skipped as the plan says.)
"""
import datetime, hashlib, json, os, shutil, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
PUBLIC = Path(r"E:\LiveTranslateData\public")
OUT = ROOT / "results" / "survey" / "s021_models.jsonl"
LIC = ROOT / "results" / "survey" / "licenses"
DAY = "2026-11-20"
CHUNK = 1 << 20
D2 = "sherpa-onnx-nemo-transducer-stt_de_fastconformer_hybrid_large_pc-int8"
D2_URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{D2}.tar.bz2"
HF_ITEMS = {  # key: (local dir, repo, patterns)
    "mt_en_de": ("opus_mt_en_de_hf", "Helsinki-NLP/opus-mt-en-de", ["*.json", "pytorch_model.bin", "*.spm", "README.md"]),
    "mt_de_en": ("opus_mt_de_en_hf", "Helsinki-NLP/opus-mt-de-en", ["*.json", "pytorch_model.bin", "*.spm", "README.md"]),
    "mt_vi_de": ("opus_mt_vi_de_hf", "Helsinki-NLP/opus-mt-vi-de", ["*.json", "pytorch_model.bin", "*.spm", "README.md"]),
    "mt_de_vi": ("opus_mt_de_vi_hf", "Helsinki-NLP/opus-mt-de-vi", ["*.json", "pytorch_model.bin", "*.spm", "README.md"]),
}
PROBES = {"tcen": "Helsinki-NLP/opus-mt-tc-big-en-de", "tcde": "Helsinki-NLP/opus-mt-tc-big-de-en", "vosk": "alphacep/vosk-model-de"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def log(rec):
    rec["recorded_at"] = datetime.datetime.now().astimezone().isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print({k: v for k, v in rec.items() if k != "files"}, flush=True)


def save_license(name, url, src_file=None, text=None):
    d = LIC / f"de_{name}" / DAY
    d.mkdir(parents=True, exist_ok=True)
    digest = None
    if src_file is not None and Path(src_file).exists():
        shutil.copy(src_file, d / Path(src_file).name)
        digest = sha256(src_file)
    else:
        (d / "license_note.txt").write_text(text or "", encoding="utf-8")
    (d / "source.txt").write_text(f"url: {url}\ndate: {DAY}\nsha256: {digest}\n", encoding="utf-8")


def files_of(d):
    return {str(p.relative_to(d)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
            for p in sorted(d.rglob("*")) if p.is_file() and ".cache" not in p.parts}


def do_d2():
    d = MODELS / "de_fastconformer_transducer_int8"
    arc = d / f"{D2}.tar.bz2"
    if not arc.exists():
        d.mkdir(parents=True, exist_ok=True)
        if subprocess.call([sys.executable, str(Path(__file__).with_name("de_fetch_ranges.py")), D2_URL, str(arc)]) != 0:
            raise RuntimeError("D2 download incomplete")
    with tarfile.open(arc) as t:
        t.extractall(d, filter="data")
    ex = d / D2
    lic = [p.name for p in ex.rglob("*") if p.is_file() and p.name.lower().startswith(("license", "readme", "notice"))]
    for p in ex.rglob("*"):
        if p.is_file() and p.name.lower().startswith(("license", "readme", "notice")):
            save_license("fastconformer_transducer_int8", D2_URL, p)
    log({"name": "de_fastconformer_transducer_int8", "url": D2_URL, "archive_bytes": arc.stat().st_size,
         "archive_sha256": sha256(arc), "dir": str(d), "files": files_of(ex), "license_files_in_archive": lic})


def do_hf(key):
    from huggingface_hub import HfApi, snapshot_download
    name, repo, pats = HF_ITEMS[key]
    info = HfApi().model_info(repo)
    d = MODELS / name
    snapshot_download(repo, revision=info.sha, local_dir=str(d), allow_patterns=pats)
    save_license(name.replace("opus_mt_", "opus_mt_").removesuffix("_hf"), f"https://huggingface.co/{repo}", d / "README.md")
    log({"name": name, "source": "huggingface", "repo": repo, "revision": info.sha,
         "license_tag": getattr(info.card_data, "license", None) if info.card_data else None, "dir": str(d), "files": files_of(d)})


def do_probe(key):
    from huggingface_hub import HfApi
    repo = PROBES[key]
    try:
        info = HfApi().model_info(repo)
        log({"name": key, "repo": repo, "status": "exists_not_fetched", "revision": info.sha})
    except Exception as e:  # noqa: BLE001
        log({"name": key, "repo": repo, "status": "not_found_skipped", "error": repr(e)[:200]})


def do_fleurs():
    from huggingface_hub import HfApi, hf_hub_download
    sha = HfApi().dataset_info("google/fleurs").sha
    d = PUBLIC / "fleurs_de"
    paths = [hf_hub_download("google/fleurs", f"data/de_de/{x}", repo_type="dataset", revision=sha, local_dir=str(d))
             for x in ("test.tsv", "audio/test.tar.gz")]
    arc = Path(paths[1])
    out = d / "audio_test"
    if not out.exists():
        with tarfile.open(arc) as t:
            t.extractall(out, filter="data")
    readme = hf_hub_download("google/fleurs", "README.md", repo_type="dataset", revision=sha, local_dir=str(d))
    save_license("fleurs", "https://huggingface.co/datasets/google/fleurs", readme)
    log({"name": "fleurs_de_test", "source": "huggingface_dataset", "repo": "google/fleurs", "revision": sha,
         "license_tag": "cc-by-4.0", "dir": str(d), "archive_sha256": sha256(arc), "archive_bytes": arc.stat().st_size,
         "tsv_sha256": sha256(paths[0])})


def main():
    if (MODELS / "_ca_bundle.pem").exists():
        os.environ.setdefault("SSL_CERT_FILE", str(MODELS / "_ca_bundle.pem"))
    for it in sys.argv[1:]:
        try:
            if it == "d2":
                do_d2()
            elif it in HF_ITEMS:
                do_hf(it)
            elif it in PROBES:
                do_probe(it)
            elif it == "fleurs":
                do_fleurs()
        except Exception as e:  # noqa: BLE001
            log({"name": it, "status": "failed", "error": repr(e)[:500]})


if __name__ == "__main__":
    main()
