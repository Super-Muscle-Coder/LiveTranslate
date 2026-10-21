"""Re-hash every file recorded in s001_models.jsonl; report mismatches and missing paths."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "results" / "survey" / "s001_models.jsonl"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    bad = missing = checked = 0
    latest = {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        latest[r["name"]] = r  # last record per model wins
    for name, r in latest.items():
        base = Path(r["dir"])
        if not base.exists():
            print("MISSING DIR", name, base); missing += 1; continue
        for rel, meta in r.get("files", {}).items():
            p = base / rel
            if not p.exists():
                print("MISSING", p); missing += 1; continue
            if isinstance(meta, dict) and "sha256" in meta:
                checked += 1
                if sha256(p) != meta["sha256"]:
                    print("MISMATCH", p); bad += 1
            elif isinstance(meta, int) and p.stat().st_size != meta:
                print("SIZE MISMATCH", p); bad += 1
    print(f"models={len(latest)} hashed_files={checked} mismatched={bad} missing={missing}")
    raise SystemExit(1 if bad or missing else 0)


if __name__ == "__main__":
    main()
