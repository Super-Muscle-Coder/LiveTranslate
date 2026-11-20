"""Parallel ranged download with curl (the host throttles single connections): python ru_fetch_ranges.py URL DEST [N]
Each range resumes (-C -) and retries; parts are concatenated into DEST when all are complete."""
import subprocess
import sys
import threading
from pathlib import Path

URL, DEST = sys.argv[1], Path(sys.argv[2])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
UA = "livetranslate-survey"


def total_size() -> int:
    out = subprocess.run(["curl", "-sIL", "-A", UA, URL], capture_output=True, text=True).stdout
    sizes = [int(line.split(":")[1]) for line in out.splitlines() if line.lower().startswith("content-length:")]
    return max(sizes)


def fetch(i: int, start: int, end: int, part: Path) -> None:
    for _ in range(500):
        have = part.stat().st_size if part.exists() else 0
        if start + have > end:
            return
        rc = subprocess.call(["curl", "-sSL", "-A", UA, "--connect-timeout", "30", "--speed-limit", "20000",
                              "--speed-time", "30", "-r", f"{start + have}-{end}", "-o", str(part) + ".new", URL])
        new = Path(str(part) + ".new")
        if new.exists():
            with open(part, "ab") as out, open(new, "rb") as src:
                out.write(src.read())
            new.unlink()
        if rc == 0:
            return


def main() -> None:
    size = total_size()
    step = -(-size // N)
    parts = []
    threads = []
    for i in range(N):
        start, end = i * step, min(size - 1, (i + 1) * step - 1)
        part = Path(f"{DEST}.r{i}")
        parts.append((part, end - start + 1))
        t = threading.Thread(target=fetch, args=(i, start, end, part))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    if all(p.exists() and p.stat().st_size == n for p, n in parts):
        with open(DEST, "wb") as out:
            for p, _ in parts:
                out.write(p.read_bytes())
        for p, _ in parts:
            p.unlink()
        print("done", size)
    else:
        print("incomplete; rerun to resume")
        sys.exit(1)


main()
