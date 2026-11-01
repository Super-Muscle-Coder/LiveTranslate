# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P002
# last_updated_at: 2026-10-31T14:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Phần logic thuần của script dựng (P-001b), tách khỏi build_portable.py để unittest được: (1) check_out_dir/ensure_marker -
#       từ chối --out nguy hiểm, tệp đánh dấu .lt_build_root; (2) safe_remove - HÀM XÓA DUY NHẤT của script dựng và kiểm khói, chỉ xóa
#       thứ nằm trong --out đã giải quyết symlink/.., và chỉ dưới các thư mục con script biết (CLEAN_DIRS); (3) index.jsonl chỉ thêm
#       dòng; (4) phân tích COLLECT-00.toc của PyInstaller và quy tắc nguồn DLL VC++ hợp lệ (System32 hoặc thư mục của chính Python
#       dựng); (5) node_modules có khớp package-lock.json không. Chỉ thư viện chuẩn, không đọc mạng, không chạy tiến trình.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Logic thuần của script dựng bản chạy di động (xem build_portable.py)."""
from __future__ import annotations

import ast
import datetime as dt
import json
import os
import re
import shutil
from pathlib import Path

SCRIPT_VERSION = "P-002"
MARKER_NAME = ".lt_build_root"
MARKER_TOOL = "packaging/build_portable.py"
INDEX_NAME = "index.jsonl"
# Thư mục con mà script dựng tự tạo và được phép xóa; mọi thứ khác trong --out (zip, index.jsonl, *.BUILD_INFO.json, ...) là bất khả xâm phạm.
CLEAN_DIRS = ("venv", "work", "dist", "src", "run", "portaudio_backup", "stage")
VC_DLL_RE = re.compile(r"^(msvcp\d+(_\d+)?|vcruntime\d+(_\d+)?|concrt\d+|vcomp\d+|vccorlib\d+)\.dll$", re.I)


class BuildRootError(Exception):
    """--out bị từ chối."""


class UnsafeRemoval(Exception):
    """Một lần xóa bị từ chối."""


def _norm(p: str | os.PathLike) -> str:
    return os.path.normcase(os.path.normpath(str(p)))


def _real(p: str | os.PathLike) -> Path:
    return Path(os.path.realpath(p))


def _is_within(child: Path, parent: Path) -> bool:
    c, p = _norm(child), _norm(parent)
    return c != p and c.startswith(p.rstrip("\\/") + os.sep)


def _marker_valid(root: Path) -> bool:
    m = root / MARKER_NAME
    try:
        data = json.loads(m.read_text(encoding="utf-8")) if m.is_file() else None
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("tool") == MARKER_TOOL


# ── 1. --out ────────────────────────────────────────────────────────────────
def check_out_dir(out: Path, repo: Path, home: Path) -> Path:
    """Trả về --out đã giải quyết nếu an toàn để dựng/xóa trong đó; ngược lại ném BuildRootError (chưa xóa gì)."""
    resolved = _real(out)
    repo_r, home_r = _real(repo), _real(home)
    if _norm(resolved) == _norm(resolved.anchor):
        raise BuildRootError(f"--out is a drive root: {resolved}")
    if _norm(resolved) == _norm(home_r) or _is_within(home_r, resolved):
        raise BuildRootError(f"--out is the user profile folder or one of its parents: {resolved}")
    if _norm(resolved) == _norm(repo_r):
        raise BuildRootError(f"--out is the repository: {resolved}")
    if _is_within(repo_r, resolved):
        raise BuildRootError(f"--out is a parent of the repository: {resolved}")
    if _is_within(resolved, repo_r):
        raise BuildRootError(f"--out is inside the repository: {resolved}")
    if (resolved / ".git").exists():
        raise BuildRootError(f"--out contains .git: {resolved}")
    if resolved.exists():
        if not resolved.is_dir():
            raise BuildRootError(f"--out is not a directory: {resolved}")
        if any(resolved.iterdir()) and not _marker_valid(resolved):
            raise BuildRootError(
                f"--out exists, is not empty and has no valid {MARKER_NAME} written by this script: {resolved} "
                "(use an empty or new folder)")
    return resolved


def ensure_marker(root: Path, repo: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    m = root / MARKER_NAME
    if _marker_valid(root):
        return
    m.write_text(json.dumps({
        "tool": MARKER_TOOL, "script_version": SCRIPT_VERSION,
        "created_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "repo": str(repo),
    }, indent=1), encoding="utf-8")


# ── 2. xóa ──────────────────────────────────────────────────────────────────
def safe_remove(path: Path, out: Path) -> bool:
    """Hàm xóa duy nhất. Trả True nếu đã xóa, False nếu không có gì để xóa; ném UnsafeRemoval nếu đường dẫn không hợp lệ."""
    out_r = _real(out)
    if not _marker_valid(out_r):
        raise UnsafeRemoval(f"{out_r} has no valid {MARKER_NAME}")
    lexical, real = Path(os.path.abspath(path)), _real(path)
    if _norm(lexical) != _norm(real):
        raise UnsafeRemoval(f"{lexical} is a link/junction or goes through one (resolves to {real})")
    if not _is_within(real, out_r):
        raise UnsafeRemoval(f"{real} is not inside the build folder {out_r}")
    top = Path(os.path.relpath(real, out_r)).parts[0]
    if top not in CLEAN_DIRS:
        raise UnsafeRemoval(f"{real}: '{top}' is not one of the folders this script owns {CLEAN_DIRS}")
    if not os.path.lexists(real):
        return False
    if real.is_dir():
        shutil.rmtree(real)
    else:
        real.unlink()
    return True


def clean_targets(out: Path) -> list[Path]:
    root = _real(out)
    return [root / n for n in CLEAN_DIRS if (root / n).exists()]


def clean(out: Path, dry_run: bool = False) -> list[Path]:
    targets = clean_targets(out)
    if not dry_run:
        for t in targets:
            safe_remove(t, out)
    return targets


# ── 3. index.jsonl ──────────────────────────────────────────────────────────
def append_index(out: Path, record: dict) -> None:
    p = out / INDEX_NAME
    prefix = ""
    if p.is_file() and p.stat().st_size:
        with p.open("rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                prefix = "\n"
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(prefix + json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def read_index(out: Path) -> tuple[list[dict], list[int]]:
    """(các dòng hợp lệ, số thứ tự các dòng hỏng)."""
    p = out / INDEX_NAME
    good: list[dict] = []
    bad: list[int] = []
    if not p.is_file():
        return good, bad
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            bad.append(n)
            continue
        if isinstance(rec, dict):
            good.append(rec)
        else:
            bad.append(n)
    return good, bad


# ── 4. DLL VC++ ─────────────────────────────────────────────────────────────
def parse_collect_toc(text: str) -> list[tuple[str, str, str]]:
    """COLLECT-00.toc của PyInstaller là repr Python: ([(dest, nguồn, loại), ...],). Trả [(dest, nguồn, loại)]."""
    try:
        data = ast.literal_eval(text)
    except (ValueError, SyntaxError) as e:
        raise ValueError(f"COLLECT-00.toc is not parseable: {e}") from e
    items = data[0] if isinstance(data, tuple) and len(data) >= 1 and isinstance(data[0], list) else data
    if not isinstance(items, list):
        raise ValueError("COLLECT-00.toc: unexpected top-level structure")
    out: list[tuple[str, str, str]] = []
    for it in items:
        if not (isinstance(it, tuple) and len(it) == 3 and all(isinstance(x, str) for x in it)):
            raise ValueError(f"COLLECT-00.toc: unexpected entry {it!r}")
        out.append(it)
    return out


def is_vc_dll(name: str) -> bool:
    return bool(VC_DLL_RE.match(os.path.basename(name.replace("\\", "/"))))


def allowed_vc_dirs(system_root: str | os.PathLike, python_base: str | os.PathLike) -> list[Path]:
    return [Path(system_root) / "System32", Path(python_base), Path(python_base) / "DLLs"]


def source_is_allowed(source: str, allowed: list[Path]) -> bool:
    d = _norm(os.path.dirname(os.path.abspath(source)))
    return any(d == _norm(a) for a in allowed)


def check_vc_provenance(vc_files: list[str], entries: list[tuple[str, str, str]], allowed: list[Path]) -> tuple[list[dict], list[str]]:
    """vc_files: đường dẫn (tương đối với dist/engine, dấu /) của mọi DLL VC++ có trong bản dựng.
    Trả (bản ghi nguồn từng DLL, danh sách vấn đề). Có vấn đề thì không được tạo zip."""
    by_dest = {e[0].replace("\\", "/").lower(): e for e in entries}
    records: list[dict] = []
    problems: list[str] = []
    for rel in sorted(vc_files):
        key = rel.lower()
        if key.startswith("_internal/"):
            key = key[len("_internal/"):]
        e = by_dest.get(key)
        if e is None:
            problems.append(f"{rel}: source not found in COLLECT-00.toc (will not guess)")
            records.append({"name": os.path.basename(rel), "path": rel, "source": None, "allowed": False})
            continue
        ok = source_is_allowed(e[1], allowed)
        records.append({"name": os.path.basename(rel), "path": rel, "source": e[1], "allowed": ok})
        if not ok:
            problems.append(f"{rel}: copied from {e[1]} - not System32 or the build Python's own folder")
    return records, problems


def version_key(file_version: str | None) -> tuple[int, ...]:
    """'14.52.35719.0 built by: ...' -> (14, 52, 35719, 0); không đọc được -> ()."""
    m = re.match(r"\s*(\d+(?:\.\d+)*)", file_version or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def check_vc_consistency(records: list[dict]) -> list[str]:
    """Mọi DLL VC++ trong bản dựng phải đến từ MỘT thư mục và có MỘT file_version (records có 'source' và 'file_version'). Rỗng = nhất quán."""
    problems: list[str] = []
    if not records:
        return ["no VC++ DLLs in the build"]
    unknown = [r["path"] for r in records if not r.get("source") or not version_key(r.get("file_version"))]
    if unknown:
        problems.append(f"VC++ DLL source or file_version unknown (will not guess): {unknown}")
    dirs = sorted({_norm(os.path.dirname(os.path.abspath(r["source"]))) for r in records if r.get("source")})
    if len(dirs) > 1:
        problems.append(f"VC++ DLLs come from {len(dirs)} different folders: {dirs}")
    versions = sorted({version_key(r.get("file_version")) for r in records if version_key(r.get("file_version"))})
    if len(versions) > 1:
        problems.append("VC++ DLLs have different file versions: " + ", ".join(".".join(map(str, v)) for v in versions))
    return problems


def choose_vc_folder(needed: list[str], candidates: dict[str, dict[str, str | None]]) -> str | None:
    """candidates: {thư mục được phép: {tên DLL thường: file_version}} (chỉ những DLL tồn tại).
    Trả về thư mục có ĐỦ mọi tên trong `needed`, mọi DLL cùng một file_version, version MỚI NHẤT; không có thì None."""
    best: tuple[tuple[int, ...], str] | None = None
    for folder in sorted(candidates):
        have = candidates[folder]
        if any(n.lower() not in have for n in needed):
            continue
        versions = {version_key(have[n.lower()]) for n in needed}
        if len(versions) != 1 or () in versions:
            continue
        v = next(iter(versions))
        if best is None or v > best[0]:
            best = (v, folder)
    return best[1] if best else None


# ── 5. node_modules ─────────────────────────────────────────────────────────
def node_modules_matches_lock(ui: Path) -> tuple[bool, str]:
    """node_modules\\.package-lock.json (npm tự ghi) có khớp package-lock.json không; (khớp, lý do)."""
    lock_p, hidden_p = ui / "package-lock.json", ui / "node_modules" / ".package-lock.json"
    if not lock_p.is_file():
        return False, "package-lock.json missing"
    if not hidden_p.is_file():
        return False, "node_modules/.package-lock.json missing"
    try:
        lock = json.loads(lock_p.read_text(encoding="utf-8")).get("packages", {})
        hidden = json.loads(hidden_p.read_text(encoding="utf-8")).get("packages", {})
    except (OSError, ValueError) as e:
        return False, f"lock files unreadable: {e}"
    if not hidden:
        return False, "node_modules is empty"
    for k, v in hidden.items():
        if k not in lock or lock[k].get("version") != v.get("version"):
            return False, f"installed {k or '?'} differs from package-lock.json"
    for k, v in lock.items():
        if k == "" or v.get("optional") or v.get("link") or "os" in v or "cpu" in v:
            continue
        if k not in hidden:
            return False, f"{k} in package-lock.json is not installed"
    return True, "node_modules matches package-lock.json"
