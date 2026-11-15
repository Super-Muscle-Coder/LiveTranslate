"""S-017 Viec 1: download E1-E3 from the k2-fsa/sherpa-onnx `asr-models` release, hash, extract, record.

  python s017_fetch.py [name ...]      # appends one JSON line per model to results/survey/s017_models.jsonl

A failed model is recorded with its reason (status = "failed") and the loop goes on (plan: Viec 1).
The release tarballs are public; license text is copied from files shipped in the tarball (LICENSE*, README*,
*.md), nothing is judged here (non-commercial project: record, do not vet).
"""
import datetime
import hashlib
import json
import os
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
OUT = ROOT / "results" / "survey" / "s017_models.jsonl"
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
CA_BUNDLE = MODELS / "_ca_bundle.pem"
READ_CHUNK = 1 << 20
LICENSE_FILE_HINTS = ("license", "readme", "notice")
LICENSE_TEXT_MAX_CHARS = 1500
USER_AGENT = "livetranslate-survey"

# label, local dir, release file name (size from the release listing, 15/11/2026)
ITEMS = [
    ("E1", "parakeet_unified_en_0.6b_int8", "sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming", 501350460),
    ("E2", "parakeet_tdt_0.6b_v3_int8", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", 487211443),
    ("E3", "moonshine_base_en_quantized_2026_02_27", "sherpa-onnx-moonshine-base-en-quantized-2026-02-27", 111266225),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(READ_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def license_notes(root: Path) -> dict:
    notes = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and any(h in path.name.lower() for h in LICENSE_FILE_HINTS):
            try:
                notes[str(path.relative_to(root))] = path.read_text(encoding="utf-8", errors="replace")[:LICENSE_TEXT_MAX_CHARS]
            except OSError as error:
                notes[str(path.relative_to(root))] = f"unreadable: {error!r}"
    return notes


def fetch_one(label, dirname, stem, expected_bytes):
    directory = MODELS / dirname
    directory.mkdir(parents=True, exist_ok=True)
    file_name = stem + ".tar.bz2"
    url = BASE + file_name
    archive = directory / file_name
    record = {"label": label, "name": dirname, "source": "github_release_asr-models", "url": url, "dir": str(directory),
              "archive": str(archive), "expected_bytes_release_listing": expected_bytes}
    try:
        if not archive.exists():
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request) as response, open(archive, "wb") as handle:
                record["final_url"] = response.geturl()
                while True:
                    block = response.read(READ_CHUNK)
                    if not block:
                        break
                    handle.write(block)
        record["archive_bytes"] = archive.stat().st_size
        record["size_match"] = record["archive_bytes"] == expected_bytes
        record["archive_sha256"] = sha256(archive)
        with tarfile.open(archive) as tar:
            tar.extractall(directory, filter="data")
        extracted = directory / stem
        record["files"] = {str(p.relative_to(directory)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
                           for p in sorted(extracted.rglob("*")) if p.is_file()}
        record["license_files"] = license_notes(extracted)
        record["status"] = "ok"
    except Exception as error:  # noqa: BLE001  (plan: record the reason, continue with the next model)
        record["status"] = "failed"
        record["error"] = repr(error)[:500]
    record["recorded_at"] = datetime.datetime.now().astimezone().isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(label, record["status"], record.get("archive_bytes"), record.get("archive_sha256"), record.get("error", ""), flush=True)


def main():
    if CA_BUNDLE.exists():
        os.environ.setdefault("SSL_CERT_FILE", str(CA_BUNDLE))
    only = set(sys.argv[1:])
    for item in ITEMS:
        if only and item[1] not in only and item[0] not in only:
            continue
        fetch_one(*item)


if __name__ == "__main__":
    main()
