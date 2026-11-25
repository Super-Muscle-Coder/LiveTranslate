# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P002
# last_updated_at: 2026-10-31T20:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Chạy bằng python.exe của venv dựng (python -I pip_license_dump.py <requirements.txt> [requirements-nodeps.txt ...]): in JSON gồm các gói trong
#       engine/requirements.txt và phụ thuộc kéo theo (Requires-Dist không có extra), mỗi gói: tên, phiên bản, giấy phép, trang chủ, tệp giấy phép
#       trong dist-info. Chỉ đọc siêu dữ liệu đã cài, không mạng. Không suy đoán giấy phép: thiếu thì để null.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Thu siêu dữ liệu giấy phép của các gói Python sẽ vào bản cài."""
from __future__ import annotations

import importlib.metadata as md
import json
import re
import sys
from pathlib import Path

LICENSE_FILE_RE = re.compile(r"(^|/)(licen[sc]e|copying|notice|authors)[^/]*$", re.I)
MAX_LICENSE_BYTES = 200_000
MAX_TITLE_CHARS = 60


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_names(path: Path) -> list[str]:
    names = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if m:
            names.append(m.group(1))
    return names


def deps_of(dist: md.Distribution) -> list[str]:
    out = []
    for req in dist.requires or []:
        if "extra ==" in req or 'extra==' in req:
            continue
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", req)
        if m:
            out.append(m.group(1))
    return out


def describe(dist: md.Distribution) -> dict:
    meta = dist.metadata
    expression = meta.get("License-Expression")
    license_field = meta.get("License")
    classifiers = [c.split("::")[-1].strip() for c in meta.get_all("Classifier") or [] if c.startswith("License ::") and "OSI Approved" not in c.split("::")[-1]]
    osi = [c.split("::")[-1].strip() for c in meta.get_all("Classifier") or [] if c.startswith("License :: OSI Approved ::")]
    if license_field and len(license_field) > 200:
        license_field = None  # cả văn bản giấy phép nằm trong trường License: để ở tệp giấy phép, không làm nhãn
    home = meta.get("Home-page")
    if not home:
        for url in meta.get_all("Project-URL") or []:
            if url.lower().startswith(("homepage", "home", "source", "repository")):
                home = url.split(",", 1)[-1].strip()
                break
    files = []
    for f in dist.files or []:
        posix = f.as_posix()
        if ".dist-info/" in posix and LICENSE_FILE_RE.search(posix):
            try:
                data = dist.locate_file(f).read_bytes()
            except OSError:
                continue
            files.append((f.name, data[:MAX_LICENSE_BYTES].decode("utf-8", errors="replace")))
    label = license_field or (", ".join(osi + classifiers) or None)
    if not label and not expression:
        label = title_of_license_file(files)
    return {"name": meta["Name"], "version": dist.version, "license_expression": expression,
            "license": label, "home_page": home, "license_files": files}


def title_of_license_file(files: list[tuple[str, str]]) -> str | None:
    """Siêu dữ liệu không nêu giấy phép nhưng gói có tệp LICENSE: lấy NGUYÊN VĂN dòng đầu không rỗng (thường là tên, ví dụ 'MIT License')
    làm nhãn, kèm ghi chú nguồn. Dòng đầu dài (cả đoạn văn bản) thì không dùng: giữ 'không tra được'."""
    for name, text in files:
        if not name.lower().startswith(("licen", "copying")):
            continue
        for line in text.splitlines():
            line = line.strip()
            if line:
                return f"{line} (dòng đầu của tệp {name})" if len(line) <= MAX_TITLE_CHARS else None
    return None


def main() -> int:
    wanted = [n for arg in sys.argv[1:] for n in requirement_names(Path(arg))]
    seen: dict[str, md.Distribution] = {}
    queue = list(wanted)
    while queue:
        name = queue.pop()
        key = norm(name)
        if key in seen:
            continue
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            continue  # phụ thuộc chỉ của nền tảng/điều kiện khác, không cài ở đây
        seen[key] = dist
        queue.extend(deps_of(dist))
    rows = sorted((describe(d) for d in seen.values()), key=lambda r: r["name"].lower())
    sys.stdout.buffer.write(json.dumps({"packages": rows, "requested": wanted}, ensure_ascii=True).encode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
