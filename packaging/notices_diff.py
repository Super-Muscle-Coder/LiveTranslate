"""List what THIRD_PARTY_NOTICES gained and lost between two builds (P-009 item 4).

    py -3.11 packaging\notices_diff.py OLD_NOTICES.txt NEW_NOTICES.txt

Entries are the '* name version' lines of each numbered section ('1.' packs, '2.' runtime, '3.' python, '4.' ui). Reported: added, removed,
version changed and license changed (name = first token, version = the rest of the line).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^(\d+)\. ")


def parse_notices(text: str) -> dict[tuple[str, str], tuple[str, str]]:
    """{(section, name): (version text, license)}; the license is the first '    License: ' line after the entry."""
    entries: dict[tuple[str, str], tuple[str, str]] = {}
    section, key = "0", None
    for line in text.splitlines():
        m = SECTION_RE.match(line)
        if m:
            section, key = m.group(1), None
        elif line.startswith("* "):
            name, _, version = line[2:].strip().partition(" ")
            key = (section, name)
            entries[key] = (version, "")
        elif key and line.startswith("    License: ") and not entries[key][1]:
            entries[key] = (entries[key][0], line[len("    License: "):].strip())
    return entries


def diff_notices(old: dict, new: dict) -> dict[str, list]:
    return {
        "added": sorted((k, new[k]) for k in new if k not in old),
        "removed": sorted((k, old[k]) for k in old if k not in new),
        "version_changed": sorted((k, old[k][0], new[k][0]) for k in new if k in old and old[k][0] != new[k][0]),
        "license_changed": sorted((k, old[k][1], new[k][1]) for k in new if k in old and old[k][1] != new[k][1]),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    d = diff_notices(parse_notices(Path(argv[0]).read_text(encoding="utf-8-sig")), parse_notices(Path(argv[1]).read_text(encoding="utf-8-sig")))
    for title, key in (("ADDED", "added"), ("REMOVED", "removed")):
        print(f"{title} ({len(d[key])}):")
        for (s, n), (v, lic) in d[key]:
            print(f"  [{s}] {n} {v}  License: {lic}")
    print(f"VERSION CHANGED ({len(d['version_changed'])}):")
    for (s, n), a, b in d["version_changed"]:
        print(f"  [{s}] {n}: {a} -> {b}")
    print(f"LICENSE CHANGED ({len(d['license_changed'])}):")
    for (s, n), a, b in d["license_changed"]:
        print(f"  [{s}] {n}: {a} -> {b}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
