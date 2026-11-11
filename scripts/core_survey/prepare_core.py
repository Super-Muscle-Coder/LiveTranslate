"""S-013: env check, pinned download and CTranslate2 int8 conversion of candidate translation cores.

  python prepare_core.py env | fetch <model> | convert <model>      (<model> = key under [models] in core_config.toml)

Non-commercial research (CLAUDE.md section 1): licences are recorded, not gated. Weights stay outside git.
Appends to results/survey/s013_models.jsonl.
"""
import datetime
import hashlib
import json
import os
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
CFG = tomllib.loads((HERE / "core_config.toml").read_text(encoding="utf-8"))
MODELS = Path(CFG["models_root"])
OUT_DIR = ROOT / "results" / "survey"
LOG = OUT_DIR / "s013_models.jsonl"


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


def hash_dir(d: Path) -> dict:
    return {str(p.relative_to(d)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
            for p in sorted(d.rglob("*")) if p.is_file() and ".cache" not in p.parts}


def cmd_env() -> None:
    free_gb = shutil.disk_usage(MODELS.anchor).free / 2**30
    lines = [f"python {sys.version.split()[0]} ({sys.executable})", f"platform {platform.platform()}",
             f"logical_cores {os.cpu_count()}", f"processor {platform.processor()}",
             f"free_gb_on_{MODELS.anchor} {free_gb:.1f} (need {CFG['min_free_gb']})"]
    try:
        import psutil
        lines.append(f"physical_cores {psutil.cpu_count(logical=False)}")
        lines.append(f"ram_mb {int(psutil.virtual_memory().total / 2**20)}")
        lines.append(f"psutil {psutil.__version__}")
    except ImportError:
        lines.append("psutil MISSING")
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            lines.append("cpu_name " + winreg.QueryValueEx(k, "ProcessorNameString")[0].strip())
    except (ImportError, OSError):
        pass
    missing = []
    for lib in CFG["required_libraries"]:
        try:
            lines.append(f"{lib} {metadata.version(lib)}")
        except metadata.PackageNotFoundError:
            missing.append(lib)
            lines.append(f"{lib} MISSING")
    (OUT_DIR / "s013_env.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if missing or free_gb < CFG["min_free_gb"]:
        sys.exit("STOP: missing libraries or not enough disk")


def cmd_fetch(key: str) -> None:
    from huggingface_hub import HfApi, snapshot_download
    m = CFG["models"][key]
    api = HfApi()
    info = api.model_info(m["repo"])  # main branch -> full commit hash
    commit = info.sha
    license_tag = getattr(info.card_data, "license", None) if info.card_data else None
    dest = MODELS / m["model_name"]
    t0 = time.monotonic()
    snapshot_download(m["repo"], revision=commit, local_dir=str(dest), allow_patterns=m["allow_patterns"])
    seconds = round(time.monotonic() - t0, 1)
    files = hash_dir(dest)
    rec = {"name": m["model_name"], "kind": "hf_download", "repo": m["repo"], "revision": commit,
           "license_tag": license_tag, "license_file_present": any(n.upper().startswith("LICENSE") for n in files),
           "dir": str(dest), "download_seconds": seconds, "total_bytes": sum(v["bytes"] for v in files.values()),
           "files": files, "downloaded_at": now()}
    log(rec)
    print(m["repo"], commit, license_tag, len(files), f"{seconds}s")


def cmd_convert(key: str) -> None:
    m = CFG["models"][key]
    fam = CFG["families"][m["family"]]
    src, dst = MODELS / m["model_name"], MODELS / m["ct2_name"]
    if dst.exists():
        sys.exit(f"STOP: {dst} already exists")
    converter = Path(sys.executable).parent / "ct2-transformers-converter.exe"
    cmd = [str(converter), "--model", str(src), "--output_dir", str(dst), "--quantization", CFG["quantization"],
           "--copy_files", *fam["copy_files"]]
    t0 = time.monotonic()
    r = subprocess.run(cmd, capture_output=True, text=True)
    seconds = round(time.monotonic() - t0, 1)
    rec = {"name": m["ct2_name"], "kind": "ct2_conversion", "source_dir": str(src), "command": " ".join(cmd),
           "returncode": r.returncode, "stderr_tail": r.stderr[-800:], "convert_seconds": seconds,
           "ctranslate2": metadata.version("ctranslate2"), "transformers": metadata.version("transformers"),
           "torch": metadata.version("torch"), "dir": str(dst), "converted_at": now()}
    if r.returncode == 0:
        rec["files"] = hash_dir(dst)
        rec["total_bytes"] = sum(v["bytes"] for v in rec["files"].values())
    log(rec)
    print(m["ct2_name"], r.returncode, rec.get("total_bytes"), f"{seconds}s")
    if r.returncode != 0:
        sys.exit(r.stderr[-800:])


if __name__ == "__main__":
    if sys.argv[1] == "env":
        cmd_env()
    else:
        {"fetch": cmd_fetch, "convert": cmd_convert}[sys.argv[1]](sys.argv[2])
