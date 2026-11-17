"""S-018 fetch: download only the sources listed in plan session018 (models, FLEURS ru test, FLORES-200),
hash them, write results/survey/s018_models.jsonl and license copies under results/survey/licenses/<name>/2026-11-17/.

  python ru_fetch.py <item> ...     items: giga vosk tcen tczle vi_ru ru_vi fleurs flores
"""
import datetime, hashlib, json, os, shutil, sys, tarfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
PUBLIC = Path(r"E:\LiveTranslateData\public")
OUT = ROOT / "results" / "survey" / "s018_models.jsonl"
LIC = ROOT / "results" / "survey" / "licenses"
DAY = "2026-11-17"
CHUNK = 1 << 20
UA = "livetranslate-survey"
GIGA = "sherpa-onnx-nemo-transducer-giga-am-v2-russian-2025-04-19"
GIGA_URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{GIGA}.tar.bz2"
FLORES_URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
HF_ITEMS = {
    "vosk": ("ru_vosk_zipformer", "alphacep/vosk-model-ru", None, ["am-onnx/*.int8.onnx", "lang/*", "README.md", "test.wav"]),
    "tcen": ("opus_mt_tc_big_en_zle_hf", "Helsinki-NLP/opus-mt-tc-big-en-zle", None, ["*.json", "*.safetensors", "*.spm", "README.md"]),
    "tczle": ("opus_mt_tc_big_zle_en_hf", "Helsinki-NLP/opus-mt-tc-big-zle-en", None, ["*.json", "*.safetensors", "*.spm", "README.md"]),
    "vi_ru": ("opus_mt_vi_ru_hf", "Helsinki-NLP/opus-mt-vi-ru", None, ["*.json", "*.bin", "*.safetensors", "*.spm", "README.md"]),
    "ru_vi": ("opus_mt_ru_vi_hf", "Helsinki-NLP/opus-mt-ru-vi", None, ["*.json", "*.safetensors", "*.spm", "README.md"]),
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def download(url, dst):
    if dst.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    import subprocess  # curl with resume and retries: the network is slow and bursty
    for _ in range(200):
        rc = subprocess.call(["curl", "-sSL", "-C", "-", "--retry", "5", "--connect-timeout", "30",
                              "--speed-limit", "1000", "--speed-time", "60", "-A", UA, "-o", str(tmp), url])
        if rc == 0:
            tmp.rename(dst)
            return
    raise RuntimeError(f"download failed: {url}")


def log(rec):
    rec["recorded_at"] = datetime.datetime.now().astimezone().isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print({k: v for k, v in rec.items() if k != "files"}, flush=True)


def save_license(name, url, src_file=None, text=None):
    d = LIC / name / DAY
    d.mkdir(parents=True, exist_ok=True)
    if src_file is not None and Path(src_file).exists():
        shutil.copy(src_file, d / Path(src_file).name)
        digest = sha256(src_file)
    else:
        (d / "license_note.txt").write_text(text or "", encoding="utf-8")
        digest = None
    (d / "source.txt").write_text(f"url: {url}\ndate: {DAY}\nsha256: {digest}\n", encoding="utf-8")


def files_of(d, skip=()):
    return {str(p.relative_to(d)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
            for p in sorted(d.rglob("*")) if p.is_file() and ".cache" not in p.parts and p.suffix not in skip}


def do_giga():
    d = MODELS / "ru_gigaam_v2_rnnt"
    arc = d / f"{GIGA}.tar.bz2"
    download(GIGA_URL, arc)
    with tarfile.open(arc) as t:
        t.extractall(d, filter="data")
    ex = d / GIGA
    lic = [p for p in ex.rglob("*") if p.is_file() and p.name.lower().startswith(("license", "readme", "notice"))]
    log({"name": "ru_gigaam_v2_rnnt", "url": GIGA_URL, "archive_bytes": arc.stat().st_size,
         "archive_sha256": sha256(arc), "dir": str(d), "files": files_of(ex), "license_files_in_archive": [str(p.name) for p in lic]})
    return ex


def do_hf(key):
    from huggingface_hub import HfApi, snapshot_download
    name, repo, _, pats = HF_ITEMS[key]
    info = HfApi().model_info(repo)
    d = MODELS / name
    snapshot_download(repo, revision=info.sha, local_dir=str(d), allow_patterns=pats)
    lic_tag = getattr(info.card_data, "license", None) if info.card_data else None
    save_license(name, f"https://huggingface.co/{repo}", d / "README.md")
    log({"name": name, "source": "huggingface", "repo": repo, "revision": info.sha, "license_tag": lic_tag,
         "dir": str(d), "files": files_of(d)})


def do_fleurs():
    from huggingface_hub import HfApi, hf_hub_download
    sha = HfApi().dataset_info("google/fleurs").sha
    d = PUBLIC / "fleurs_ru"
    paths = [hf_hub_download("google/fleurs", f"data/ru_ru/{x}", repo_type="dataset", revision=sha, local_dir=str(d))
             for x in ("test.tsv", "audio/test.tar.gz")]
    arc = Path(paths[1])
    out = d / "audio_test"
    if not out.exists():
        with tarfile.open(arc) as t:
            t.extractall(out, filter="data")
    readme = hf_hub_download("google/fleurs", "README.md", repo_type="dataset", revision=sha, local_dir=str(d))
    save_license("fleurs", "https://huggingface.co/datasets/google/fleurs", readme)
    log({"name": "fleurs_ru_test", "source": "huggingface_dataset", "repo": "google/fleurs", "revision": sha,
         "license_tag": "cc-by-4.0", "dir": str(d), "archive_sha256": sha256(arc), "archive_bytes": arc.stat().st_size,
         "tsv_sha256": sha256(paths[0])})


def do_flores():
    d = PUBLIC / "flores200"
    arc = d / "flores200_dataset.tar.gz"
    download(FLORES_URL, arc)
    with tarfile.open(arc) as t:
        t.extractall(d, filter="data")
    lic = next((p for p in d.rglob("README*") if p.is_file()), None)
    save_license("flores200", FLORES_URL, lic)
    log({"name": "flores200", "url": FLORES_URL, "archive_bytes": arc.stat().st_size, "archive_sha256": sha256(arc), "dir": str(d)})


def main():
    if (MODELS / "_ca_bundle.pem").exists():
        os.environ.setdefault("SSL_CERT_FILE", str(MODELS / "_ca_bundle.pem"))
    for it in sys.argv[1:]:
        try:
            if it == "giga":
                do_giga()
            elif it in HF_ITEMS:
                do_hf(it)
            elif it == "fleurs":
                do_fleurs()
            elif it == "flores":
                do_flores()
        except Exception as e:  # noqa: BLE001
            log({"name": it, "status": "failed", "error": repr(e)[:500]})


if __name__ == "__main__":
    main()
