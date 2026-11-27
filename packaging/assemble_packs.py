# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-27#P013
# last_updated_at: 2026-11-27T16:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: [results/packaging/p009_report.md, results/packaging/p009_packs_sha256.txt]
#
# NOTES:
#   - content: >
#       Gom bộ gói phát hành bằng SAO CHÉP (P-009): không ghi đè, mỗi tệp đích đã có phải trùng SHA-256 với nguồn; kiểm bằng installer_logic.scan_packs_dir
#       rồi ghi SHA256SUMS.txt. Đã dùng để dựng packs_release_v5 (11 gói) cho P-010 và P-012. Thoát chuỗi \L ở docstring (P-013, D11).
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
r"""Assemble the 5.0.0 release pack folder by COPYING (never moving or deleting) packs, then record SHA-256 (P-009).

    py -3.11 packaging\assemble_packs.py [--dest E:\LiveTranslate_models\packs_release_v5] --source DIR [--source DIR ...] [--list-out FILE]

Each --source contributes every *.zip it holds, except that --only restricts a source by exact file name. Default sources are the v4 release folder
(all 7 packs) and packs_v5 (the 3 German packs and punct-horizon-small). An existing destination file is never overwritten: it must already have
the same SHA-256 as the source, otherwise this stops. After copying, the folder is validated with installer_logic.scan_packs_dir (required languages
come from pack_set.toml) and the hashes are written to SHA256SUMS.txt in the destination plus the --list-out file if given.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import installer_logic as il  # noqa: E402

DEFAULT_DEST = Path(r"E:\LiveTranslate_models\packs_release_v5")
DEFAULT_SOURCES = (Path(r"E:\LiveTranslate_models\packs_release_v4"), Path(r"E:\LiveTranslate_models\packs_v5"))
SUMS_NAME = "SHA256SUMS.txt"


def copy_packs(sources: list[Path], dest: Path) -> list[str]:
    """Copy every *.zip of every source into dest. Returns the file names copied or confirmed identical. Never overwrites."""
    dest.mkdir(parents=True, exist_ok=True)
    done: list[str] = []
    for src in sources:
        if not src.is_dir():
            raise il.PackSetError(f"source folder not found: {src}")
        for f in sorted(src.glob("*.zip")):
            target = dest / f.name
            if target.exists():
                if il.sha256_file(target) != il.sha256_file(f):
                    raise il.PackSetError(f"{target} already exists with a different SHA-256 than {f}; will not overwrite")
            else:
                tmp = target.with_suffix(".zip.part")
                shutil.copy2(f, tmp)
                tmp.replace(target)
            if f.name in done:
                raise il.PackSetError(f"{f.name} comes from two sources")
            done.append(f.name)
    return done


def sums_text(records: list[dict]) -> str:
    return "".join(f"{r['sha256']}  {r['file']}\n" for r in sorted(records, key=lambda r: r["file"]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    ap.add_argument("--source", type=Path, action="append", default=None)
    ap.add_argument("--list-out", type=Path, default=None)
    args = ap.parse_args(argv)
    sources = args.source or list(DEFAULT_SOURCES)
    try:
        copy_packs(sources, args.dest)
        records = il.scan_packs_dir(args.dest)
    except il.PackSetError as e:
        print(f"STOP: {e}", file=sys.stderr)
        return 1
    text = sums_text(records)
    sums = args.dest / SUMS_NAME
    if sums.exists() and sums.read_text(encoding="utf-8") != text:
        print(f"STOP: {sums} exists with different content; not overwriting", file=sys.stderr)
        return 1
    sums.write_text(text, encoding="utf-8", newline="\n")
    if args.list_out:
        if args.list_out.exists():
            print(f"STOP: {args.list_out} exists; not overwriting a log", file=sys.stderr)
            return 1
        args.list_out.write_text(text, encoding="utf-8", newline="\n")
    for r in records:
        print(f"{r['sha256']}  {r['file']}  {r['zip_bytes']} B  kind={r['kind']} langs={r['languages']}  license={r['license'].get('name')}")
    print(f"OK: {len(records)} packs in {args.dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
