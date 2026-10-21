"""Append SHA-256 of every file in the CT2-converted dirs to s001_models.jsonl.

The record keeps the same `name` as the conversion record (verify_models.py uses the last record
per name), copies the conversion metadata and replaces sizes by {bytes, sha256}.
"""
import datetime
import hashlib
import json
from pathlib import Path

LOG = Path(__file__).resolve().parents[2] / "results" / "survey" / "s001_models.jsonl"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


last = {}
for line in LOG.read_text(encoding="utf-8").splitlines():
    r = json.loads(line)
    last[r["name"]] = r
new = []
for name, r in last.items():
    if r.get("kind") != "ct2_conversion" or r.get("returncode") != 0:
        continue
    d = Path(r["dir"])
    files = {str(p.relative_to(d)): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(d.rglob("*")) if p.is_file()}
    new.append({**r, "files": files, "hashed_at": datetime.datetime.now().astimezone().isoformat()})
with LOG.open("a", encoding="utf-8") as f:
    for r in new:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print([r["name"] for r in new])
