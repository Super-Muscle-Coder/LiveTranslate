"""S-012: env check, pinned download and CTranslate2 int8 conversion of NLLB-200-distilled-600M.

  python prepare_nllb.py env | fetch | convert

Comparison-only model (CC-BY-NC-4.0, approved by the project owner 10/11/2026). Weights stay outside git.
Appends to results/survey/s012_models.jsonl (never touches s001_models.jsonl).
"""
import datetime
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import time
import tomllib
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = tomllib.loads((HERE / "baseline_config.toml").read_text(encoding="utf-8"))
MODELS = Path(CFG["models_root"])
OUT_DIR = ROOT / "results" / "survey"
LOG = OUT_DIR / "s012_models.jsonl"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log(rec: dict) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def now() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def cmd_env() -> None:
    free_gb = shutil.disk_usage(MODELS.anchor).free / 2**30
    lines = [f"python {sys.version.split()[0]} ({sys.executable})", f"platform {platform.platform()}",
             f"free_gb_on_{MODELS.anchor} {free_gb:.1f} (need {CFG['min_free_gb']})"]
    missing = []
    for lib in CFG["required_libraries"]:
        try:
            lines.append(f"{lib} {metadata.version(lib)}")
        except metadata.PackageNotFoundError:
            missing.append(lib)
            lines.append(f"{lib} MISSING")
    (OUT_DIR / "s012_env.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if missing or free_gb < CFG["min_free_gb"]:
        sys.exit("STOP: missing libraries or not enough disk")


def cmd_fetch() -> None:
    from huggingface_hub import HfApi, snapshot_download
    api = HfApi()
    info = api.model_info(CFG["repo"])  # main branch -> full commit hash
    commit = info.sha
    license_tag = getattr(info.card_data, "license", None) if info.card_data else None
    if license_tag != CFG["expected_license"]:
        sys.exit(f"STOP: license tag is {license_tag!r}, expected {CFG['expected_license']!r}")
    dest = MODELS / CFG["model_name"]
    t0 = time.monotonic()
    snapshot_download(CFG["repo"], revision=commit, local_dir=str(dest), allow_patterns=CFG["allow_patterns"])
    seconds = round(time.monotonic() - t0, 1)
    files = {str(p.relative_to(dest)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
             for p in sorted(dest.rglob("*")) if p.is_file() and ".cache" not in p.parts}
    rec = {"name": CFG["model_name"], "kind": "hf_download", "repo": CFG["repo"], "revision": commit,
           "license_tag": license_tag, "dir": str(dest), "download_seconds": seconds, "files": files,
           "downloaded_at": now()}
    log(rec)
    print(commit, license_tag, len(files), f"{seconds}s")


def cmd_convert() -> None:
    src, dst = MODELS / CFG["model_name"], MODELS / CFG["ct2_name"]
    if dst.exists():
        sys.exit(f"STOP: {dst} already exists")
    converter = Path(sys.executable).parent / "ct2-transformers-converter.exe"
    cmd = [str(converter), "--model", str(src), "--output_dir", str(dst), "--quantization", CFG["quantization"],
           "--copy_files", "sentencepiece.bpe.model", "tokenizer.json"]
    t0 = time.monotonic()
    r = subprocess.run(cmd, capture_output=True, text=True)
    seconds = round(time.monotonic() - t0, 1)
    rec = {"name": CFG["ct2_name"], "kind": "ct2_conversion", "source_dir": str(src), "command": " ".join(cmd),
           "returncode": r.returncode, "stderr_tail": r.stderr[-600:], "convert_seconds": seconds,
           "ctranslate2": metadata.version("ctranslate2"), "transformers": metadata.version("transformers"),
           "torch": metadata.version("torch"), "dir": str(dst), "converted_at": now()}
    if r.returncode == 0:
        rec["files"] = {str(p.relative_to(dst)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
                        for p in sorted(dst.rglob("*")) if p.is_file()}
        rec["total_bytes"] = sum(v["bytes"] for v in rec["files"].values())
    log(rec)
    print(CFG["ct2_name"], r.returncode, rec.get("total_bytes"), f"{seconds}s")
    if r.returncode != 0:
        sys.exit(r.stderr[-600:])


if __name__ == "__main__":
    {"env": cmd_env, "fetch": cmd_fetch, "convert": cmd_convert}[sys.argv[1]]()
